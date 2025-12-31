import hashlib
from dataclasses import dataclass, field
from typing import List, Dict, Any, Set, Optional

from skyvern.applybot.perception_adapter import UIElement

@dataclass
class ConditionFingerprint:
    """
    Stable, multi-level summary of page state.
    Spec 6.1 Schema.
    """
    fingerprint_version: str = "v1" # V2 requirement
    ats_family: str = 'unknown'
    page_type: str = 'unknown'
    
    # Signatures
    domain_signature: Dict[str, str] = field(default_factory=dict)
    widget_signature: Dict[str, int] = field(default_factory=dict) # Counts
    layout_signature: Dict[str, Any] = field(default_factory=dict) # Grid/Buckets
    text_signature: Dict[str, List[str]] = field(default_factory=dict) # Labels/Buttons
    state_signature: Dict[str, Any] = field(default_factory=dict) # Stepper/Modal
    
    @property
    def coarse_key(self) -> Dict[str, str]:
        """
        Spec 6.2: Partition rules.
        """
        # Formulate widget shape bin string
        w = self.widget_signature
        shape = f"T({w.get('text_input',0)})-D({w.get('dropdown',0)})-C({w.get('checkbox',0)})-U({w.get('file_upload',0)})-B({w.get('button',0)})"
        
        return {
            'ats_family': self.ats_family,
            'page_type': self.page_type,
            'widget_shape_bin': shape,
            'domain': self.domain_signature.get('registrable_domain', '*')
        }

class FingerprintBuilder:
    """
    Builds fingerprints from UI state.
    """
    
    def build(self, ui_elements: List[UIElement], url: str, title: str) -> ConditionFingerprint:
        fp = ConditionFingerprint()
        
        # 1. Domain Signature
        # Basic domain extraction
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            # naive registrable domain (better: tldextract)
            parts = domain.split('.')
            if len(parts) >= 2:
                reg_domain = ".".join(parts[-2:])
            else:
                reg_domain = domain
            fp.domain_signature = {'registrable_domain': reg_domain}
        except:
            fp.domain_signature = {'registrable_domain': 'unknown'}

        # 2. Widget Signature (Counts)
        counts = {}
        for el in ui_elements:
            counts[el.type] = counts.get(el.type, 0) + 1
        fp.widget_signature = counts
        
        # 3. Text Signature
        labels_norm = sorted([el.ocr_text_norm for el in ui_elements if el.ocr_text_norm and el.type in ['text_input', 'dropdown', 'checkbox', 'file_upload']])
        buttons_norm = sorted([el.ocr_text_norm for el in ui_elements if el.ocr_text_norm and 'button' in el.type])
        fp.text_signature = {
            'labels_norm': labels_norm,
            'buttons_norm': buttons_norm
        }
        
        # 4. Layout Signature (Buckets)
        # Simplified grid: 4x4
        # Just capturing where Primary CTAs are
        layout_buckets = []
        for el in ui_elements:
             if 'button' in el.type and el.ocr_text_norm in ['next', 'continue', 'submit']:
                 cx, cy = el.center
                 layout_buckets.append({'hint': 'primary_cta', 'x': int(cx), 'y': int(cy)})
        fp.layout_signature = {'buckets': layout_buckets}
        
        # 5. State Signature
        state = {'modal_present': any(el.type == 'modal' for el in ui_elements)}
        fp.state_signature = state
        
        # Attempt ATS/Page Classification (Heuristic)
        self._classify_context(fp, url, title)
            
        return fp

    def _classify_context(self, fp: ConditionFingerprint, url: str, title: str):
        # Simple keywords
        url_lower = url.lower()
        if 'greenhouse' in url_lower: fp.ats_family = 'greenhouse'
        elif 'lever' in url_lower: fp.ats_family = 'lever'
        elif 'workday' in url_lower: fp.ats_family = 'workday'
        
        # Page Type
        txt = " ".join(fp.text_signature['labels_norm'] + fp.text_signature['buttons_norm'])
        if 'resume' in txt or 'cv' in txt: fp.page_type = 'upload'
        elif 'first name' in txt: fp.page_type = 'personal_info'
        elif 'submit' in fp.text_signature['buttons_norm']: fp.page_type = 'review'

    @staticmethod
    def calculate_delta(f1: ConditionFingerprint, f2: ConditionFingerprint) -> float:
        """
        Spec 6.4: Recommended delta formula.
        """
        # 1. Widget Sim
        keys = set(f1.widget_signature.keys()) | set(f2.widget_signature.keys())
        diffs = []
        for k in keys:
            a = f1.widget_signature.get(k, 0)
            b = f2.widget_signature.get(k, 0)
            denom = max(1, a, b, 3)
            diffs.append(abs(a - b) / denom)
        
        widget_sim = 1.0
        if diffs:
            widget_sim = max(0.0, 1.0 - sum(diffs) / len(diffs))
            
        # 2. Text Sim (Jaccard)
        s1 = set(f1.text_signature.get('labels_norm', []) + f1.text_signature.get('buttons_norm', []))
        s2 = set(f2.text_signature.get('labels_norm', []) + f2.text_signature.get('buttons_norm', []))
        
        text_sim = 0.0
        if not s1 and not s2:
            text_sim = 1.0
        else:
            intersection = len(s1 & s2)
            union = len(s1 | s2)
            text_sim = intersection / union if union > 0 else 0.0
            
        # 3. Overall Sim
        # Weights: 0.35 widget, 0.45 text, 0.20 others
        overall_sim = 0.35 * widget_sim + 0.65 * text_sim # Simplified
        
        return 1.0 - overall_sim
