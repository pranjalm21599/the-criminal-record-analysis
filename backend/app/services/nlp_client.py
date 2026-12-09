import httpx
from typing import Dict, Any, List, Optional
from app.config import settings


class NLPClient:
    def __init__(self):
        self.base_url = settings.NLP_SERVICE_URL
        self.timeout = 30.0
    
    async def extract_from_text(self, text: str) -> Dict[str, Any]:
        """Extract entities from raw text."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/extract/text",
                    json={"text": text}
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"entities": [], "error": f"NLP service unavailable: {str(e)}"}
            except httpx.HTTPStatusError as e:
                return {"entities": [], "error": f"NLP service error: {e.response.status_code}"}
    
    async def extract_from_fir(self, fir_id: int) -> Dict[str, Any]:
        """Extract entities from a specific FIR."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/extract/fir/{fir_id}"
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"entities": [], "error": f"NLP service unavailable: {str(e)}"}
            except httpx.HTTPStatusError as e:
                return {"entities": [], "error": f"NLP service error: {e.response.status_code}"}
    
    async def extract_phones(self, text: str) -> List[str]:
        """Extract phone numbers from text."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/extract/phones",
                    json={"text": text}
                )
                response.raise_for_status()
                return response.json().get("phones", [])
            except Exception:
                return []
    
    async def extract_cdr(self, text: str) -> Dict[str, Any]:
        """Extract CDR patterns from text."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/extract/cdr",
                    json={"text": text}
                )
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"calls": []}
    
    async def batch_extract(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Batch extract entities from multiple texts."""
        async with httpx.AsyncClient(timeout=self.timeout * 2) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/extract/batch",
                    json={"texts": texts}
                )
                response.raise_for_status()
                return response.json().get("results", [])
            except Exception:
                return [{"entities": []} for _ in texts]


nlp_client = NLPClient()