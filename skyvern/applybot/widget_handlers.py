import asyncio
from typing import Any, Dict, Optional, List
import structlog

# Placeholder for Page type (Playwright)
# from playwright.async_api import Page, ElementHandle

LOG = structlog.get_logger()

class BaseHandler:
    async def execute(self, page, element_descriptor: Dict, value: Any) -> bool:
        """
        Execute interaction on the element.
        Returns True if successful.
        """
        raise NotImplementedError

    async def verify(self, page, element_descriptor: Dict, expected_value: Any) -> bool:
        """
        Verify if the action had the desired effect.
        """
        # Default: no verification
        return True

class ButtonClickHandler(BaseHandler):
    async def execute(self, page, element_descriptor: Dict, value: Any) -> bool:
        try:
            bbox = element_descriptor.get('bbox')
            if bbox:
                x, y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
                LOG.info(f"Clicking button at {x}, {y}")
                await page.mouse.click(x, y)
                return True
            return False
        except Exception as e:
            LOG.warning(f"Button click failed: {e}")
            return False

class TextInputHandler(BaseHandler):
    async def execute(self, page, element_descriptor: Dict, value: Any) -> bool:
        try:
            # Try to select by selector if available
            selector = element_descriptor.get('dom_selector')
            if selector:
                await page.fill(selector, str(value))
                return True
            
            # Fallback: Click center and type (visual grounding)
            # This relies on the PerceptionAdapter's bbox
            bbox = element_descriptor.get('bbox')
            if bbox:
                x, y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
                await page.mouse.click(x, y)
                await page.keyboard.type(str(value))
                return True
                
            return False
        except Exception as e:
            LOG.warning(f"TextInputHandler failed: {e}")
            return False

class FileUploadHandler(BaseHandler):
    """
    Tiered upload strategy:
    1. Standard setInputFiles (if input[type=file] is widespread)
    2. Force visibility + setInputFiles
    3. JS Injection (Nuclear option)
    """
    async def execute(self, page, element_descriptor: Dict, value: Any) -> bool:
        # value is a list of file paths
        files = value if isinstance(value, list) else [value]
        
        # Tier 1: Try finding a file input nearby
        try:
            # Heuristic: if element_descriptor points to a "Upload Resume" button,
            # we look for a file input in the vicinity or just global file input if there's only one.
            
            file_input = await page.query_selector("input[type='file']")
            if file_input:
                # Check visibility
                is_hidden = await file_input.evaluate("el => el.hidden || el.style.display === 'none' || el.style.opacity === '0'")
                if not is_hidden:
                    await file_input.set_input_files(files)
                    return True
                
                # Tier 2: Force visibility
                LOG.info("Forcing file input visibility")
                await file_input.evaluate("el => { el.style.display = 'block'; el.style.opacity = '1'; el.style.visibility = 'visible'; }")
                await file_input.set_input_files(files)
                return True
                
        except Exception as e:
            LOG.warning(f"Tier 1/2 Upload failed: {e}")

        # Tier 3: JS Injection / Drop event (Stub for now, but logged explicitly)
        LOG.warning("Tier 3 Upload (JS Injection) not yet implemented")
        return False

class DatePickerHandler(BaseHandler):
    """
    Date picker strategy:
    1. Text entry (if it allows typing)
    2. Picker interaction (visual)
    """
    async def execute(self, page, element_descriptor: Dict, value: Any) -> bool:
        # Value is expected to be YYYY-MM-DD or MM/DD/YYYY
        
        # Strategy 1: Try typing first (safest/fastest)
        text_handler = TextInputHandler()
        success = await text_handler.execute(page, element_descriptor, value)
        if success:
            # TODO: Verify if it stuck
            return True
            
        # Strategy 2: Click and Navigate
        # This requires visual navigation logic (Perception -> decide click).
        # We would use the deterministic controller to re-loop here.
        # For this handler, we just define the intent.
        
        return False

HANDLERS = {
    'text_input': TextInputHandler(),
    'file_upload': FileUploadHandler(),
    'date_picker': DatePickerHandler(),
    'checkbox': BaseHandler(), # Stub
    'button_click': ButtonClickHandler(),
}

def get_handler(widget_type: str) -> BaseHandler:
    return HANDLERS.get(widget_type, BaseHandler())
