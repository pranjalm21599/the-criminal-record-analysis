import httpx
from typing import Dict, Any, List, Optional
from app.config import settings


class GraphClient:
    def __init__(self):
        self.base_url = settings.GRAPH_SERVICE_URL
        self.timeout = 30.0
    
    async def build_from_extraction(self, extraction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Build graph from NLP extraction output."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/graph/build/from-extraction",
                    json=extraction_data
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"success": False, "error": f"Graph service unavailable: {str(e)}"}
            except httpx.HTTPStatusError as e:
                return {"success": False, "error": f"Graph service error: {e.response.status_code}"}
    
    async def add_transaction(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add transaction to graph."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/graph/transaction",
                    json=transaction_data
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"success": False, "error": f"Graph service unavailable: {str(e)}"}
            except httpx.HTTPStatusError as e:
                return {"success": False, "error": f"Graph service error: {e.response.status_code}"}

    async def add_call(self, call_data: Dict[str, Any]) -> Dict[str, Any]:
        """Add call detail record edge to graph."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/graph/call",
                    json=call_data
                )
                response.raise_for_status()
                return response.json()
            except httpx.RequestError as e:
                return {"success": False, "error": f"Graph service unavailable: {str(e)}"}
            except httpx.HTTPStatusError as e:
                return {"success": False, "error": f"Graph service error: {e.response.status_code}"}
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get graph statistics."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/graph/stats")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"nodes": 0, "relationships": 0}
    
    async def search(self, query: str) -> List[Dict[str, Any]]:
        """Search entities in graph."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/graph/search", params={"q": query})
                response.raise_for_status()
                return response.json().get("results", [])
            except Exception:
                return []
    
    async def get_person_network(self, name: str, depth: int = 2) -> Dict[str, Any]:
        """Get ego network for a person."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/graph/person/{name}/network",
                    params={"depth": depth}
                )
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"nodes": [], "edges": []}
    
    async def get_shortest_path(self, person1: str, person2: str) -> Dict[str, Any]:
        """Find shortest path between two people."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(
                    f"{self.base_url}/graph/shortest-path",
                    params={"person1": person1, "person2": person2}
                )
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"path": [], "found": False}
    
    async def get_full_graph(self) -> Dict[str, Any]:
        """Get full graph for visualization."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(f"{self.base_url}/graph/full")
                response.raise_for_status()
                return response.json()
            except Exception:
                return {"nodes": [], "edges": []}


graph_client = GraphClient()