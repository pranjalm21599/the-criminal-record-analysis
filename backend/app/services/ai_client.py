import httpx
from typing import Dict, Any, List, Optional
from app.config import settings


class AIClient:
    def __init__(self):
        self.base_url = settings.ANALYSIS_SERVICE_URL.replace("8003", "8004")  # AI service on 8004
        self.timeout = 60.0
    
    async def ask_question(self, question: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Ask a question to the AI assistant."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                payload = {"question": question}
                if conversation_id:
                    payload["conversation_id"] = conversation_id
                
                response = await client.post(
                    f"{self.base_url}/chat/ask",
                    json=payload
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"answer": f"AI service unavailable: {str(e)}", "sources": []}
            except httpx.HTTPStatusError as e:
                return {"answer": f"AI service error: {e.response.status_code}", "sources": []}
    
    async def chat(self, message: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Multi-turn chat with memory."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                payload = {"message": message}
                if conversation_id:
                    payload["conversation_id"] = conversation_id
                
                response = await client.post(
                    f"{self.base_url}/chat/",
                    json=payload
                )
                response.raise_for_status()
                return response.json()
            except Exception as e:
                return {"response": f"AI service error: {str(e)}", "conversation_id": conversation_id}
    
    async def reset_conversation(self, conversation_id: str) -> Dict[str, Any]:
        """Reset a conversation."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/chat/reset",
                    json={"conversation_id": conversation_id}
                )
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"success": False}
    
    async def get_sample_questions(self) -> List[str]:
        """Get sample questions for the UI."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/chat/sample-questions")
                response.raise_for_status()
                return response.json().get("questions", [])
            except Exception:
                return [
                    "Who are the top suspects in this network?",
                    "How is Ravi Kumar connected to Imran Sheikh?",
                    "What suspicious financial patterns exist?",
                    "Show me the criminal groups detected."
                ]


ai_client = AIClient()