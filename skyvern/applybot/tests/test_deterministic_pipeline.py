import asyncio
import sys
import os

# Ensure path is set to root
sys.path.append("/Users/farhanqureshi/Documents/GitHub/skyvern")

from skyvern.applybot.perception_adapter import UIElement
from skyvern.applybot.fingerprint import FingerprintBuilder
from skyvern.applybot.rule_engine import RuleEngine, Rule
from skyvern.applybot.deterministic_controller import DeterministicController
from skyvern.schemas.applybot import ApplicationRunRequest, JobApplicationAssets, CandidateProfile
from skyvern.applybot.rule_store import RuleStore
from skyvern.applybot.rule_index import RuleIndex

def test_pipeline():
    print("🧪 Starting Deterministic Pipeline verification...")
    
    # 1. Mock UI State (Input + Button)
    elements = [
        UIElement(
            element_id="e1", type="text_input", label_text="Email", 
            bbox=[10,10,100,20], center=(55,15), confidence=0.9,
            ocr_text_norm="email address"
        ),
        UIElement(
            element_id="e2", type="button", label_text="Next", 
            ocr_text_norm="next",
            bbox=[100,100,150,120], center=(125,110), confidence=0.95
        )
    ]
    
    # 2. Test Fingerprinting
    print("👉 Testing FingerprintBuilder...")
    fb = FingerprintBuilder()
    fp = fb.build(elements, "https://jobs.lever.co/company/job", "Apply")
    
    print(f"   Fingerprint Coarse Key: {fp.coarse_key}")
    assert fp.ats_family == "lever"
    assert fp.widget_signature['text_input'] == 1
    assert "next" in fp.text_signature['buttons_norm']
    print("✅ Fingerprinting passed.")
    
    # 3. Test V2 Rule Engine Stack
    print("👉 Testing V2 Rule Engine Stack...")
    rule_store = RuleStore()
    rule_index = RuleIndex(rule_store)
    engine = RuleEngine()
    
    # Inject a matching rule
    test_rule = Rule(
        rule_id="test_rule_1",
        tier="ats",
        coarse_key={'ats_family': 'lever', 'page_type': 'unknown', 'domain': '*'},
        match_spec={'must_have_labels_any': ['email'], 'layout_hints': []},
        scoring={'weights': {'ats_family': 50, 'labels_sim': 50}},
        action_plan=[
            {'type': 'text_input', 'selector': 'text_input:label_contains(email)', 'value_ref': 'profile.email'}
        ]
    )
    rule_store.add_rule(test_rule)
    rule_index._refresh_index()
    
    # Retrieve & Score
    candidates_ids = rule_index.retrieve(fp.coarse_key)
    candidate_rules = [rule_store.get_rule(rid) for rid in candidates_ids]
    
    print(f"   Candidates found: {len(candidate_rules)}")
    best_rule = engine.select_best_rule(candidate_rules, fp)
    
    if best_rule:
        print(f"   Best Rule: {best_rule.rule_id}")
    else:
        print("   ❌ No rule selected!")
        
    assert best_rule is not None
    assert best_rule.rule_id == "test_rule_1"
    print("✅ Rule Engine passed.")
    
    # 4. Test Selector Resolution (Controller Component)
    print("👉 Testing Selector Resolution...")
    req = ApplicationRunRequest(
        user_id="test", 
        job_url="http://test.com", 
        candidate_profile=CandidateProfile(first_name="Test", last_name="User", email="test@example.com", phone="123"), 
        assets=JobApplicationAssets(resume_url="http://test.com/resume.pdf"), 
        applybot_application_id="test"
    )
    ctrl = DeterministicController(req)
    
    target, conf = ctrl.selector_resolver.resolve("text_input:label_contains(email)", elements)
    print(f"   Resolved Target: {target.element_id if target else 'None'} (Conf: {conf})")
    
    assert target is not None
    assert target.element_id == "e1"
    
    # Test text_any
    target_btn, conf = ctrl.selector_resolver.resolve("button:text_any(next, submit)", elements)
    print(f"   Resolved Button: {target_btn.element_id if target_btn else 'None'} (Conf: {conf})")
    assert target_btn is not None
    assert target_btn.element_id == "e2"
    
    print("✅ Selector Resolution passed.")
    
    print("🎉 All Tests Passed!")

if __name__ == "__main__":
    test_pipeline()
