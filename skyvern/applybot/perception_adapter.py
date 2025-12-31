import io
import hashlib
import structlog
from dataclasses import dataclass
from typing import Tuple, Dict, List, Optional, Any
import numpy as np
import torch
from PIL import Image

LOG = structlog.get_logger()

try:
    from ultralytics import YOLO
    from torchvision.ops import nms
except ImportError:
    YOLO = None 

@dataclass
class UIElement:
    """
    Fused interactive object representing a UI widget.
    Merged from YOLO detection (what it looks like), OCR (what it says), and DOM (logic).
    """
    element_id: str # internal ID (or generated)
    type: str # 'text_input', 'button', 'checkbox', 'file_upload', 'date_picker'
    label_text: str
    bbox: Tuple[float, float, float, float] # x1, y1, x2, y2
    center: Tuple[float, float]
    
    stable_key: Optional[str] = None # Feature-based stable identifier
    
    required: bool = False
    value: Optional[str] = None
    confidence: float = 0.0
    
    # Spec 5.1 Additions
    ocr_text_norm: Optional[str] = None
    attributes: Dict[str, Any] = None
    relationships: Dict[str, Any] = None
    
    ax_node_id: Optional[str] = None
    dom_selector: Optional[str] = None

@dataclass
class ObservationBundle:
    """
    Rich perception output for a single step.
    """
    screenshot_bytes: bytes
    url: str
    title: str
    ax_tree: Dict[str, Any] # The Accessibility Tree from Playwright/Chrome
    ocr_items: List[Dict[str, Any]] # [{'text': 'Name', 'bbox': [...]}]
    yolo_items: List[Dict[str, Any]] # [{'class': 'input', 'bbox': [...], 'score': 0.9}]
    ui_elements: List[UIElement]
    
    @property
    def screenshot_hash(self) -> str:
        return hashlib.sha256(self.screenshot_bytes).hexdigest()

