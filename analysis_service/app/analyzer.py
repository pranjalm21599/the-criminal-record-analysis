import networkx as nx
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from neo4j import GraphDatabase
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
import logging
import community as community_louvain

logger = logging.getLogger(__name__)


class NetworkAnalyzer:
    def __init__(self, neo4j_uri: str, neo4j_user: str, neo4j_password: str):
        self.driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))
        self.graph: nx.Graph = None
        self.person_graph: nx.Graph = None  # Person projection
        self._graph_cache = None
        self._cache_timestamp = 0
    
    def close(self):
        self.driver.close()
    
    def load_graph(self, force_reload: bool = False) -> nx.Graph:
        """Load full graph from Neo4j into NetworkX."""
        import time
        current_time = time.time()
        
        if self._graph_cache is not None and not force_reload and (current_time - self._cache_timestamp) < 300:
            return self._graph_cache
        
        G = nx.Graph()
        
        with self.driver.session() as session:
            # Load all nodes
            nodes_result = session.run(
                """
                MATCH (n)
                WHERE ANY(label IN labels(n) WHERE label IN ['Person', 'Phone', 'Vehicle', 'BankAccount', 'Location', 'Organization', 'FIR', 'Case'])
                RETURN id(n) as neo4j_id, labels(n)[0] as type, properties(n) as props
                """
            )
            
            for record in nodes_result:
                node_id = f"{record['type']}:{record['neo4j_id']}"
                props = record['props']
                props['neo4j_type'] = record['type']
                props['neo4j_id'] = record['neo4j_id']
                G.add_node(node_id, **props)
            
            # Load all relationships
            rels_result = session.run(
                """
                MATCH (a)-[r]->(b)
                WHERE ANY(label IN labels(a) WHERE label IN ['Person', 'Phone', 'Vehicle', 'BankAccount', 'Location', 'Organization', 'FIR', 'Case'])
                AND ANY(label IN labels(b) WHERE label IN ['Person', 'Phone', 'Vehicle', 'BankAccount', 'Location', 'Organization', 'FIR', 'Case'])
                RETURN id(a) as src_id, labels(a)[0] as src_type, type(r) as rel_type, 
                       id(b) as tgt_id, labels(b)[0] as tgt_type, properties(r) as props
                """
            )
            
            for record in rels_result:
                src = f"{record['src_type']}:{record['src_id']}"
                tgt = f"{record['tgt_type']}:{record['tgt_id']}"
                if G.has_node(src) and G.has_node(tgt):
                    G.add_edge(src, tgt, type=record['rel_type'], **record['props'])
        
        self._graph_cache = G
        self._cache_timestamp = current_time
        
        # Build person projection
        self._build_person_projection()
        
        return G
    
    def _build_person_projection(self):
        """Build person-to-person projection graph."""
        if self._graph_cache is None:
            self.load_graph()
        
        P = nx.Graph()
        
        # Add all persons as nodes
        for node_id, data in self._graph_cache.nodes(data=True):
            if data.get('neo4j_type') == 'Person':
                name = data.get('name', node_id)
                P.add_node(name, **data)
        
        # Connect persons who share identifiers
        # Shared phones
        for node_id, data in self._graph_cache.nodes(data=True):
            if data.get('neo4j_type') == 'Phone':
                phone = data.get('number', node_id)
                # Find connected persons
                persons = []
                for neighbor in self._graph_cache.neighbors(node_id):
                    n_data = self._graph_cache.nodes[neighbor]
                    if n_data.get('neo4j_type') == 'Person':
                        persons.append(n_data.get('name', neighbor))
                
                # Connect all pairs
                for i, p1 in enumerate(persons):
                    for p2 in persons[i+1:]:
                        if P.has_edge(p1, p2):
                            P[p1][p2]['shared_phones'] = P[p1][p2].get('shared_phones', 0) + 1
                            P[p1][p2]['weight'] = P[p1][p2].get('weight', 1) + 0.5
                        else:
                            P.add_edge(p1, p2, shared_phones=1, weight=0.5)
        
        # Shared bank accounts
        for node_id, data in self._graph_cache.nodes(data=True):
            if data.get('neo4j_type') == 'BankAccount':
                account = data.get('number', node_id)
                persons = []
                for neighbor in self._graph_cache.neighbors(node_id):
                    n_data = self._graph_cache.nodes[neighbor]
                    if n_data.get('neo4j_type') == 'Person':
                        persons.append(n_data.get('name', neighbor))
                
                for i, p1 in enumerate(persons):
                    for p2 in persons[i+1:]:
                        if P.has_edge(p1, p2):
                            P[p1][p2]['shared_accounts'] = P[p1][p2].get('shared_accounts', 0) + 1
                            P[p1][p2]['weight'] = P[p1][p2].get('weight', 1) + 0.5
                        else:
                            P.add_edge(p1, p2, shared_accounts=1, weight=0.5)
        
        # Co-accused relationships
        for node_id, data in self._graph_cache.nodes(data=True):
            if data.get('neo4j_type') == 'Person':
                name = data.get('name', node_id)
                for neighbor in self._graph_cache.neighbors(node_id):
                    n_data = self._graph_cache.nodes[neighbor]
                    edge_data = self._graph_cache.get_edge_data(node_id, neighbor)
                    if edge_data and edge_data.get('type') == 'CO_ACCUSED_WITH':
                        if n_data.get('neo4j_type') == 'Person':
                            other_name = n_data.get('name', neighbor)
                            if P.has_edge(name, other_name):
                                P[name][other_name]['co_accused'] = P[name][other_name].get('co_accused', 0) + 1
                                P[name][other_name]['weight'] = P[name][other_name].get('weight', 1) + 2.0
                            else:
                                P.add_edge(name, other_name, co_accused=1, weight=2.0)
        
        # Shared FIRs
        for node_id, data in self._graph_cache.nodes(data=True):
            if data.get('neo4j_type') == 'FIR':
                persons = []
                for neighbor in self._graph_cache.neighbors(node_id):
                    n_data = self._graph_cache.nodes[neighbor]
                    if n_data.get('neo4j_type') == 'Person':
                        persons.append(n_data.get('name', neighbor))
                
                for i, p1 in enumerate(persons):
                    for p2 in persons[i+1:]:
                        if P.has_edge(p1, p2):
                            P[p1][p2]['shared_firs'] = P[p1][p2].get('shared_firs', 0) + 1
                            P[p1][p2]['weight'] = P[p1][p2].get('weight', 1) + 1.0
                        else:
                            P.add_edge(p1, p2, shared_firs=1, weight=1.0)
        
        self.person_graph = P
    
    def get_centrality(self) -> Dict[str, Any]:
        """Calculate centrality measures."""
        self.load_graph()
        
        if self.person_graph is None or self.person_graph.number_of_nodes() == 0:
            return {
                "degree": {},
                "betweenness": {},
                "closeness": {},
                "eigenvector": {},
                "pagerank": {}
            }
        
        # Degree centrality
        degree = nx.degree_centrality(self.person_graph)
        
        # Betweenness centrality
        try:
            betweenness = nx.betweenness_centrality(self.person_graph, weight='weight')
        except Exception:
            betweenness = {}
        
        # Closeness centrality
        try:
            closeness = nx.closeness_centrality(self.person_graph, distance='weight')
        except Exception:
            closeness = {}
        
        # Eigenvector centrality (with fallback to PageRank)
        try:
            eigenvector = nx.eigenvector_centrality(self.person_graph, weight='weight', max_iter=1000)
        except Exception:
            try:
                eigenvector = nx.pagerank(self.person_graph, weight='weight')
            except Exception:
                eigenvector = {}
        
        # PageRank
        try:
            pagerank = nx.pagerank(self.person_graph, weight='weight')
        except Exception:
            pagerank = {}
        
        # Convert to sorted lists
        def sort_centrality(c):
            return sorted([{"name": k, "score": round(v, 4)} for k, v in c.items()], 
                         key=lambda x: x["score"], reverse=True)
        
        return {
            "degree": sort_centrality(degree),
            "betweenness": sort_centrality(betweenness),
            "closeness": sort_centrality(closeness),
            "eigenvector": sort_centrality(eigenvector),
            "pagerank": sort_centrality(pagerank)
        }
    
    def get_communities(self) -> Dict[str, Any]:
        """Detect communities using Louvain method."""
        self.load_graph()
        
        if self.person_graph is None or self.person_graph.number_of_nodes() == 0:
            return {"communities": []}
        
        try:
            # Use Louvain community detection
            partition = community_louvain.best_partition(self.person_graph, weight='weight')
            
            # Group by community
            communities = defaultdict(list)
            for node, comm_id in partition.items():
                communities[comm_id].append(node)
            
            # Format output
            result = []
            for comm_id, members in communities.items():
                if len(members) < 2:
                    continue
                
                # Calculate subgraph metrics
                subgraph = self.person_graph.subgraph(members)
                density = nx.density(subgraph) if len(members) > 1 else 0
                
                # Find likely ringleader (highest degree in community)
                ringleader = max(members, key=lambda n: self.person_graph.degree(n, weight='weight'))
                
                result.append({
                    "community_id": comm_id,
                    "size": len(members),
                    "members": members,
                    "density": round(density, 4),
                    "ringleader": ringleader,
                    "ringleader_degree": self.person_graph.degree(ringleader, weight='weight')
                })
            
            # Sort by size
            result.sort(key=lambda x: x["size"], reverse=True)
            
            return {"communities": result}
        
        except Exception as e:
            logger.error(f"Community detection failed: {e}")
            return {"communities": [], "error": str(e)}
    
    def detect_transaction_anomalies(self) -> Dict[str, Any]:
        """Detect anomalous transaction patterns."""
        self.load_graph()
        
        anomalies = []
        
        with self.driver.session() as session:
            # Get all transactions
            txns = session.run(
                """
                MATCH (s:BankAccount)-[t:TRANSFERRED_TO]->(r:BankAccount)
                RETURN s.number as sender, r.number as receiver, t.amount as amount, 
                       t.timestamp as timestamp, t.case_id as case_id
                """
            ).data()
        
        if not txns:
            return {"anomalies": [], "flagged_count": 0}
        
        df = pd.DataFrame(txns)
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.dropna(subset=['amount'])
        
        if len(df) == 0:
            return {"anomalies": [], "flagged_count": 0}
        
        # Rule-based flags
        # 1. Structuring (just below 10 lakh)
        structuring = df[(df['amount'] >= 900000) & (df['amount'] < 1000000)]
        for _, row in structuring.iterrows():
            anomalies.append({
                "type": "STRUCTURING_BELOW_THRESHOLD",
                "sender": row['sender'],
                "receiver": row['receiver'],
                "amount": float(row['amount']),
                "description": f"Transaction of ₹{row['amount']:,.0f} - just below ₹10 lakh reporting threshold"
            })
        
        # 2. Large value (>= 10 lakh)
        large = df[df['amount'] >= 1000000]
        for _, row in large.iterrows():
            anomalies.append({
                "type": "LARGE_VALUE",
                "sender": row['sender'],
                "receiver": row['receiver'],
                "amount": float(row['amount']),
                "description": f"Large transaction of ₹{row['amount']:,.0f}"
            })
        
        # 3. Pass-through accounts (money in ≈ money out)
        account_flow = df.groupby('receiver')['amount'].sum().reset_index()
        account_flow.columns = ['account', 'total_in']
        account_flow_out = df.groupby('sender')['amount'].sum().reset_index()
        account_flow_out.columns = ['account', 'total_out']
        
        flow = pd.merge(account_flow, account_flow_out, on='account', how='outer').fillna(0)
        flow['ratio'] = flow['total_out'] / flow['total_in'].replace(0, 1)
        
        # Accounts with ratio close to 1 (pass-through)
        passthrough = flow[(flow['ratio'] >= 0.8) & (flow['ratio'] <= 1.2) & (flow['total_in'] > 100000)]
        for _, row in passthrough.iterrows():
            anomalies.append({
                "type": "PASS_THROUGH_ACCOUNT",
                "account": row['account'],
                "total_in": float(row['total_in']),
                "total_out": float(row['total_out']),
                "ratio": round(float(row['ratio']), 2),
                "description": f"Account {row['account']} shows pass-through pattern (in: ₹{row['total_in']:,.0f}, out: ₹{row['total_out']:,.0f})"
            })
        
        # 4. Statistical outliers (amount > mean + 2*std)
        mean_amt = df['amount'].mean()
        std_amt = df['amount'].std()
        threshold = mean_amt + 2 * std_amt
        
        outliers = df[df['amount'] > threshold]
        for _, row in outliers.iterrows():
            anomalies.append({
                "type": "STATISTICAL_OUTLIER",
                "sender": row['sender'],
                "receiver": row['receiver'],
                "amount": float(row['amount']),
                "description": f"Statistical outlier: ₹{row['amount']:,.0f} (threshold: ₹{threshold:,.0f})"
            })
        
        # 5. Odd hour transfers (00:00 - 05:59)
        if 'timestamp' in df.columns and df['timestamp'].notna().any():
            df['hour'] = df['timestamp'].dt.hour
            odd_hour = df[(df['hour'] >= 0) & (df['hour'] <= 5)]
            for _, row in odd_hour.iterrows():
                anomalies.append({
                    "type": "ODD_HOUR_TRANSFER",
                    "sender": row['sender'],
                    "receiver": row['receiver'],
                    "amount": float(row['amount']),
                    "hour": int(row['hour']),
                    "description": f"Transfer at {int(row['hour']):02d}:00 hours"
                })
        
        # 6. ML-based anomaly detection (Isolation Forest)
        try:
            # Prepare features
            features = df[['amount']].copy()
            if 'hour' in df.columns:
                features['hour'] = df['hour'].fillna(12)
            else:
                features['hour'] = 12
            
            # Add account flow volumes
            sender_vol = df.groupby('sender')['amount'].sum().reset_index()
            sender_vol.columns = ['account', 'sender_volume']
            receiver_vol = df.groupby('receiver')['amount'].sum().reset_index()
            receiver_vol.columns = ['account', 'receiver_volume']
            
            df_feat = df.merge(sender_vol, left_on='sender', right_on='account', how='left')
            df_feat = df_feat.merge(receiver_vol, left_on='receiver', right_on='account', how='left')
            df_feat = df_feat.fillna(0)
            
            features['sender_volume'] = df_feat['sender_volume']
            features['receiver_volume'] = df_feat['receiver_volume']
            
            # Scale and run Isolation Forest
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(features)
            
            iso_forest = IsolationForest(contamination=0.1, random_state=42)
            preds = iso_forest.fit_predict(X_scaled)
            
            ml_anomalies = df_feat[preds == -1]
            for _, row in ml_anomalies.iterrows():
                anomalies.append({
                    "type": "ML_ANOMALY",
                    "sender": row['sender'],
                    "receiver": row['receiver'],
                    "amount": float(row['amount']),
                    "description": "ML-detected anomaly (Isolation Forest)"
                })
        except Exception as e:
            logger.warning(f"ML anomaly detection failed: {e}")
        
        return {
            "anomalies": anomalies,
            "flagged_count": len(anomalies),
            "by_type": pd.Series([a['type'] for a in anomalies]).value_counts().to_dict() if anomalies else {}
        }
    
    def detect_call_anomalies(self) -> Dict[str, Any]:
        """Detect anomalous call patterns."""
        self.load_graph()
        
        anomalies = []
        
        with self.driver.session() as session:
            calls = session.run(
                """
                MATCH (a:Phone)-[c:CALLED]->(b:Phone)
                RETURN a.number as caller, b.number as receiver, c.count as count,
                       c.duration as duration, c.timestamp as timestamp
                """
            ).data()
        
        if not calls:
            return {"anomalies": [], "flagged_count": 0}
        
        df = pd.DataFrame(calls)
        df['count'] = pd.to_numeric(df['count'], errors='coerce').fillna(1)
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        
        # 1. Hub numbers (high out-degree)
        caller_counts = df.groupby('caller')['count'].sum().sort_values(ascending=False)
        if len(caller_counts) > 0:
            threshold = caller_counts.quantile(0.9)
            hubs = caller_counts[caller_counts >= threshold]
            for caller, total_calls in hubs.items():
                anomalies.append({
                    "type": "HUB_NUMBER",
                    "phone": caller,
                    "total_calls": int(total_calls),
                    "description": f"Hub number with {total_calls} total calls (top 10%)"
                })
        
        # 2. High frequency pairs
        pair_counts = df.groupby(['caller', 'receiver'])['count'].sum().sort_values(ascending=False)
        if len(pair_counts) > 0:
            threshold = pair_counts.quantile(0.95)
            high_freq = pair_counts[pair_counts >= threshold]
            for (caller, receiver), count in high_freq.items():
                anomalies.append({
                    "type": "HIGH_FREQUENCY",
                    "caller": caller,
                    "receiver": receiver,
                    "call_count": int(count),
                    "description": f"High frequency pair: {count} calls"
                })
        
        # 3. Odd hour patterns
        if df['timestamp'].notna().any():
            df['hour'] = df['timestamp'].dt.hour
            odd_hour = df[(df['hour'] >= 0) & (df['hour'] <= 5)]
            odd_pairs = odd_hour.groupby(['caller', 'receiver']).size().reset_index(name='odd_calls')
            for _, row in odd_pairs.iterrows():
                anomalies.append({
                    "type": "ODD_HOUR_PATTERN",
                    "caller": row['caller'],
                    "receiver": row['receiver'],
                    "odd_hour_calls": int(row['odd_calls']),
                    "description": f"{row['odd_calls']} calls between 00:00-05:59"
                })
        
        # 4. Burst short calls (many short calls in short time)
        # This would need more detailed CDR data
        
        return {
            "anomalies": anomalies,
            "flagged_count": len(anomalies),
            "by_type": pd.Series([a['type'] for a in anomalies]).value_counts().to_dict() if anomalies else {}
        }
    
    def calculate_risk_scores(self) -> List[Dict[str, Any]]:
        """Calculate explainable risk scores for all persons."""
        self.load_graph()
        
        if self.person_graph is None or self.person_graph.number_of_nodes() == 0:
            return []
        
        # Get centrality
        centrality = self.get_centrality()
        
        # Create lookup dicts
        degree_dict = {item['name']: item['score'] for item in centrality['degree']}
        betweenness_dict = {item['name']: item['score'] for item in centrality['betweenness']}
        eigenvector_dict = {item['name']: item['score'] for item in centrality['eigenvector']}
        pagerank_dict = {item['name']: item['score'] for item in centrality['pagerank']}
        
        # Get transaction anomalies
        txn_anomalies = self.detect_transaction_anomalies()
        
        # Get call anomalies
        call_anomalies = self.detect_call_anomalies()
        
        # Build account -> person mapping
        account_to_person = {}
        with self.driver.session() as session:
            results = session.run(
                """
                MATCH (p:Person)-[:OWNS_ACCOUNT]->(ba:BankAccount)
                RETURN p.name as person, ba.number as account
                """
            )
            for record in results:
                account_to_person[record['account']] = record['person']
        
        # Build phone -> person mapping
        phone_to_person = {}
        with self.driver.session() as session:
            results = session.run(
                """
                MATCH (p:Person)-[:USES_PHONE]->(ph:Phone)
                RETURN p.name as person, ph.number as phone
                """
            )
            for record in results:
                phone_to_person[record['phone']] = record['person']
        
        # Get criminal records (FIRs per person)
        fir_counts = {}
        with self.driver.session() as session:
            results = session.run(
                """
                MATCH (p:Person)-[:ACCUSED_IN]->(f:FIR)
                RETURN p.name as person, count(f) as fir_count
                """
            )
            for record in results:
                fir_counts[record['person']] = record['fir_count']
        
        # Calculate risk for each person
        risk_scores = []
        
        for person in self.person_graph.nodes():
            # Network position (35%)
            degree_score = degree_dict.get(person, 0)
            betweenness_score = betweenness_dict.get(person, 0)
            eigenvector_score = eigenvector_dict.get(person, 0)
            pagerank_score = pagerank_dict.get(person, 0)
            
            # Normalize centrality scores (0-1)
            max_degree = max(degree_dict.values()) if degree_dict else 1
            max_betweenness = max(betweenness_dict.values()) if betweenness_dict else 1
            max_eigenvector = max(eigenvector_dict.values()) if eigenvector_dict else 1
            max_pagerank = max(pagerank_dict.values()) if pagerank_dict else 1
            
            network_score = (
                0.4 * (degree_score / max_degree if max_degree > 0 else 0) +
                0.3 * (betweenness_score / max_betweenness if max_betweenness > 0 else 0) +
                0.3 * (max(eigenvector_score / max_eigenvector if max_eigenvector > 0 else 0,
                         pagerank_score / max_pagerank if max_pagerank > 0 else 0))
            ) * 35
            
            # Criminal record (25%)
            fir_count = fir_counts.get(person, 0)
            criminal_score = min(fir_count * 8, 25)  # Cap at 25
            
            # Financial activity (20%)
            financial_score = 0
            financial_factors = []
            for anomaly in txn_anomalies.get('anomalies', []):
                sender = anomaly.get('sender')
                if sender is not None and account_to_person.get(sender) == person:
                    financial_score += 5
                    financial_factors.append(f"Flagged as sender in {anomaly['type']}")
                receiver = anomaly.get('receiver')
                if receiver is not None and account_to_person.get(receiver) == person:
                    financial_score += 5
                    financial_factors.append(f"Flagged as receiver in {anomaly['type']}")
                account = anomaly.get('account')
                if account is not None and account_to_person.get(account) == person:
                    financial_score += 5
                    financial_factors.append(f"Flagged account in {anomaly['type']}")
            financial_score = min(financial_score, 20)
            
            # Communication (20%)
            comm_score = 0
            comm_factors = []
            for anomaly in call_anomalies.get('anomalies', []):
                caller = anomaly.get('caller')
                if caller is not None and phone_to_person.get(caller) == person:
                    comm_score += 5
                    comm_factors.append(f"Flagged caller in {anomaly['type']}")
                receiver = anomaly.get('receiver')
                if receiver is not None and phone_to_person.get(receiver) == person:
                    comm_score += 3
                    comm_factors.append(f"Flagged receiver in {anomaly['type']}")
                phone = anomaly.get('phone')
                if phone is not None and phone_to_person.get(phone) == person:
                    comm_score += 5
                    comm_factors.append(f"Flagged phone in {anomaly['type']}")
            comm_score = min(comm_score, 20)
            
            # Shared handset bonus (+8)
            shared_phone_bonus = 0
            if self.person_graph.has_node(person):
                for neighbor in self.person_graph.neighbors(person):
                    edge_data = self.person_graph.get_edge_data(person, neighbor)
                    if edge_data and edge_data.get('shared_phones', 0) > 0:
                        shared_phone_bonus = 8
                        break
            
            # Role multiplier
            role_multiplier = 1.0
            # Check if person is victim/complainant/witness
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (p:Person {name: $name})
                    OPTIONAL MATCH (p)-[r:VICTIM_IN|COMPLAINANT_IN|WITNESS_IN]->()
                    RETURN count(r) as victim_witness_count
                    """,
                    name=person
                ).single()
                if result and result['victim_witness_count'] > 0:
                    role_multiplier = 0.15
                
                result = session.run(
                    """
                    MATCH (p:Person {name: $name})
                    OPTIONAL MATCH (p)-[r:WITNESS_IN]->()
                    RETURN count(r) as witness_count
                    """,
                    name=person
                ).single()
                if result and result['witness_count'] > 0 and role_multiplier == 1.0:
                    role_multiplier = 0.2
            
            # Total score
            total_score = (network_score + criminal_score + financial_score + comm_score + shared_phone_bonus) * role_multiplier
            total_score = min(max(total_score, 0), 100)
            
            # Determine level
            if total_score >= 75:
                level = "CRITICAL"
            elif total_score >= 50:
                level = "HIGH"
            elif total_score >= 25:
                level = "MEDIUM"
            else:
                level = "LOW"
            
            # Build factors list
            factors = []
            if network_score > 10:
                factors.append(f"Network centrality: {network_score:.1f}/35")
            if criminal_score > 0:
                factors.append(f"Criminal record: {criminal_score}/25 ({fir_count} FIRs)")
            if financial_score > 0:
                factors.append(f"Financial anomalies: {financial_score}/20")
                factors.extend(financial_factors[:3])
            if comm_score > 0:
                factors.append(f"Communication anomalies: {comm_score}/20")
                factors.extend(comm_factors[:3])
            if shared_phone_bonus > 0:
                factors.append(f"Shared handset: +8")
            if role_multiplier < 1.0:
                factors.append(f"Role adjustment (victim/witness): ×{role_multiplier}")
            
            risk_scores.append({
                "person": person,
                "score": round(total_score, 1),
                "level": level,
                "factors": factors,
                "breakdown": {
                    "network": round(network_score, 1),
                    "criminal": round(criminal_score, 1),
                    "financial": round(financial_score, 1),
                    "communication": round(comm_score, 1),
                    "shared_phone_bonus": shared_phone_bonus,
                    "role_multiplier": role_multiplier
                }
            })
        
        # Sort by score descending
        risk_scores.sort(key=lambda x: x['score'], reverse=True)
        
        return risk_scores
    
    def run_full_analysis(self) -> Dict[str, Any]:
        """Run complete analysis pipeline."""
        self.load_graph(force_reload=True)
        
        centrality = self.get_centrality()
        communities = self.get_communities()
        txn_anomalies = self.detect_transaction_anomalies()
        call_anomalies = self.detect_call_anomalies()
        risk_scores = self.calculate_risk_scores()
        
        return {
            "success": True,
            "centrality": centrality,
            "communities": communities,
            "transaction_anomalies": txn_anomalies,
            "call_anomalies": call_anomalies,
            "risk_scores": risk_scores,
            "summary": {
                "total_persons": len(risk_scores),
                "critical_count": len([r for r in risk_scores if r['level'] == 'CRITICAL']),
                "high_count": len([r for r in risk_scores if r['level'] == 'HIGH']),
                "medium_count": len([r for r in risk_scores if r['level'] == 'MEDIUM']),
                "low_count": len([r for r in risk_scores if r['level'] == 'LOW']),
                "communities_detected": len(communities.get('communities', [])),
                "transaction_anomalies": txn_anomalies['flagged_count'],
                "call_anomalies": call_anomalies['flagged_count']
            }
        }