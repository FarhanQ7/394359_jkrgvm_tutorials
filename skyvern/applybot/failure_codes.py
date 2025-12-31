from enum import Enum

class ApplyBotFailureCode(str, Enum):
    CAPTCHA_ENCOUNTERED = "CAPTCHA_ENCOUNTERED"
    LOGIN_REQUIRED = "LOGIN_REQUIRED"
    UPLOAD_FAILED = "UPLOAD_FAILED"
    VALIDATION_ERRORS_PRESENT = "VALIDATION_ERRORS_PRESENT" 
    UNKNOWN_WIDGET = "UNKNOWN_WIDGET"
    LOOP_DETECTED = "LOOP_DETECTED"
    MODEL_LOW_CONFIDENCE_BUDGET_EXCEEDED = "MODEL_LOW_CONFIDENCE_BUDGET_EXCEEDED"
    SITE_BLOCKED = "SITE_BLOCKED"
    NEEDS_HUMAN_INTERVENTION = "NEEDS_HUMAN_INTERVENTION"

class ApplyBotException(Exception):
    def __init__(self, code: ApplyBotFailureCode, message: str, evidence: dict = None):
        self.code = code
        self.message = message
        self.evidence = evidence or {}
        super().__init__(self.message)
