from typing import List, Dict
import structlog
from skyvern.applybot.rule_engine import Rule
from skyvern.applybot.rule_store import RuleStore
from skyvern.applybot.rule_stats import RuleStats

LOG = structlog.get_logger()

class RuleLifecycle:
    """
    Manages rule promotion: Candidate -> Provisional -> Active.
    """
    
    def __init__(self, store: RuleStore, stats: RuleStats):
        self.store = store
        self.stats = stats
        
    def process_candidate(self, candidate: Rule, verification_passed: bool):
        """
        Decide fate of a candidate rule after its first run.
        """
        if verification_passed:
            LOG.info(f"Candidate {candidate.rule_id} PASSED verification. Promoting to PROVISIONAL.")
            candidate.active = True
            # In a real system, maybe set 'provisional' flag
            # For MVP, just activate it but it starts with 0 stats
            self.store.add_rule(candidate)
            self.stats.update(candidate.rule_id, success=True)
        else:
            LOG.warning(f"Candidate {candidate.rule_id} FAILED verification. Discarding.")
            # Discard or archive
            pass
            
    def check_for_demotion(self, rule_id: str):
        """
        Check if an active rule should be demoted due to poor performance.
        """
        rate = self.stats.get_success_rate(rule_id)
        if rate < 0.2: # Threshold
             rule = self.store.get_rule(rule_id)
             if rule:
                 LOG.warning(f"Demoting Rule {rule_id} due to poor success rate ({rate:.2f})")
                 rule.active = False
