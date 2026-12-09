import httpx
from typing import Dict, Any, List
from app.config import settings


class AnalysisClient:
    def __init__(self):
        self.base_url = settings.ANALYSIS_SERVICE_URL
        self.timeout = 60.0
    
    async def run_full_analysis(self) -> Dict[str, Any]:
        """Trigger full network analysis."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(f"{self.base_url}/analysis/run-full-analysis")
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"success": False, "error": f"Analysis service unavailable: {str(e)}"}
            except httpx.HTTPStatusError as e:
                return {"success": False, "error": f"Analysis service error: {e.response.status_code}"}
    
    async def get_centrality(self) -> Dict[str, Any]:
        """Get centrality measures."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/analysis/centrality")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {}
    
    async def get_communities(self) -> Dict[str, Any]:
        """Get detected communities."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/analysis/communities")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"communities": []}
    
    async def get_transaction_anomalies(self) -> Dict[str, Any]:
        """Get flagged transaction anomalies."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/analysis/anomalies/transactions")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"anomalies": []}
    
    async def get_call_anomalies(self) -> Dict[str, Any]:
        """Get flagged call anomalies."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/analysis/anomalies/calls")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"anomalies": []}
    
    async def get_all_risk_scores(self) -> List[Dict[str, Any]]:
        """Get risk scores for all persons."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/analysis/risk/all")
                response.raise_for_status()
                return response.json().get("risk_scores", [])
            except Exception:
                return []
    
    async def get_person_risk(self, person_name: str) -> Dict[str, Any]:
        """Get risk score for a specific person."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/analysis/risk/{person_name}")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"score": 0, "level": "LOW", "factors": []}


analysis_client = AnalysisClient()