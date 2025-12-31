from typing import Dict, Optional
from skyvern.applybot.deterministic_controller import DeterministicController
from skyvern.schemas.applybot import ApplicationRunRequest

class ControllerManager:
    """
    Singleton manager to hold stateful DeterministicController instances
    keyed by task_id.
    """
    _controllers: Dict[str, DeterministicController] = {}
    
    @classmethod
    def get_controller(cls, task_id: str) -> Optional[DeterministicController]:
        return cls._controllers.get(task_id)
        
    @classmethod
    def create_controller(cls, task_id: str, request: ApplicationRunRequest) -> DeterministicController:
        controller = DeterministicController(request)
        # Verify run_id matches task_id/application_id strategy
        # Usually request.applybot_application_id is passed, but we might want to override or align
        # For now, just store it.
        cls._controllers[task_id] = controller
        return controller
        
    @classmethod
    def remove_controller(cls, task_id: str):
        if task_id in cls._controllers:
            del cls._controllers[task_id]
