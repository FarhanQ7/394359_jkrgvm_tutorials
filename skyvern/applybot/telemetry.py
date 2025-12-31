import structlog
from typing import Dict, Any, List, Optional
import time
import json

LOG = structlog.get_logger()

class Telemetry:
    """
    Structured event logger for the Deterministic Visual Orchestrator.
    Captures run_steps with high fidelity for debugging.
    """
    
    def log_step(
        self,
        run_id: str,
        step_index: int,
        url: str,
        fingerprint: Dict[str, Any],
        top_rules: List[Dict[str, Any]],
        selected_rule_id: Optional[str],
        actions: List[Dict[str, Any]],
        verification_summary: Dict[str, Any],
        artifacts: Dict[str, str], # ref paths
        stats_update: Optional[Dict[str, Any]] = None
    ):
        """
        Emits a structured log for a single step.
        """
        event = {
            "event": "run_step",
            "run_id": run_id,
            "step_index": step_index,
            "timestamp_iso": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "url": url,
            "fingerprint_coarse": fingerprint.get("coarse_key"),
            # Full fingerprint might be large, maybe log ref or abbreviated?
            # For debugging, we want it.
            "fingerprint_signatures": {k:v for k,v in fingerprint.items() if k != "coarse_key"},
            
            "candidates_count": len(top_rules),
            "top_candidates": [
                {
                    "rule_id": r['rule']['rule_id'], 
                    "score": r['score'], 
                    # "breakdown": r['score_breakdown'] # If available
                } for r in top_rules[:5] 
            ],
            
            "selected_rule_id": selected_rule_id,
            
            "actions_executed": actions,
            "verification": verification_summary,
            "rule_stats_delta": stats_update,
            
            "artifacts": artifacts
        }
        
        # Structure log it - this will go to whatever structlog backend is configured (JSON or Console)
        LOG.info("Step recorded", **event)
        
        # Should we also persist to DB? 
        # Typically yes, but for now we rely on logs.
