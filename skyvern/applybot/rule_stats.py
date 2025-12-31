from typing import Dict
import structlog

LOG = structlog.get_logger()

class RuleStats:
    """
    Manages success/failure statistics for rules.
    Used for tie-breaking and promotion gating.
    """
    
    def __init__(self):
        # In-memory store (should be DB backed)
        self._stats: Dict[str, Dict[str, int]] = {} 
        
    def update(self, rule_id: str, success: bool):
        if rule_id not in self._stats:
            self._stats[rule_id] = {'attempts': 0, 'successes': 0, 'failures': 0}
            
        s = self._stats[rule_id]
        s['attempts'] += 1
        if success:
            s['successes'] += 1
        else:
            s['failures'] += 1
    
    def get_success_rate(self, rule_id: str) -> float:
        s = self._stats.get(rule_id)
        if not s: return 0.5 # Neutral prior
        
        # Bayesian smoothing (Beta(2,2))
        alpha, beta = 2, 2
        return (s['successes'] + alpha) / (s['attempts'] + alpha + beta)
        
    def get_stats(self, rule_id: str) -> Dict[str, int]:
        return self._stats.get(rule_id, {'attempts': 0, 'successes': 0, 'failures': 0})
