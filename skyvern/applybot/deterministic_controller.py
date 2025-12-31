import asyncio
import structlog
import hashlib
import json
from enum import Enum, auto
from typing import List, Dict, Optional, Any, Literal

from skyvern.schemas.applybot import ApplicationRunRequest
from skyvern.applybot.perception_adapter import PerceptionAdapter, ObservationBundle, UIElement
from skyvern.applybot.router import LLMRouter
from skyvern.applybot.fingerprint import FingerprintBuilder, ConditionFingerprint

# V2 Modules
from skyvern.applybot.telemetry import Telemetry
from skyvern.applybot.artifact_store import ArtifactStore
from skyvern.applybot.rule_store import RuleStore
from skyvern.applybot.rule_index import RuleIndex
from skyvern.applybot.rule_engine import RuleEngine, Rule
from skyvern.applybot.selector_resolver import SelectorResolver
from skyvern.applybot.executor import Executor
from skyvern.applybot.verifier import Verifier
from skyvern.applybot.rule_stats import RuleStats
from skyvern.applybot.rule_lifecycle import RuleLifecycle
from skyvern.applybot.fallback_resolver import FallbackResolver

LOG = structlog.get_logger()

class ApplicationStage(Enum):
    LANDING = auto()
    UPLOADS = auto()
    PERSONAL_INFO = auto()
    QUESTIONS = auto()
    REVIEW = auto()
    SUBMIT = auto()
    CONFIRMATION = auto()
    UNKNOWN = auto()

