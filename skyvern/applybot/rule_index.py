from typing import Dict, List, Set, Any
from skyvern.applybot.rule_store import RuleStore

class RuleIndex:
    """
    In-memory coarse index mapping keys to rule IDs.
    """
    
    def __init__(self, store: RuleStore):
        self.store = store
        self._index: Dict[str, Set[str]] = {} # key -> Set[rule_id]
        self._refresh_index()
        
    def _refresh_index(self):
        """
        Rebuild index from store.
        """
        self._index = {}
        for rule in self.store.list_active_rules():
            # Index by coarse traits
            # Key 1: Domain
            domain = rule.coarse_key.get('domain', '*')
            self._add(f"domain:{domain}", rule.rule_id)
            
            # Key 2: ATS
            ats = rule.coarse_key.get('ats_family', '*')
            self._add(f"ats:{ats}", rule.rule_id)
            
            # Key 3: PageType
            pt = rule.coarse_key.get('page_type', '*')
            self._add(f"page:{pt}", rule.rule_id)

    def _add(self, key: str, rule_id: str):
        if key not in self._index:
            self._index[key] = set()
        self._index[key].add(rule_id)
        
    def retrieve(self, fingerprint_coarse: Dict[str, str]) -> List[str]:
        """
        Retrieve candidate rule IDs.
        """
        candidates = set()
        
        # Simple Union Strategy for now
        # Better: Intersection of applicable constraints
        
        dom = fingerprint_coarse.get('domain', 'unknown')
        ats = fingerprint_coarse.get('ats_family', 'unknown')
        pt = fingerprint_coarse.get('page_type', 'unknown')
        
        # 1. Exact Domain Matches
        candidates.update(self._index.get(f"domain:{dom}", set()))
        candidates.update(self._index.get("domain:*", set()))
        
        # 2. ATS Matches
        candidates.update(self._index.get(f"ats:{ats}", set()))
        
        # 3. Page Type Matches
        candidates.update(self._index.get(f"page:{pt}", set()))
        
        return list(candidates)
