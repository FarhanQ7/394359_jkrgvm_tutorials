from typing import Dict, List, Optional
import structlog
from dataclasses import asdict
from skyvern.applybot.rule_engine import Rule

LOG = structlog.get_logger()

class RuleStore:
    """
    Storage layer for Rules.
    In-memory MVP, adaptable to DB/Postgres.
    """
    
    def __init__(self):
        self._rules: Dict[str, Rule] = {}
        self._rule_stats: Dict[str, Dict] = {} # rule_id -> stats
        
    def add_rule(self, rule: Rule):
        self._rules[rule.rule_id] = rule
        
    def get_rule(self, rule_id: str) -> Optional[Rule]:
        return self._rules.get(rule_id)
        
    def list_active_rules(self) -> List[Rule]:
        return [r for r in self._rules.values() if r.active]
    
    def update_rule_stats(self, rule_id: str, success: bool):
        if rule_id not in self._rule_stats:
            self._rule_stats[rule_id] = {'attempts': 0, 'successes': 0, 'failures': 0}
            
        stats = self._rule_stats[rule_id]
        stats['attempts'] += 1
        if success:
            stats['successes'] += 1
        else:
            stats['failures'] += 1
            
    def get_rule_success_rate(self, rule_id: str) -> float:
        stats = self._rule_stats.get(rule_id, {'attempts': 0, 'successes': 0})
        # Bayesian smoothing: (success + alpha) / (attempts + alpha + beta)
        alpha, beta = 2, 2
        return (stats['successes'] + alpha) / (stats['attempts'] + alpha + beta)

    def load_starter_pack(self):
        """
        Load Appendix C starter rules.
        """
        # Placeholder for actual rules json/logic
        LOG.info("Loading starter rule pack...")
        pass
