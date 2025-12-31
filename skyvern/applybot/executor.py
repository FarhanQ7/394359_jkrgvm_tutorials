from typing import Dict, Any, Literal
import structlog
from skyvern.applybot.perception_adapter import UIElement
from skyvern.applybot.widget_handlers import get_handler

LOG = structlog.get_logger()

class Executor:
    """
    Adapter layer to execute typed actions on UIElements.
    """
    
    async def execute(self, page, action_type: str, target: UIElement, value: Any = None) -> bool:
        """
        Execute action.
        """
        LOG.info(f"Executing {action_type} on {target.stable_key} value={value}")
        
        handler = get_handler(action_type)
        if not handler:
            LOG.error(f"No handler for action type {action_type}")
            return False
            
        # Construct descriptor expected by handlers
        descriptor = {
            'bbox': target.bbox,
            'dom_selector': target.dom_selector,
            'ocr_text': target.ocr_text_norm
        }
        
        try:
            return await handler.execute(page, descriptor, value)
        except Exception as e:
            LOG.error(f"Execution failed: {e}")
            return False
