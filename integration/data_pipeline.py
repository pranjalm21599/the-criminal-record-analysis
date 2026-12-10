#!/usr/bin/env python3
"""
End-to-end data pipeline for Criminal Network Analysis System.
Loads sample data and runs full analysis.
"""

import requests
import json
import time
import sys
import os
from pathlib import Path

BASE_URL = os.getenv("API_URL", "http://localhost:8000")
GRAPH_URL = os.getenv("GRAPH_URL", BASE_URL)
ANALYSIS_URL = os.getenv("ANALYSIS_URL", BASE_URL)
AI_URL = os.getenv("AI_URL", BASE_URL)

SAMPLE_DIR = Path(__file__).parent.parent / "sample_data"


def wait_for_service(url: str, name: str, max_retries: int = 30) -> bool:
    """Wait for a service to become available."""
    print(f"Waiting for {name}...")
    for i in range(max_retries):
        try:
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                print(f"  {name} ready")
                return True
        except Exception:
            pass
        time.sleep(2)
    print(f"  {name} NOT READY after {max_retries * 2}s")
    return False


def create_case() -> int:
    """Create a new case."""
    print("Creating case...")
    resp = requests.post(f"{BASE_URL}/cases/", json={
        "title": "Mumbai-Delhi Linked Investigation",
        "description": "Robbery in Andheri (Mumbai) linked to fraud in Karol Bagh (Delhi) via shared suspects"
    })
    resp.raise_for_status()
    case = resp.json()
    print(f"  Created case: {case['case_number']} (ID: {case['id']})")
    return case['id']


def upload_fir(case_id: int, filepath: Path, label: str) -> int:
    """Upload an FIR file."""
    print(f"Uploading {label}...")
    with open(filepath, 'rb') as f:
        files = {'file': (filepath.name, f, 'text/plain')}
        data = {'case_id': str(case_id)}
        resp = requests.post(f"{BASE_URL}/upload/fir", files=files, data=data)
    resp.raise_for_status()
    result = resp.json()
    print(f"  {label}: {result['message']} (FIR ID: {result.get('fir_id')}, Entities: {result.get('entities_extracted')})")
    if result.get('warnings'):
        for w in result['warnings']:
            print(f"    Warning: {w}")
    return result.get('fir_id')


def upload_csv(case_id: int, filepath: Path, endpoint: str, label: str) -> int:
    """Upload a CSV file."""
    print(f"Uploading {label}...")
    with open(filepath, 'rb') as f:
        files = {'file': (filepath.name, f, 'text/csv')}
        data = {'case_id': str(case_id)}
        resp = requests.post(f"{BASE_URL}/upload/{endpoint}", files=files, data=data)
    resp.raise_for_status()
    result = resp.json()
    print(f"  {label}: {result['message']} (Records: {result.get('records_imported')})")
    if result.get('warnings'):
        for w in result['warnings']:
            print(f"    Warning: {w}")
    return result.get('records_imported')


def verify_graph():
    """Verify graph was built correctly."""
    print("Verifying graph...")
    resp = requests.get(f"{GRAPH_URL}/graph/stats")
    resp.raise_for_status()
    stats = resp.json()
    print(f"  Nodes: {stats['total_nodes']}  Relationships: {stats['total_relationships']}")
    for node_type, count in stats.get('nodes', {}).items():
        print(f"    {node_type}: {count}")
    return stats


def run_analysis():
    """Run full network analysis."""
    print("Running full network analysis...")
    resp = requests.post(f"{ANALYSIS_URL}/analysis/run-full-analysis", timeout=120)
    resp.raise_for_status()
    result = resp.json()
    summary = result.get('summary', {})
    print(f"  Analysis complete:")
    print(f"    Persons analyzed: {summary.get('total_persons', 0)}")
    print(f"    Communities detected: {summary.get('communities_detected', 0)}")
    print(f"    Transaction anomalies: {summary.get('transaction_anomalies', 0)}")
    print(f"    Call anomalies: {summary.get('call_anomalies', 0)}")
    print(f"    Risk levels - Critical: {summary.get('critical_count', 0)}, High: {summary.get('high_count', 0)}, Medium: {summary.get('medium_count', 0)}, Low: {summary.get('low_count', 0)}")
    
    # Print top risk scores
    risk_scores = result.get('risk_scores', [])
    if risk_scores:
        print("\n  Top Risk Scores:")
        for person in risk_scores[:10]:
            print(f"    {person['person']:<20} {person['score']:>5.1f}  {person['level']}")
            for factor in person['factors'][:2]:
                print(f"      - {factor}")
    return result


def ask_ai():
    """Ask AI a question."""
    print("\nQuerying AI Assistant...")
    question = "Who are the top suspects in this network and how are they connected?"
    resp = requests.post(f"{AI_URL}/chat/ask", json={"question": question}, timeout=60)
    if resp.status_code == 200:
        result = resp.json()
        print(f"  Q: {question}")
        print(f"  A: {result.get('answer', 'No answer')[:500]}...")
        if result.get('sources'):
            print(f"  Sources: {', '.join(result['sources'])}")
    else:
        print(f"  AI not configured or error: {resp.status_code}")


def main():
    print("=" * 60)
    print("Criminal Network Analysis System - Data Pipeline")
    print("=" * 60)
    
    # Wait for services
    services = [
        (f"{BASE_URL}/health", "Backend"),
        (f"{GRAPH_URL}/health", "Graph Service"),
        (f"{ANALYSIS_URL}/health", "Analysis Service"),
    ]
    
    for url, name in services:
        if not wait_for_service(url, name):
            print(f"ERROR: {name} not available")
            return 1
    
    # Check sample data exists
    sample_files = {
        'fir_mumbai': SAMPLE_DIR / 'sample_fir.txt',
        'fir_delhi': SAMPLE_DIR / 'sample_fir_delhi.txt',
        'cdr': SAMPLE_DIR / 'sample_call_records.csv',
        'transactions': SAMPLE_DIR / 'sample_transactions.csv',
    }
    
    for key, path in sample_files.items():
        if not path.exists():
            print(f"ERROR: Sample file not found: {path}")
            return 1
    
    try:
        # Run pipeline
        case_id = create_case()
        
        upload_fir(case_id, sample_files['fir_mumbai'], "Mumbai FIR (Andheri Robbery)")
        upload_fir(case_id, sample_files['fir_delhi'], "Delhi FIR (Karol Bagh Fraud)")
        
        upload_csv(case_id, sample_files['cdr'], 'call-records', "Call Detail Records")
        upload_csv(case_id, sample_files['transactions'], 'transactions', "Financial Transactions")
        
        # Verify graph
        verify_graph()
        
        # Run analysis
        run_analysis()
        
        # Query AI
        ask_ai()
        
        print("\n" + "=" * 60)
        print("PIPELINE COMPLETE")
        print("=" * 60)
        print("Open http://localhost:5173 to view the dashboard")
        return 0
        
    except requests.exceptions.RequestException as e:
        print(f"ERROR: {e}")
        return 1
    except Exception as e:
        print(f"UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())