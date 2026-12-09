#!/usr/bin/env python3
"""
Health check script for Criminal Network Analysis System.
Checks all 6 services and reports status.
"""

import requests
import sys
import time
from typing import Dict, Tuple

SERVICES = {
    "Backend (M1)": "http://localhost:8000/health",
    "NLP (M2)": "http://localhost:8001/health",
    "Graph (M3)": "http://localhost:8002/health",
    "Analysis (M4)": "http://localhost:8003/health",
    "Frontend (M5)": "http://localhost:5173",
    "AI Chat (M6)": "http://localhost:8004/health",
}

TIMEOUT = 5


def check_service(name: str, url: str) -> Tuple[bool, str]:
    """Check a single service health endpoint."""
    try:
        response = requests.get(url, timeout=TIMEOUT)
        if response.status_code == 200:
            if name == "Frontend (M5)":
                return True, f"running at {url}"
            data = response.json()
            status = data.get("status", "unknown")
            if status in ("healthy", "degraded"):
                details = []
                if "neo4j_connected" in data:
                    details.append(f"neo4j: {'yes' if data['neo4j_connected'] else 'no'}")
                if "gemini_configured" in data:
                    details.append(f"gemini: {'yes' if data['gemini_configured'] else 'no'}")
                if "spacy_available" in data:
                    details.append(f"spacy: {'yes' if data['spacy_available'] else 'no'}")
                detail_str = f" ({', '.join(details)})" if details else ""
                return True, f"running at {url} [{status}]{detail_str}"
            return True, f"running at {url} [status: {status}]"
        else:
            return False, f"HTTP {response.status_code}"
    except requests.exceptions.ConnectionError:
        return False, "connection refused"
    except requests.exceptions.Timeout:
        return False, "timeout"
    except Exception as e:
        return False, f"error: {str(e)}"


def main():
    print("Criminal Network Analysis System - Health Check")
    print("=" * 60)
    
    all_healthy = True
    results = []
    
    for name, url in SERVICES.items():
        healthy, message = check_service(name, url)
        results.append((name, healthy, message))
        if not healthy:
            all_healthy = False
    
    # Print results
    for name, healthy, message in results:
        status = "[OK]" if healthy else "[FAIL]"
        print(f"{status:6} {name:20} {message}")
    
    print("=" * 60)
    if all_healthy:
        print("ALL SYSTEMS GO")
        return 0
    else:
        print("SOME SERVICES UNAVAILABLE")
        return 1


if __name__ == "__main__":
    sys.exit(main())