class DeterministicController:
    """
    State machine controller for job applications (V2).
    Fully deterministic loop with Rule Engine, Verification, and Telemetry.
    """
    
    def __init__(self, request: ApplicationRunRequest):
        self.request = request
        self.run_id = request.applybot_application_id
        
        # 1. Init Core Modules
        self.perception = PerceptionAdapter()
        self.fingerprint_builder = FingerprintBuilder()
        self.router = LLMRouter()
        
        # 2. Init V2 Stack
        self.telemetry = Telemetry()
        self.artifact_store = ArtifactStore()
        self.rule_store = RuleStore()
        self.rule_index = RuleIndex(self.rule_store)
        self.rule_engine = RuleEngine() # Logic only
        self.selector_resolver = SelectorResolver()
        self.executor = Executor()
        self.verifier = Verifier()
        self.rule_stats = RuleStats()
        self.lifecycle = RuleLifecycle(self.rule_store, self.rule_stats)
        self.fallback = FallbackResolver(self.router)
        
        # State
        self.step_counter = 0
        self.max_steps = 30
        self.loop_counter = 0
        self.last_page_hash = None
        self.current_stage = ApplicationStage.LANDING
        self.last_fingerprint = None

    async def run_step(self, page) -> Literal["EXECUTED", "COMPLETED", "HANDOVER", "LOOP", "STOP"]:
        """
        Execute a single step of the application loop (V2).
        """
        self.step_counter += 1
        if self.step_counter > self.max_steps:
             LOG.error(f" Max steps reached ({self.max_steps}). Stopping.")
             return "STOP"
             
        # 1. Perception & Artifacts
        LOG.info(f"--- STEP {self.step_counter} ---", url=page.url)
        screenshot = await page.screenshot()
        obs = await self.perception.process_page(page, screenshot)
        
        LOG.info(f"Page Title: {obs.title}")
        LOG.info(f"Visible Elements: {len(obs.ui_elements)}")
        
        # Save Before Artifacts
        img_path = await self.artifact_store.save_image(self.run_id, self.step_counter, "before", screenshot)
        
        # 2. Fingerprinting
        fp = self.fingerprint_builder.build(obs.ui_elements, obs.url, obs.title)
        self._log_fingerprint(fp)
        
        LOG.info(f"Fingerprint Coarse Key: {fp.coarse_key}")
        
        # Check termination (Completion or Block)
        self.current_stage = self._detect_stage(fp, obs)
        LOG.info(f"Detected Stage: {self.current_stage.name}")
        
        if self.current_stage == ApplicationStage.CONFIRMATION:
            LOG.info("Confirmation confirmed. Task Completed.")
            return "COMPLETED"
        if self._is_blocked(obs):
            LOG.error("Access Blocked / Captcha Detected.")
            return "STOP"
        
        # 3. Rule Retrieval & Scoring
        candidates = self.rule_index.retrieve(fp.coarse_key)
        candidate_rules = [self.rule_store.get_rule(rid) for rid in candidates if self.rule_store.get_rule(rid)]
        
        LOG.info(f"Retrieved {len(candidate_rules)} candidate rules.")
        
        # Score
        scored_candidates = []
        for r in candidate_rules:
             score, breakdown = self.rule_engine.score_rule(r, fp)
             if score >= r.scoring.get('min_score', 70):
                 scored_candidates.append({'rule': r, 'score': score, 'breakdown': breakdown})
                 
        LOG.info(f"Scored {len(scored_candidates)} rules above threshold.")
        for sc in sorted(scored_candidates, key=lambda x: x['score'], reverse=True)[:3]:
            LOG.info(f" - Rule: {sc['rule'].rule_id} | Score: {sc['score']:.1f} | Breakdown: {sc['breakdown']}")
        
        scored_candidates.sort(key=lambda x: x['score'], reverse=True)
        
        # 4. Selection
        selected_rule = scored_candidates[0]['rule'] if scored_candidates else None
        
        # Fallback Trigger?
        if not selected_rule:
             candidate_rule = await self.fallback.resolve(fp, obs)
             if candidate_rule:
                 selected_rule = candidate_rule
                 # It's not in store yet, treated as specific instance
        
        actions_log = []
        verification_res = {'success': False, 'checks': {}}
        status = "EXECUTED"
        
        if selected_rule:
            LOG.info(f"SELECTED RULE: {selected_rule.rule_id} (Score: {scored_candidates[0]['score']:.1f})")
            # 5. Execution
            success = await self._execute_rule(page, selected_rule, obs, actions_log)
            # Log execution result
            for action in actions_log:
                LOG.info(f"Action: {action['type']} -> {action['status']} (Target: {action.get('target')})")
            
            # 6. Verification
            # Need post-state
            await page.wait_for_timeout(2000) # Settle
            screenshot_after = await page.screenshot()
            obs_after = await self.perception.process_page(page, screenshot_after)
            fp_after = self.fingerprint_builder.build(obs_after.ui_elements, obs_after.url, obs_after.title)
            
            await self.artifact_store.save_image(self.run_id, self.step_counter, "after", screenshot_after)
            
            if selected_rule.verification_plan:
                LOG.info("Verifying State Change (Explicit Plan)...")
                verification_res = self.verifier.verify(selected_rule.verification_plan, fp, fp_after, obs_after.ui_elements)
            else:
                 # Implicit verification: Page Changed?
                 delta = self.fingerprint_builder.calculate_delta(fp, fp_after)
                 verification_res = {'success': delta > 0.05, 'checks': {'page_changed': {'passed': delta > 0.05, 'delta': delta}}}
            
            LOG.info(f"Verification Result: {verification_res['success']} | Checks: {verification_res['checks']}")

            # 7. Stats & Lifecycle
            if not selected_rule.active: # It was a candidate
                self.lifecycle.process_candidate(selected_rule, verification_res['success'])
            else:
                self.rule_store.update_rule_stats(selected_rule.rule_id, verification_res['success'])
                
            if not verification_res['success']:
                LOG.warning(f"Rule {selected_rule.rule_id} failed verification.")
                status = "LOOP" # Or Handover?
                
        else:
            LOG.warning("No rule found and Fallback failed.")
            status = "HANDOVER"

        # 8. Telemetry
        self.telemetry.log_step(
            run_id=self.run_id,
            step_index=self.step_counter,
            url=obs.url,
            fingerprint=asdict(fp),
            top_rules=[{'rule': asdict(x['rule']), 'score': x['score']} for x in scored_candidates],
            selected_rule_id=selected_rule.rule_id if selected_rule else None,
            actions=actions_log,
            verification_summary=verification_res,
            artifacts={'before': img_path}
        )
        
        self.last_fingerprint = fp
        return status

    async def _execute_rule(self, page, rule: Rule, obs: ObservationBundle, log: List) -> bool:
        all_success = True
        for action_spec in rule.action_plan:
            # Resolve Selector
            target, conf = self.selector_resolver.resolve(action_spec.get('selector'), obs.ui_elements)
            
            if not target:
                log.append({'type': action_spec['type'], 'status': 'failed', 'reason': 'selector_unresolved'})
                all_success = False
                break
                
            # Resolve Value
            val = self._resolve_value(action_spec.get('value_ref'))
            
            # Execute
            success = await self.executor.execute(page, action_spec['type'], target, val)
            log.append({'type': action_spec['type'], 'status': 'success' if success else 'failed', 'target': target.stable_key})
            
            if not success:
                all_success = False
                break
        
        return all_success

    def _resolve_value(self, value_ref: Optional[str]) -> Any:
        if not value_ref: return None
        if value_ref.startswith('profile.'):
            field = value_ref.split('.')[1]
            return getattr(self.request.candidate_profile, field, None)
        if value_ref.startswith('assets.'):
            if 'resume' in value_ref: return self.request.assets.resume_url
        return value_ref

    def _is_blocked(self, obs: ObservationBundle) -> bool:
        # Detect captcha, 403, cloudflare
        txt = " ".join([e.ocr_text_norm or "" for e in obs.ui_elements]).lower()
        if "captcha" in txt or "access denied" in txt or "cloudflare" in txt:
            return True
        return False

    def _detect_stage(self, fp: ConditionFingerprint, obs: ObservationBundle) -> ApplicationStage:
        # Improved stage detection using fingerprint signatures
        txt_sig = " ".join(fp.text_signature.get('labels_norm', []) + fp.text_signature.get('buttons_norm', []))
        if "successfully applied" in txt_sig or "thank you" in txt_sig:
            return ApplicationStage.CONFIRMATION
        return ApplicationStage.UNKNOWN
    
    def _log_fingerprint(self, fp):
        # Helper to log
        pass

from dataclasses import asdict
