import google.generativeai as genai
import chromadb
from sentence_transformers import SentenceTransformer
from neo4j import GraphDatabase
from typing import Dict, Any, List, Optional
import httpx
import json
import os
import logging
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)


class ChatEngine:
    def __init__(
        self,
        gemini_api_key: str,
        neo4j_uri: str,
        neo4j_user: str,
        neo4j_password: str,
        graph_service_url: str,
        analysis_service_url: str,
        backend_url: str,
        chroma_persist_dir: str
    ):
        # Configure Gemini
        if gemini_api_key and gemini_api_key != "your-gemini-api-key-here":
            genai.configure(api_key=gemini_api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            self.gemini_available = True
        else:
            self.model = None
            self.gemini_available = False
        
        # Neo4j for direct queries
        self.neo4j_driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        
        # Service URLs
        self.graph_service_url = graph_service_url
        self.analysis_service_url = analysis_service_url
        self.backend_url = backend_url
        
        # ChromaDB for semantic search
        self.chroma_client = chromadb.PersistentClient(path=chroma_persist_dir)
        self.collection = self.chroma_client.get_or_create_collection("evidence")
        
        # Embedding model
        try:
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            self.embeddings_available = True
        except Exception as e:
            logger.warning(f"Embeddings not available: {e}")
            self.embedder = None
            self.embeddings_available = False
        
        # Conversation memory
        self.conversations = defaultdict(list)
        self.max_history = 10
    
    def close(self):
        self.neo4j_driver.close()
    
    def _classify_intent(self, question: str) -> str:
        """Classify the type of question to route to appropriate data sources."""
        question_lower = question.lower()
        
        # Suspect/risk related
        if any(kw in question_lower for kw in ['suspect', 'risk', 'danger', 'threat', 'top', 'rank', 'score']):
            return "risk_analysis"
        
        # Connection/path related
        if any(kw in question_lower for kw in ['connect', 'link', 'path', 'between', 'relation', 'how is']):
            return "connection_analysis"
        
        # Financial/anomaly related
        if any(kw in question_lower for kw in ['financial', 'money', 'transaction', 'transfer', 'launder', 'anomaly', 'suspicious']):
            return "financial_analysis"
        
        # Call/communication related
        if any(kw in question_lower for kw in ['call', 'phone', 'communicat', 'contact', 'cdr']):
            return "communication_analysis"
        
        # Group/community related
        if any(kw in question_lower for kw in ['group', 'community', 'gang', 'network', 'cluster', 'ringleader']):
            return "community_analysis"
        
        # Case/FIR specific
        if any(kw in question_lower for kw in ['case', 'fir', 'crime', 'incident', 'police station']):
            return "case_analysis"
        
        # General summary
        if any(kw in question_lower for kw in ['summary', 'overview', 'show me', 'tell me', 'what']):
            return "general_summary"
        
        return "general_summary"
    
    async def _retrieve_evidence(self, intent: str, question: str) -> Dict[str, Any]:
        """Retrieve relevant evidence based on intent."""
        evidence = {
            "risk_scores": [],
            "connections": [],
            "financial_anomalies": [],
            "call_anomalies": [],
            "communities": [],
            "cases": [],
            "centrality": {},
            "graph_stats": {}
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Always get graph stats
            try:
                resp = await client.get(f"{self.graph_service_url}/graph/stats")
                if resp.status_code == 200:
                    evidence["graph_stats"] = resp.json()
            except Exception:
                pass
            
            # Route based on intent
            if intent in ["risk_analysis", "general_summary"]:
                try:
                    resp = await client.get(f"{self.analysis_service_url}/analysis/risk/all")
                    if resp.status_code == 200:
                        evidence["risk_scores"] = resp.json().get("risk_scores", [])
                except Exception:
                    pass
            
            if intent in ["connection_analysis", "general_summary"]:
                # Extract person names from question
                names = self._extract_names(question)
                if len(names) >= 2:
                    try:
                        resp = await client.get(
                            f"{self.graph_service_url}/graph/shortest-path",
                            params={"person1": names[0], "person2": names[1]}
                        )
                        if resp.status_code == 200:
                            evidence["connections"] = [resp.json()]
                    except Exception:
                        pass
            
            if intent in ["financial_analysis", "general_summary"]:
                try:
                    resp = await client.get(f"{self.analysis_service_url}/analysis/anomalies/transactions")
                    if resp.status_code == 200:
                        evidence["financial_anomalies"] = resp.json().get("anomalies", [])
                except Exception:
                    pass
            
            if intent in ["communication_analysis", "general_summary"]:
                try:
                    resp = await client.get(f"{self.analysis_service_url}/analysis/anomalies/calls")
                    if resp.status_code == 200:
                        evidence["call_anomalies"] = resp.json().get("anomalies", [])
                except Exception:
                    pass
            
            if intent in ["community_analysis", "general_summary"]:
                try:
                    resp = await client.get(f"{self.analysis_service_url}/analysis/communities")
                    if resp.status_code == 200:
                        evidence["communities"] = resp.json().get("communities", [])
                except Exception:
                    pass
            
            if intent in ["case_analysis", "general_summary"]:
                try:
                    resp = await client.get(f"{self.backend_url}/cases/")
                    if resp.status_code == 200:
                        evidence["cases"] = resp.json()
                except Exception:
                    pass
            
            if intent in ["risk_analysis", "general_summary"]:
                try:
                    resp = await client.get(f"{self.analysis_service_url}/analysis/centrality")
                    if resp.status_code == 200:
                        evidence["centrality"] = resp.json()
                except Exception:
                    pass
        
        # Semantic search over evidence
        if self.embeddings_available and self.embedder:
            try:
                query_embedding = self.embedder.encode(question).tolist()
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=5
                )
                evidence["semantic_matches"] = results.get("documents", [[]])[0]
            except Exception:
                pass
        
        return evidence
    
    def _extract_names(self, text: str) -> List[str]:
        """Extract potential person names from text."""
        # Simple extraction - in production, use NER
        words = text.split()
        names = []
        for i, word in enumerate(words):
            if word[0].isupper() and len(word) > 2:
                # Check if next word is also capitalized
                if i + 1 < len(words) and words[i+1][0].isupper():
                    names.append(f"{word} {words[i+1]}")
                else:
                    names.append(word)
        return names
    
    def _format_evidence(self, evidence: Dict[str, Any]) -> str:
        """Format evidence for LLM context."""
        parts = []
        
        if evidence["graph_stats"]:
            stats = evidence["graph_stats"]
            parts.append(f"GRAPH STATISTICS:\n"
                        f"Total Nodes: {stats.get('total_nodes', 0)}\n"
                        f"Total Relationships: {stats.get('total_relationships', 0)}\n"
                        f"Nodes by Type: {stats.get('nodes', {})}")
        
        if evidence["risk_scores"]:
            top_risks = evidence["risk_scores"][:10]
            risk_lines = [f"  {r['person']}: {r['score']} ({r['level']}) - {', '.join(r['factors'][:2])}" for r in top_risks]
            parts.append(f"TOP RISK SCORES:\n" + "\n".join(risk_lines))
        
        if evidence["connections"]:
            for conn in evidence["connections"]:
                if conn.get("found"):
                    path = conn.get("path", {})
                    nodes = path.get("nodes", [])
                    edges = path.get("edges", [])
                    path_str = " -> ".join([n["label"] for n in nodes])
                    parts.append(f"CONNECTION PATH:\n{path_str}")
        
        if evidence["financial_anomalies"]:
            anomalies = evidence["financial_anomalies"][:10]
            parts.append(f"FINANCIAL ANOMALIES ({len(anomalies)}):\n" + 
                        "\n".join([f"  {a['type']}: {a.get('description', '')}" for a in anomalies]))
        
        if evidence["call_anomalies"]:
            anomalies = evidence["call_anomalies"][:10]
            parts.append(f"CALL ANOMALIES ({len(anomalies)}):\n" + 
                        "\n".join([f"  {a['type']}: {a.get('description', '')}" for a in anomalies]))
        
        if evidence["communities"]:
            parts.append(f"DETECTED COMMUNITIES ({len(evidence['communities'])}):\n" +
                        "\n".join([f"  Community {c['community_id']}: {c['size']} members, ringleader: {c.get('ringleader', 'N/A')}" for c in evidence['communities']]))
        
        if evidence["centrality"]:
            cent = evidence["centrality"]
            if cent.get("degree"):
                top_degree = cent["degree"][:5]
                parts.append(f"DEGREE CENTRALITY (Top 5):\n" + 
                            "\n".join([f"  {c['name']}: {c['score']:.3f}" for c in top_degree]))
        
        if evidence.get("semantic_matches"):
            parts.append(f"RELEVANT EVIDENCE SNIPPETS:\n" + 
                        "\n".join([f"  - {m[:200]}" for m in evidence["semantic_matches"][:3]]))
        
        return "\n\n".join(parts)
    
    def _build_prompt(self, question: str, evidence: str, history: List[Dict]) -> str:
        """Build the prompt for Gemini."""
        history_str = ""
        if history:
            history_str = "PREVIOUS CONVERSATION:\n"
            for msg in history[-self.max_history:]:
                history_str += f"  User: {msg['user']}\n  Assistant: {msg['assistant']}\n"
        
        prompt = f"""You are an AI assistant for criminal network analysis. Answer the investigator's question using ONLY the evidence provided below.

RULES:
1. Answer ONLY from the provided evidence - do not invent facts
2. Cite specific evidence (risk scores, anomalies, paths, statistics) 
3. If evidence is insufficient, say so explicitly
4. Be concise and professional
5. Use plain language but include specific numbers and names

{history_str}

EVIDENCE:
{evidence}

QUESTION: {question}

ANSWER:"""
        
        return prompt
    
    async def ask(self, question: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Ask a question and get an evidence-backed answer."""
        if not self.gemini_available:
            return {
                "answer": "AI service not configured. Please set GEMINI_API_KEY in environment.",
                "sources": [],
                "conversation_id": conversation_id
            }
        
        # Generate conversation ID if not provided
        if not conversation_id:
            conversation_id = f"conv_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Get conversation history
        history = self.conversations.get(conversation_id, [])
        
        # Classify intent
        intent = self._classify_intent(question)
        
        # Retrieve evidence
        evidence = await self._retrieve_evidence(intent, question)
        
        # Format evidence
        evidence_str = self._format_evidence(evidence)
        
        # Build prompt
        prompt = self._build_prompt(question, evidence_str, history)
        
        # Query Gemini
        try:
            response = self.model.generate_content(prompt)
            answer = response.text
        except Exception as e:
            logger.error(f"Gemini error: {e}")
            answer = f"Error generating answer: {str(e)}"
        
        # Store in conversation history
        history.append({"user": question, "assistant": answer})
        self.conversations[conversation_id] = history[-self.max_history:]
        
        # Collect sources
        sources = []
        if evidence["risk_scores"]:
            sources.append("risk_scores")
        if evidence["connections"]:
            sources.append("graph_paths")
        if evidence["financial_anomalies"]:
            sources.append("transaction_anomalies")
        if evidence["call_anomalies"]:
            sources.append("call_anomalies")
        if evidence["communities"]:
            sources.append("communities")
        if evidence["centrality"]:
            sources.append("centrality")
        if evidence.get("semantic_matches"):
            sources.append("semantic_search")
        
        return {
            "answer": answer,
            "sources": sources,
            "conversation_id": conversation_id,
            "intent": intent
        }
    
    async def chat(self, message: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
        """Multi-turn chat with memory."""
        return await self.ask(message, conversation_id)
    
    def reset_conversation(self, conversation_id: str) -> bool:
        """Reset a conversation."""
        if conversation_id in self.conversations:
            del self.conversations[conversation_id]
            return True
        return False
    
    def get_sample_questions(self) -> List[str]:
        """Get sample questions for the UI."""
        return [
            "Who are the top suspects in this network?",
            "How is Ravi Kumar connected to Imran Sheikh?",
            "What suspicious financial patterns exist?",
            "Show me the criminal groups detected.",
            "Which transactions look like money laundering?",
            "Who are the key connectors in the network?",
            "Summarize the current investigation.",
            "What call patterns are suspicious?"
        ]