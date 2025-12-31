from typing import List, Optional, Tuple
import structlog
from skyvern.applybot.perception_adapter import UIElement

LOG = structlog.get_logger()

class SelectorResolver:
    """
    Deterministic DSL resolver for finding UIElements.
    Syntax: type:predicate(args)
    Example: text_input:label_contains(email)
    """

    def resolve(self, selector: str, elements: List[UIElement]) -> Tuple[Optional[UIElement], float]:
        """
        Returns (Best Element, internal confidence 0-1)
        """
        if not selector: return None, 0.0
        
        try:
            parts = selector.split(':')
            type_filter = parts[0]
            predicates = parts[1].split('&') if len(parts) > 1 else []
            
            # 1. Filter by Type
            candidates = [e for e in elements if e.type == type_filter or type_filter == '*']
            if not candidates: return None, 0.0
            
            # 2. Apply Predicates
            for pred in predicates:
                if 'label_contains' in pred:
                    val = self._extract_arg(pred)
                    candidates = [e for e in candidates if e.label_text and val in e.label_text.lower()]
                elif 'text_any' in pred: # For buttons
                    vals = [v.strip() for v in self._extract_arg(pred).split(',')]
                    candidates = [e for e in candidates if e.ocr_text_norm and any(v in e.ocr_text_norm for v in vals)]
                elif 'below' in pred:
                    # TODO: Geometric predicates
                    pass
            
            if not candidates: return None, 0.0
            
            # 3. Tie-break: Confidence -> Lexical ID -> Top-Left
            candidates.sort(key=lambda e: (-e.confidence, e.element_id))
            
            return candidates[0], 1.0 # High confidence if matched deterministic predicates
            
        except Exception as e:
            LOG.error(f"Selector resolution error: {e}")
            return None, 0.0

    def _extract_arg(self, pred: str) -> str:
        return pred.split('(')[1].strip(')').lower()
