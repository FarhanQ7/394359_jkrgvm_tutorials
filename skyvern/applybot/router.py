import structlog
from typing import Optional, Dict, Any, List
import litellm

# Litellm config
# Ensure OLLAMA_API_BASE is set in environment if needed
# litellm.api_base = "http://localhost:11434" 

LOG = structlog.get_logger()

class LLMRouter:
    """
    Routes decisions to the appropriate intelligence layer:
    1. Local VLM (Ollama/Qwen3) -> Grounding, Simple classification
    2. Local/Cheap Text LLM -> Screening Questions
    3. Cloud VLM -> Escalation (complex verification, unknown widgets)
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        import os
        
        self.provider = os.getenv("LLM_PROVIDER", "none").lower()
        self.local_model = os.getenv("LLM_LOCAL_MODEL", "ollama/qwen3-vl:8b")
        self.cloud_model = os.getenv("LLM_CLOUD_MODEL", "gpt-4-vision-preview")
        self.text_model = os.getenv("LLM_TEXT_MODEL", "ollama/llama3")
        
        api_base = os.getenv("LLM_API_BASE")
        api_key = os.getenv("LLM_API_KEY")
        ollama_base = os.getenv("OLLAMA_API_BASE")
        
        # Redaction-safe logging
        log_ctx = {
            "provider": self.provider,
            "api_base_set": bool(api_base),
            "api_key_set": bool(api_key),
            "ollama_base_set": bool(ollama_base)
        }
        
        if self.provider != "none":
            if not api_base and not ollama_base:
                # Assuming one of them is needed depending on provider, 
                # but spec implies strict checks. 
                # If provider is OpenAI-like, we need api_key.
                pass

            if self.provider in ["openai", "azure", "deepinfra"]:
                if not api_key:
                    LOG.error("Missing LLM_API_KEY for provider", **log_ctx)
                    raise ValueError(f"LLM_API_KEY is required for provider '{self.provider}'")
            
            LOG.info("LLM Router Configured", **log_ctx)
            
            if api_base: litellm.api_base = api_base
            if api_key: litellm.api_key = api_key
        else:
            LOG.warning("LLM_PROVIDER is 'none'. Fallback routing disabled.", **log_ctx) 
        
    async def grounding(self, crop_image_bytes: bytes, ui_elements: List[Any], instruction: str) -> Optional[Dict]:
        """
        Ask the Local VLM to identify the correct element for an instruction.
        Returns the element_id or action JSON.
        """
        # Formulate prompt with "Visual Pruning" (only the crop)
        # TODO: Implement actual image encoding for litellm
        
        # Short context prompt
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Find the widget for: {instruction}. Return JSON {{'element_id': ...}}"},
                    # {"type": "image_url", "image_url": "data:image/jpeg;base64,..."} 
                ]
            }
        ]
        
        try:
            # response = await litellm.acompletion(model=self.local_model, messages=messages)
            # parse response
            pass
        except Exception as e:
            LOG.error(f"Grounding failed: {e}")
            return None
            
        return None # Stub

    async def answer_screening_question(self, question: str, context_facts: Dict, constraints: Dict) -> str:
        """
        Use cheap text model to answer questions based on the Candidate Profile (Fact Sheet).
        """
        fact_sheet = "\n".join([f"{k}: {v}" for k,v in context_facts.items()])
        
        prompt = f"""
        You are applying for a job. Answer this question using ONLY the facts provided.
        Question: {question}
        
        Facts:
        {fact_sheet}
        
        Constraints: {constraints}
        
        Answer:
        """
        
        # response = await litellm.acompletion(model=self.text_model, messages=[{"role": "user", "content": prompt}])
        # return response.choices[0].message.content
        return "Yes" # Stub

    async def escalate(self, full_screenshot_bytes: bytes, history: List[str]) -> str:
        """
        Call the robust Cloud VLM when stuck.
        """
        LOG.warning("ESCALATING to Cloud VLM")
        # Expensive call logic here
        return "commands"
