import structlog
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from skyvern.applybot.fingerprint import ConditionFingerprint

LOG = structlog.get_logger()

@dataclass
class Rule:
    """
    Spec 7.2 Rule Schema.
    """
    rule_id: str
    active: bool = True
    tier: str = 'global' # global, ats, domain
    priority: int = 0
    coarse_key: Dict[str, str] = field(default_factory=dict)
    
    match_spec: Dict[str, Any] = field(default_factory=dict)
    scoring: Dict[str, Any] = field(default_factory=lambda: {
        'weights': {'ats_family': 40, 'page_type': 20, 'widget_sim': 15, 'labels_sim': 15, 'layout_sim': 10},
        'min_score': 70
    })
    
    action_plan: List[Dict[str, Any]] = field(default_factory=list)
    verification_plan: List[Dict[str, Any]] = field(default_factory=list)

class RuleEngine:
    """
    Retrieves and scores rules.
    """
    def __init__(self):
        # In-memory rule store for now.
        # In production, this would be a DB/Redis loader.
        self._rules: List[Rule] = []
        self._load_starter_pack()
        
    def _load_starter_pack(self):
        # Appendix C: Starter rule pack (stub)
        pass

    def retrieve_candidates(self, fp: ConditionFingerprint) -> List[Rule]:
        """
        Broad filtering based on coarse key.
        """
        # For now, just return all active rules. 
        # Optimized: filter by ats_family or 'global' tier.
        candidates = []
        for r in self._rules:
            if not r.active: continue
            
            # Simple coarse filter
            # If rule is domain-specific, must match
            if r.tier == 'domain':
                if r.coarse_key.get('domain') != fp.domain_signature.get('registrable_domain'):
                    continue
            
            candidates.append(r)
        return candidates

    def score_rule(self, rule: Rule, fp: ConditionFingerprint) -> (float, Dict[str, float]):
        """
        Score rule against fingerprint.
        Returns (score, breakdown_dict).
        """
        w = rule.scoring.get('weights', {})
        score = 0
        breakdown = {}
        
        # 1. ATS Match (Critical)
        ats_key = rule.coarse_key.get('ats_family')
        val = 0
        if ats_key == fp.ats_family:
            val = w.get('ats_family', 40)
        elif ats_key == '*':
            val = w.get('ats_family', 40) * 0.5
        score += val
        breakdown['ats_family'] = val
            
        # 2. Page Type Match
        page_key = rule.coarse_key.get('page_type')
        val = 0
        if page_key == fp.page_type:
            val = w.get('page_type', 20)
        elif page_key == '*':
            val = w.get('page_type', 20) * 0.5
        score += val
        breakdown['page_type'] = val
            
        # 3. Label Overlap (Must-Haves)
        must_haves = rule.match_spec.get('must_have_labels_any', [])
        current_labels = set(fp.text_signature.get('labels_norm', []) + fp.text_signature.get('buttons_norm', []))
        
        val = 0
        if must_haves:
            matches = 0
            for mh in must_haves:
                # Flexible substring match
                if any(mh in lbl for lbl in current_labels):
                     matches += 1
            
            if matches > 0:
                 # Proportional score
                 val = w.get('labels_sim', 15) * (matches / len(must_haves))
        else:
            # If no must-haves specified, give partial credit? Or full?
            # Assuming full neutral credit if not specified
            val = w.get('labels_sim', 15)
        score += val
        breakdown['labels_sim'] = val
                 
        # 4. Widget Sim (Simplified)
        # Check against target_counts if present
        target_counts = rule.match_spec.get('target_widget_counts', {})
        val = 0
        if target_counts:
            diffs = []
            for k, target_val in target_counts.items():
                actual_val = fp.widget_signature.get(k, 0)
                denom = max(1, target_val, actual_val, 3)
                diffs.append(abs(target_val - actual_val) / denom)
            
            sim = max(0.0, 1.0 - sum(diffs)/len(diffs))
            val = w.get('widget_sim', 15) * sim
        else:
            val = w.get('widget_sim', 15)
        score += val
        breakdown['widget_sim'] = val

        # 5. Layout Sim (Buckets)
        bucket_hints = set(h['hint'] for h in rule.match_spec.get('layout_hints', []))
        val = 0
        if bucket_hints:
            fp_hints = set(b['hint'] for b in fp.layout_signature.get('buckets', []))
            inter = len(bucket_hints & fp_hints)
            union = len(bucket_hints | fp_hints)
            sim = inter / union if union > 0 else 0.0
            val = w.get('layout_sim', 10) * sim
        else:
            val = w.get('layout_sim', 10)
        score += val
        breakdown['layout_sim'] = val
        
        return score, breakdown

    def select_best_rule(self, candidates: List[Rule], fp: ConditionFingerprint) -> Optional[Rule]:
        if not candidates: return None
        
        scored = []
        for r in candidates:
            s, _ = self.score_rule(r, fp)
            min_s = r.scoring.get('min_score', 70)
            if s >= min_s:
                scored.append((s, r))
        
        scored.sort(key=lambda x: x[0], reverse=True)
        
        if scored:
            best_score, best_rule = scored[0]
            # LOG.info(f"Selected Rule: {best_rule.rule_id} Score: {best_score}")
            return best_rule
            
        return None
