import structlog
from typing import Optional, Dict, Any
from skyvern.applybot.fingerprint import ConditionFingerprint
from skyvern.applybot.rule_engine import Rule

LOG = structlog.get_logger()

class FallbackResolver:
    """
    Handles cases where no deterministic rule fires.
    Triggers LLM/VLM to propose a Candidate Rule.
    """
    
    def __init__(self, router=None):
        self.router = router # Injected LLMRouter
        
    async def resolve(self, fp: ConditionFingerprint, observation: Any) -> Optional[Rule]:
        """
        Ask LLM for a rule proposal.
        Returns a provisional 'candidate' Rule.
        """
        LOG.info("Triggering Fallback Resolver (LLM)...")
        
        # 1. Construct minimal context
        # Don't send full image if we can avoid it, but usually VLM needs it.
        # Send simplified UI state JSON
        context = {
            "fingerprint": fp.coarse_key,
            "elements": [
                {"type": e.type, "label": e.label_text, "text": e.ocr_text_norm} 
                for e in observation.ui_elements[:50] # Top 50 elements
            ]
        }
        
        # 2. Call Router (Stubbed for now)
        # prompt = "Given this UI, propose a deterministic rule to ADVANCE..."
        # response = await self.router.chat(prompt, image=...)
        
        # Mock Rule Proposal
        # In real impl, parse JSON from LLM
        proposed_rule = Rule(
            rule_id=f"candidate_{fp.coarse_key['domain']}_{fp.coarse_key['widget_shape_bin'][:10]}",
            active=False, # Must be vetted
            tier="domain",
            coarse_key=fp.coarse_key,
            match_spec={'target_widget_counts': fp.widget_signature}, # Overfit to this instance
            action_plan=[{'type': 'wait', 'value': 100}] # Placeholder
        )
        
        LOG.info(f"Proposed Candidate Rule: {proposed_rule.rule_id}")
        return proposed_rule