class PerceptionAdapter:
    """
    Responsible for fusing raw sensory data into a structured UI map.
    """
    
    def __init__(self):
        # Cache for expensive vision operations
        self._ocr_cache = {}
        self._yolo_cache = {}
        
    async def process_page(self, page, screenshot_bytes: bytes) -> ObservationBundle:
        """
        Main entry point: Capture world state and fuse it.
        """
        # 1. Basic Metadata
        url = page.url
        title = await page.title()
        
        # 2. Get AXTree (cheap, from DOM)
        # Using Skyvern's internal scraper logic if available, or Playwright direct
        try:
            snapshot = await page.accessibility.snapshot()
            ax_tree = snapshot if snapshot else {}
        except Exception:
            ax_tree = {}
            
        # 3. Vision Pipeline (Cached)
        img_hash = hashlib.sha256(screenshot_bytes).hexdigest()
        
        if img_hash in self._ocr_cache:
            ocr_items = self._ocr_cache[img_hash]
        else:
            ocr_items = self._run_ocr(screenshot_bytes)
            self._ocr_cache[img_hash] = ocr_items
            
        if img_hash in self._yolo_cache:
            yolo_items = self._yolo_cache[img_hash]
        else:
            yolo_items = self._run_yolo(screenshot_bytes)
            self._yolo_cache[img_hash] = yolo_items
            
        # 4. Fusion
        ui_elements = self._fuse(ax_tree, ocr_items, yolo_items)
        
        return ObservationBundle(
            screenshot_bytes=screenshot_bytes,
            url=url,
            title=title,
            ax_tree=ax_tree,
            ocr_items=ocr_items,
            yolo_items=yolo_items,
            ui_elements=ui_elements
        )

    def _run_ocr(self, screenshot_bytes: bytes) -> List[Dict]:
        """
        Run OCR using Tesseract or PaddleOCR if available. 
        Returns normalized spans.
        """
        import os
        ocr_required = os.getenv("OCR_REQUIRED", "false").lower() == "true"
        
        # Method 1: PaddleOCR (Preferred)
        try:
            from paddleocr import PaddleOCR
            # Singleton or cached instance would be better
            ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False) 
            result = ocr.ocr(screenshot_bytes, cls=True)
            
            output = []
            if result and result[0]:
                for line in result[0]:
                    box = line[0]
                    txt, conf = line[1]
                    xs = [p[0] for p in box]
                    ys = [p[1] for p in box]
                    output.append({
                        'text': txt.strip(),
                        'bbox': [min(xs), min(ys), max(xs), max(ys)],
                        'conf': conf
                    })
            return output
        except ImportError:
            pass
            
        # Method 2: Tesseract (Fallback)
        try:
            import pytesseract
            # Need to convert bytes to image first for pytesseract
            img = Image.open(io.BytesIO(screenshot_bytes))
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            output = []
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                if int(data['conf'][i]) > 0: # Filter empty
                     (x, y, w, h) = (data['left'][i], data['top'][i], data['width'][i], data['height'][i])
                     output.append({
                         'text': data['text'][i],
                         'bbox': [x, y, x+w, y+h],
                         'conf': float(data['conf'][i])/100.0
                     })
            if output:
                 LOG.info("Using Tesseract Fallback")
                 return output
        except ImportError:
            pass

        if ocr_required:
             LOG.error("OCR Required but no backend found (PaddleOCR/Tesseract).")
             raise RuntimeError("CRITICAL: OCR backend missing.")
        
        LOG.warning("No OCR backend available. Running blind.")
        return []

    def _run_yolo(self, screenshot_bytes: bytes) -> List[Dict]:
        """
        Run YOLO detection using a Grouped Ensemble strategy.
        Structure: Groups -> List of Models.
        """
        if YOLO is None:
            return []

        # Lazy load all models
        if not hasattr(self, '_model_groups'):
            self._model_groups = {} # Dict[str, List[YOLO]]
            self._group_classes = {} # Dict[str, List[str]] - mapping for overrides
            
            import pathlib
            base_dir = pathlib.Path(__file__).parent.resolve()
            
            LOG.info(f"Scanning for YOLO models in {base_dir}...")
            
            for group_dir in base_dir.iterdir():
                if group_dir.is_dir() and not group_dir.name.startswith('__'):
                    group_name = group_dir.name
                    model_files = list(group_dir.glob("*.pt"))
                    
                    # Check for classes.txt
                    class_file = group_dir / "classes.txt"
                    if class_file.exists():
                        try:
                            # Read lines, strip whitespace, remove empty lines
                            with open(class_file, 'r') as f:
                                classes = [line.strip() for line in f.readlines() if line.strip()]
                            self._group_classes[group_name] = classes
                            LOG.info(f"Loaded {len(classes)} classes for group '{group_name}'")
                        except Exception as e:
                            LOG.error(f"Failed to load classes.txt for {group_name}: {e}")
                    
                    if model_files:
                        self._model_groups[group_name] = []
                        LOG.info(f"Found group '{group_name}' with {len(model_files)} models.")
                        
                        for path in model_files:
                            try:
                                LOG.info(f"Loading model: {path.name}")
                                self._model_groups[group_name].append(YOLO(str(path)))
                            except Exception as e:
                                LOG.error(f"Failed to load model {path}: {e}")
            
            if not self._model_groups:
                LOG.warning("No YOLO models found in subdirectories!")

        # If no models detected (or still using stubs), return empty 
        if not any(self._model_groups.values()):
            return []

        try:
            img = Image.open(io.BytesIO(screenshot_bytes))
            raw_detections = []

            # 1. Run Layout Inference
            # Flatten groups for inference, but keep track of source group if needed
            for group_name, models in self._model_groups.items():
                # Determine class mapping source: External classes.txt OR Model internal
                external_names = self._group_classes.get(group_name)
                
                for model in models:
                    results = model(img, verbose=False)
                    for r in results:
                        names = r.names # Internal names
                        for box in r.boxes:
                            x1, y1, x2, y2 = box.xyxy[0].tolist()
                            conf = float(box.conf[0].item())
                            cls_id = int(box.cls[0].item())
                            
                            # RESOLUTION LOGIC:
                            # 1. Try mapping via classes.txt (by index)
                            # 2. Fallback to model's internal names
                            if external_names and cls_id < len(external_names):
                                label = external_names[cls_id]
                            else:
                                label = names[cls_id]
                            
                            raw_detections.append({
                                'bbox': [x1, y1, x2, y2],
                                'score': conf,
                                'class': label,
                                'group': group_name
                            })

            if not raw_detections:
                return []

            # 2. Non-Maximum Suppression (NMS)
            # Since we have multiple experts potentially detecting the same thing (or overlapping things),
            # we need to merge boxes.
            
            # Extract tensors for NMS
            boxes_tensor = torch.tensor([d['bbox'] for d in raw_detections], dtype=torch.float32)
            scores_tensor = torch.tensor([d['score'] for d in raw_detections], dtype=torch.float32)
            
            # Labels usually matter for NMS (don't merge a Button with a Text Input), 
            # but sometimes "Text Input" and "Form Field" should merge. 
            # For simplicity, we define broad agnostic NMS or class-specific. 
            # Let's do class-agnostic NMS for high overlap (IoU 0.7) to remove duplicates.
            
            keep_indices = nms(boxes_tensor, scores_tensor, iou_threshold=0.7)
            
            final_items = []
            for idx in keep_indices:
                d = raw_detections[idx]
                final_items.append({
                    'class': d['class'],
                    'bbox': d['bbox'],
                    'score': d['score'],
                    # 'group': d['group'] # Optional metadata
                })
                
            return final_items

        except Exception as e:
            LOG.warning(f"YOLO inference failed: {e}")
            return []
        
    def _fuse(self, ax_tree, ocr_items, yolo_items) -> List[UIElement]:
        """
        Fuse raw sensory data into a structured UI map.
        Implements Spec 4.5 heuristics: Inside-match, Nearest-match.
        """
        elements = []
        
        for i, item in enumerate(yolo_items):
            bbox = item['bbox']
            cls = item['class']
            score = item['score']
            
            # 1. Inside-match: OCR span inside detection
            # 2. Nearest-match: OCR span above/left
            
            associated_text = self._find_best_label(bbox, ocr_items)
            normalized_text = associated_text.lower().strip() if associated_text else "unknown"
            
            # Stable Key Generation (Spec 3.2 recommendation)
            # type:bucket:normalized_label
            cx, cy = (bbox[0]+bbox[2])/2, (bbox[1]+bbox[3])/2
            bucket_x, bucket_y = int(cx // 100), int(cy // 100) # Coarse 100px buckets
            stable_key = f"{cls}:{bucket_x}_{bucket_y}:{normalized_text[:10]}"
            
            elements.append(UIElement(
                element_id=f"gen_{i}", # Ephemeral ID
                stable_key=stable_key, # Stable ID for rules
                type=cls,
                label_text=associated_text or "unknown",
                bbox=bbox,
                center=(cx, cy),
                confidence=score,
                ocr_text_norm=normalized_text if associated_text else None,
                attributes={'required': '*' in (associated_text or '')},
                relationships={'nearby': []} # TODO: Populate nearby
            ))
            
        return elements

    def _find_best_label(self, widget_bbox, ocr_items) -> Optional[str]:
        # Spec 4.5 Heuristics
        x1, y1, x2, y2 = widget_bbox
        w_area = (x2-x1)*(y2-y1)
        
        # 1. Inside Match (High Confidence)
        inside_texts = []
        for text_item in ocr_items:
            t_bbox = text_item['bbox']
            tx1, ty1, tx2, ty2 = t_bbox
            
            # Intersection
            ix1 = max(x1, tx1); iy1 = max(y1, ty1)
            ix2 = min(x2, tx2); iy2 = min(y2, ty2)
            iw = max(0, ix2-ix1); ih = max(0, iy2-iy1)
            inter = iw*ih
            t_area = (tx2-tx1)*(ty2-ty1)
            
            # If >30% of text is inside widget
            if inter > 0.3 * t_area: 
                inside_texts.append(text_item['text'])
        
        if inside_texts:
            return " ".join(inside_texts) # Join multiple inside texts (e.g. Button Label)

        # 2. Nearest Match (Above or Left)
        best_text = None
        current_score = -1.0
        
        cx, cy = (x1+x2)/2, (y1+y2)/2
        
        for text_item in ocr_items:
            t_bbox = text_item['bbox']
            tx1, ty1, tx2, ty2 = t_bbox
            tcx, tcy = (tx1+tx2)/2, (ty1+ty2)/2
            
            # Filter: Text must be above or strictly to the left (same line)
            # Distance Weighting
            dist = ((cx-tcx)**2 + (cy-tcy)**2)**0.5
            if dist < 0.1: dist = 0.1
            
            is_above = (tcy < y1) and (abs(tcx - cx) < 200) # Above within vertical column
            is_left = (tcx < x1) and (abs(tcy - cy) < 50) # Left within horizontal band
            
            if is_above or is_left:
                # Score = Conf / Dist
                # Priorities: Close > Far
                score = text_item.get('conf', 1.0) * (1000.0 / dist)
                if score > current_score and dist < 300:
                    current_score = score
                    best_text = text_item['text']
                     
        return best_text


