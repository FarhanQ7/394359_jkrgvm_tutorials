import structlog
from typing import Dict, Any, List, Optional
from skyvern.applybot.perception_adapter import UIElement
from skyvern.applybot.fingerprint import ConditionFingerprint, FingerprintBuilder

LOG = structlog.get_logger()

class Verifier:
    """
    Validation primitives for post-action checks.
    """
    
    def verify(self, plan: List[Dict[str, Any]], fp_before: ConditionFingerprint, fp_after: ConditionFingerprint, elements_after: List[UIElement]) -> Dict[str, Any]:
        """
        Run verification plan.
        Returns detailed result.
        """
        results = {}
        all_passed = True
        
        for check in plan:
            check_type = check.get('type')
            try:
                if check_type == 'page_changed':
                    delta = FingerprintBuilder.calculate_delta(fp_before, fp_after)
                    min_delta = check.get('min_delta', 0.1)
                    passed = delta >= min_delta
                    results['page_changed'] = {'passed': passed, 'delta': delta}
                    if not passed: all_passed = False
                    
                elif check_type == 'no_errors_present':
                    # Check for "error" or "invalid" in text or red text?
                    # Simple heuristic: text containing 'error' near input
                    errors = [e for e in elements_after if 'error' in (e.ocr_text_norm or '')]
                    passed = len(errors) == 0
                    results['no_errors_present'] = {'passed': passed, 'count': len(errors)}
                    if not passed: all_passed = False
                    
                elif check_type == 'upload_success':
                    # Check for file icon or "uploaded" text
                    found = any('uploaded' in (e.ocr_text_norm or '') or 'remove' in (e.ocr_text_norm or '') for e in elements_after)
                    passed = found
                    results['upload_success'] = {'passed': passed}
                    if not passed: all_passed = False
                    
                # Add more checks as needed
            except Exception as e:
                LOG.error(f"Verification check {check_type} failed logic: {e}")
                results[check_type] = {'passed': False, 'error': str(e)}
                all_passed = False
                
        return {'success': all_passed, 'checks': results}
