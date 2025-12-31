import os
import aiofiles
import structlog
from typing import Dict, Any, Literal
import json

LOG = structlog.get_logger()

class ArtifactStore:
    """
    Manages storage of run artifacts (screenshots, raw JSON).
    Initially local filesystem.
    """
    
    def __init__(self, base_path: str = "artifacts"):
        self.base_path = base_path
        os.makedirs(self.base_path, exist_ok=True)
        
    def _get_run_path(self, run_id: str) -> str:
        path = os.path.join(self.base_path, "runs", run_id)
        os.makedirs(path, exist_ok=True)
        return path
        
    def _get_step_path(self, run_id: str, step_index: int) -> str:
        run_path = self._get_run_path(run_id)
        step_path = os.path.join(run_path, "steps", str(step_index))
        os.makedirs(step_path, exist_ok=True)
        return step_path

    async def save_image(self, run_id: str, step_index: int, tag: Literal["before", "after"], content_bytes: bytes) -> str:
        """
        Save screenshot. Returns local path or URI.
        """
        step_path = self._get_step_path(run_id, step_index)
        filename = f"{tag}.png"
        full_path = os.path.join(step_path, filename)
        
        try:
            async with aiofiles.open(full_path, "wb") as f:
                await f.write(content_bytes)
            return full_path
        except Exception as e:
            LOG.error(f"Failed to save image artifact: {e}")
            return ""

    async def save_json(self, run_id: str, step_index: int, tag: str, content: Any) -> str:
        """
        Save structural data (YOLO output, OCR, Fingerprint).
        """
        step_path = self._get_step_path(run_id, step_index)
        filename = f"{tag}.json"
        full_path = os.path.join(step_path, filename)
        
        try:
            async with aiofiles.open(full_path, "w") as f:
                await f.write(json.dumps(content, default=str, indent=2))
            return full_path
        except Exception as e:
             LOG.error(f"Failed to save json artifact: {e}")
             return ""
