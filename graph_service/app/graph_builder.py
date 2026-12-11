from neo4j import GraphDatabase
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class GraphBuilder:
    def __init__(self, uri: str, user: str, password: str):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self._ensure_constraints()
    
    def _ensure_constraints(self):
        """Create uniqueness constraints for node types."""
        constraints = [
            "CREATE CONSTRAINT person_name IF NOT EXISTS FOR (p:Person) REQUIRE p.name IS UNIQUE",
            "CREATE CONSTRAINT phone_number IF NOT EXISTS FOR (ph:Phone) REQUIRE ph.number IS UNIQUE",
            "CREATE CONSTRAINT vehicle_plate IF NOT EXISTS FOR (v:Vehicle) REQUIRE v.plate IS UNIQUE",
            "CREATE CONSTRAINT bank_account_number IF NOT EXISTS FOR (ba:BankAccount) REQUIRE ba.number IS UNIQUE",
            "CREATE CONSTRAINT location_name IF NOT EXISTS FOR (l:Location) REQUIRE l.name IS UNIQUE",
            "CREATE CONSTRAINT organization_name IF NOT EXISTS FOR (o:Organization) REQUIRE o.name IS UNIQUE",
            "CREATE CONSTRAINT fir_number IF NOT EXISTS FOR (f:FIR) REQUIRE f.number IS UNIQUE",
            "CREATE CONSTRAINT case_number IF NOT EXISTS FOR (c:Case) REQUIRE c.number IS UNIQUE",
        ]
        
        with self.driver.session() as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                except Exception as e:
                    logger.warning(f"Constraint creation failed (may already exist): {e}")
    
    def close(self):
        self.driver.close()
    
    def build_from_extraction(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Build graph from NLP extraction output."""
        fir_id = data.get("fir_id")
        case_id = data.get("case_id")
        text = data.get("text", "")
        entities = data.get("entities", [])
        
        with self.driver.session() as session:
            # Create or get Case node
            case_result = session.run(
                "MERGE (c:Case {number: $case_num}) RETURN c",
                case_num=f"CASE-{case_id:06d}"
            )
            case_node = case_result.single()["c"]
            
            # Create or get FIR node
            fir_result = session.run(
                """
                MERGE (f:FIR {number: $fir_num})
                ON CREATE SET f.case_id = $case_id, f.text = $text
                MERGE (c:Case {number: $case_num})
                MERGE (f)-[:PART_OF]->(c)
                RETURN f
                """,
                fir_num=f"FIR-{fir_id}",
                case_id=case_id,
                case_num=f"CASE-{case_id:06d}",
                text=text[:10000]  # Limit text size
            )
            fir_node = fir_result.single()["f"]
            
            # Track persons for co-accused linking
            persons = []
            phones = []
            accounts = []
            
            # Process entities
            for ent in entities:
                entity_type = ent.get("entity_type")
                value = ent.get("value")
                role = ent.get("role", "unknown")
                metadata = ent.get("metadata") or ent.get("entity_metadata") or {}
                
                if entity_type == "person":
                    person = self._create_person(session, value, role, fir_id, metadata)
                    if person:
                        persons.append(person)
                        # Link to FIR
                        self._link_person_to_fir(session, value, fir_id, role)
                
                elif entity_type == "phone":
                    phone = self._create_phone(session, value, fir_id, metadata)
                    if phone:
                        phones.append(phone)
                        self._link_entity_to_fir(session, "Phone", "number", phone, fir_id)
                        # Link to attributed person
                        attributed_to = metadata.get("attributed_to")
                        if attributed_to:
                            self._link_person_to_phone(session, attributed_to, value)
                
                elif entity_type == "vehicle":
                    self._create_vehicle(session, value, fir_id, metadata)
                    self._link_entity_to_fir(session, "Vehicle", "plate", value.strip().upper(), fir_id)
                
                elif entity_type == "bank_account":
                    account = self._create_bank_account(session, value, fir_id, metadata)
                    if account:
                        accounts.append(account)
                        self._link_entity_to_fir(session, "BankAccount", "number", account, fir_id)
                        attributed_to = metadata.get("attributed_to")
                        if attributed_to:
                            self._link_person_to_account(session, attributed_to, value)
                
                elif entity_type == "location":
                    self._create_location(session, value, fir_id)
                    self._link_entity_to_fir(session, "Location", "name", value.strip(), fir_id)
                
                elif entity_type == "organization":
                    self._create_organization(session, value, fir_id)
                    self._link_entity_to_fir(session, "Organization", "name", value.strip(), fir_id)
                
                elif entity_type == "ipc_section":
                    self._create_ipc_section(session, value, fir_id)
            
            # Create co-accused relationships
            self._create_co_accused_links(session, persons, fir_id)
            
            # Create shared phone links (person projection)
            self._create_shared_identifier_links(session, "Phone", "USES_PHONE", "SHARES_PHONE_WITH")
            self._create_shared_identifier_links(session, "BankAccount", "OWNS_ACCOUNT", "SHARES_ACCOUNT_WITH")
            
            # Get stats
            stats = self.get_stats()
            
            return {
                "success": True,
                "fir_id": fir_id,
                "case_id": case_id,
                "persons_created": len(persons),
                "phones_created": len(phones),
                "accounts_created": len(accounts),
                "stats": stats
            }
    
    def _create_person(self, session, name: str, role: str, fir_id: int, metadata: Dict) -> Optional[str]:
        """Create or update Person node."""
        # Normalize name
        name = name.strip()
        if not name or len(name) < 2:
            return None
        
        result = session.run(
            """
            MERGE (p:Person {name: $name})
            ON CREATE SET p.created_at = datetime(), p.first_seen_fir = $fir_id
            ON MATCH SET p.last_seen_fir = $fir_id, p.updated_at = datetime()
            SET p.role = $role
            RETURN p.name as name
            """,
            name=name,
            role=role,
            fir_id=fir_id
        )
        return result.single()["name"]
    
    def _create_phone(self, session, number: str, fir_id: int, metadata: Dict) -> Optional[str]:
        """Create or update Phone node."""
        number = number.strip()
        if not number or len(number) != 10:
            return None
        
        result = session.run(
            """
            MERGE (ph:Phone {number: $number})
            ON CREATE SET ph.created_at = datetime(), ph.first_seen_fir = $fir_id
            ON MATCH SET ph.last_seen_fir = $fir_id, ph.updated_at = datetime()
            RETURN ph.number as number
            """,
            number=number,
            fir_id=fir_id
        )
        return result.single()["number"]
    
    def _create_vehicle(self, session, plate: str, fir_id: int, metadata: Dict):
        """Create or update Vehicle node."""
        plate = plate.strip().upper()
        if not plate:
            return
        
        session.run(
            """
            MERGE (v:Vehicle {plate: $plate})
            ON CREATE SET v.created_at = datetime(), v.first_seen_fir = $fir_id
            ON MATCH SET v.last_seen_fir = $fir_id, v.updated_at = datetime()
            """,
            plate=plate,
            fir_id=fir_id
        )
    
    def _create_bank_account(self, session, number: str, fir_id: int, metadata: Dict) -> Optional[str]:
        """Create or update BankAccount node."""
        number = number.strip()
        if not number or len(number) < 5:
            return None
        
        result = session.run(
            """
            MERGE (ba:BankAccount {number: $number})
            ON CREATE SET ba.created_at = datetime(), ba.first_seen_fir = $fir_id
            ON MATCH SET ba.last_seen_fir = $fir_id, ba.updated_at = datetime()
            RETURN ba.number as number
            """,
            number=number,
            fir_id=fir_id
        )
        return result.single()["number"]
    
    def _create_location(self, session, name: str, fir_id: int):
        """Create or update Location node."""
        name = name.strip()
        if not name or len(name) < 2:
            return
        
        session.run(
            """
            MERGE (l:Location {name: $name})
            ON CREATE SET l.created_at = datetime(), l.first_seen_fir = $fir_id
            ON MATCH SET l.last_seen_fir = $fir_id, l.updated_at = datetime()
            """,
            name=name,
            fir_id=fir_id
        )
    
    def _create_organization(self, session, name: str, fir_id: int):
        """Create or update Organization node."""
        name = name.strip()
        if not name or len(name) < 2:
            return
        
        session.run(
            """
            MERGE (o:Organization {name: $name})
            ON CREATE SET o.created_at = datetime(), o.first_seen_fir = $fir_id
            ON MATCH SET o.last_seen_fir = $fir_id, o.updated_at = datetime()
            """,
            name=name,
            fir_id=fir_id
        )
    
    def _create_ipc_section(self, session, section: str, fir_id: int):
        """Create IPC Section node and link to FIR."""
        session.run(
            """
            MERGE (ipc:IPCSection {section: $section})
            ON CREATE SET ipc.created_at = datetime()
            WITH ipc
            MATCH (f:FIR {number: $fir_num})
            MERGE (f)-[:CHARGES_UNDER]->(ipc)
            """,
            section=section,
            fir_num=f"FIR-{fir_id}"
        )

    def _link_entity_to_fir(self, session, label: str, key: str, value: str, fir_id: int):
        """Link an extracted entity node to its FIR node."""
        if not value:
            return
        session.run(
            f"""
            MATCH (e:{label} {{{key}: $value}})
            MATCH (f:FIR {{number: $fir_num}})
            MERGE (e)-[:MENTIONED_IN]->(f)
            """,
            value=value,
            fir_num=f"FIR-{fir_id}"
        )
    
    def _link_person_to_fir(self, session, person_name: str, fir_id: int, role: str):
        """Link person to FIR with role."""
        rel_map = {
            "accused": "ACCUSED_IN",
            "victim": "VICTIM_IN",
            "complainant": "COMPLAINANT_IN",
            "witness": "WITNESS_IN",
            "investigating_officer": "INVESTIGATING_OFFICER_IN",
            "associate": "ASSOCIATE_IN",
            "unknown": "MENTIONED_IN"
        }
        rel_type = rel_map.get(role, "MENTIONED_IN")
        
        session.run(
            f"""
            MATCH (p:Person {{name: $person_name}})
            MATCH (f:FIR {{number: $fir_num}})
            MERGE (p)-[r:{rel_type}]->(f)
            SET r.created_at = datetime()
            """,
            person_name=person_name,
            fir_num=f"FIR-{fir_id}"
        )
    
    def _link_person_to_phone(self, session, person_name: str, phone_number: str):
        """Link person to phone."""
        session.run(
            """
            MATCH (p:Person {name: $person_name})
            MATCH (ph:Phone {number: $phone_number})
            MERGE (p)-[r:USES_PHONE]->(ph)
            SET r.created_at = datetime()
            """,
            person_name=person_name,
            phone_number=phone_number
        )
    
    def _link_person_to_account(self, session, person_name: str, account_number: str):
        """Link person to bank account."""
        session.run(
            """
            MATCH (p:Person {name: $person_name})
            MATCH (ba:BankAccount {number: $account_number})
            MERGE (p)-[r:OWNS_ACCOUNT]->(ba)
            SET r.created_at = datetime()
            """,
            person_name=person_name,
            account_number=account_number
        )
    
    def _create_co_accused_links(self, session, persons: List[str], fir_id: int):
        """Create CO_ACCUSED_WITH relationships between all persons in same FIR."""
        if len(persons) < 2:
            return
        
        for i, p1 in enumerate(persons):
            for p2 in persons[i+1:]:
                session.run(
                    """
                    MATCH (p1:Person {name: $p1})
                    MATCH (p2:Person {name: $p2})
                    MERGE (p1)-[r:CO_ACCUSED_WITH]->(p2)
                    SET r.fir_id = $fir_id, r.created_at = datetime()
                    """,
                    p1=p1, p2=p2, fir_id=fir_id
                )
    
    def _create_shared_identifier_links(self, session, node_label: str, rel_to_identifier: str, shared_rel: str):
        """Create shared identifier links (person projection)."""
        # Find identifiers shared by multiple people
        query = f"""
        MATCH (p1:Person)-[:{rel_to_identifier}]->(id:{node_label})<-[:{rel_to_identifier}]-(p2:Person)
        WHERE p1 <> p2
        MERGE (p1)-[r:{shared_rel}]->(p2)
        SET r.shared_{node_label.lower()} = id.number, r.created_at = datetime()
        """
        session.run(query)
    
    def add_transaction(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Add transaction to graph and link account owners if provided."""
        sender = data.get("sender_account")
        receiver = data.get("receiver_account")
        amount = data.get("amount", 0)
        timestamp = data.get("timestamp")
        case_id = data.get("case_id")
        sender_name = (data.get("sender_name") or "").strip()
        receiver_name = (data.get("receiver_name") or "").strip()
        
        if not sender or not receiver:
            return {"success": False, "error": "Missing sender or receiver account"}
        
        with self.driver.session() as session:
            session.run(
                """
                MERGE (s:BankAccount {number: $sender})
                MERGE (r:BankAccount {number: $receiver})
                MERGE (s)-[t:TRANSFERRED_TO {amount: $amount, timestamp: $timestamp, case_id: $case_id}]->(r)
                SET t.created_at = datetime()
                """,
                sender=sender,
                receiver=receiver,
                amount=amount,
                timestamp=timestamp,
                case_id=case_id
            )
            if sender_name:
                session.run(
                    """
                    MERGE (p:Person {name: $name})
                    MERGE (a:BankAccount {number: $acct})
                    MERGE (p)-[:OWNS_ACCOUNT]->(a)
                    """,
                    name=sender_name,
                    acct=sender
                )
            if receiver_name:
                session.run(
                    """
                    MERGE (p:Person {name: $name})
                    MERGE (a:BankAccount {number: $acct})
                    MERGE (p)-[:OWNS_ACCOUNT]->(a)
                    """,
                    name=receiver_name,
                    acct=receiver
                )
            if case_id is not None:
                session.run(
                    """
                    MERGE (c:Case {number: $case_num})
                    WITH c
                    MATCH (s:BankAccount {number: $sender})
                    MATCH (r:BankAccount {number: $receiver})
                    MERGE (s)-[:RELATED_TO]->(c)
                    MERGE (r)-[:RELATED_TO]->(c)
                    """,
                    case_num=f"CASE-{int(case_id):06d}",
                    sender=sender,
                    receiver=receiver
                )
        
        return {"success": True}

    def add_call(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Add call detail record edge to graph and link phone owners if provided."""
        caller = (data.get("caller") or "").strip()
        receiver = (data.get("receiver") or "").strip()
        duration = data.get("duration") or 0
        timestamp = data.get("timestamp")
        case_id = data.get("case_id")
        caller_name = (data.get("caller_name") or "").strip()
        receiver_name = (data.get("receiver_name") or "").strip()

        if not caller or not receiver:
            return {"success": False, "error": "Missing caller or receiver"}

        with self.driver.session() as session:
            session.run(
                """
                MERGE (c:Phone {number: $caller})
                MERGE (r:Phone {number: $receiver})
                MERGE (c)-[rel:CALLED {case_id: $case_id}]->(r)
                ON CREATE SET rel.count = 1, rel.total_duration = $duration, rel.last_call = $timestamp, rel.created_at = datetime()
                ON MATCH SET rel.count = coalesce(rel.count, 0) + 1, rel.total_duration = coalesce(rel.total_duration, 0) + $duration, rel.last_call = $timestamp
                """,
                caller=caller,
                receiver=receiver,
                duration=int(duration) if duration else 0,
                timestamp=timestamp,
                case_id=case_id,
            )
            if caller_name:
                session.run(
                    """
                    MERGE (p:Person {name: $name})
                    MERGE (ph:Phone {number: $phone})
                    MERGE (p)-[:USES_PHONE]->(ph)
                    """,
                    name=caller_name,
                    phone=caller,
                )
            if receiver_name:
                session.run(
                    """
                    MERGE (p:Person {name: $name})
                    MERGE (ph:Phone {number: $phone})
                    MERGE (p)-[:USES_PHONE]->(ph)
                    """,
                    name=receiver_name,
                    phone=receiver,
                )
            if case_id is not None:
                session.run(
                    """
                    MERGE (c:Case {number: $case_num})
                    WITH c
                    MATCH (p1:Phone {number: $caller})
                    MATCH (p2:Phone {number: $receiver})
                    MERGE (p1)-[:RELATED_TO]->(c)
                    MERGE (p2)-[:RELATED_TO]->(c)
                    """,
                    case_num=f"CASE-{int(case_id):06d}",
                    caller=caller,
                    receiver=receiver,
                )

        return {"success": True}
    
    def get_stats(self) -> Dict[str, Any]:
        """Get graph statistics."""
        with self.driver.session() as session:
            # Node counts
            node_counts = session.run(
                """
                MATCH (n)
                RETURN labels(n)[0] as label, count(n) as count
                ORDER BY count DESC
                """
            ).data()
            
            # Relationship counts
            rel_counts = session.run(
                """
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
                ORDER BY count DESC
                """
            ).data()
            
            return {
                "nodes": {row["label"]: row["count"] for row in node_counts},
                "relationships": {row["type"]: row["count"] for row in rel_counts},
                "total_nodes": sum(row["count"] for row in node_counts),
                "total_relationships": sum(row["count"] for row in rel_counts)
            }
    
    def search(self, query: str) -> List[Dict[str, Any]]:
        """Fuzzy search entities."""
        with self.driver.session() as session:
            # Search across all named nodes
            results = session.run(
                """
                MATCH (n)
                WHERE ANY(label IN labels(n) WHERE label IN ['Person', 'Phone', 'Vehicle', 'BankAccount', 'Location', 'Organization', 'FIR', 'Case'])
                AND (n.name CONTAINS $query OR n.number CONTAINS $query OR n.plate CONTAINS $query)
                RETURN n, labels(n)[0] as type
                LIMIT 50
                """,
                query=query
            ).data()
            
            formatted = []
            for row in results:
                node = row["n"]
                node_type = row["type"]
                props = dict(node)
                
                # Get primary identifier
                if node_type == "Person":
                    identifier = props.get("name")
                elif node_type == "Phone":
                    identifier = props.get("number")
                elif node_type == "Vehicle":
                    identifier = props.get("plate")
                elif node_type == "BankAccount":
                    identifier = props.get("number")
                else:
                    identifier = props.get("name") or props.get("number") or props.get("plate")
                
                formatted.append({
                    "type": node_type,
                    "identifier": identifier,
                    "properties": props
                })
            
            return formatted
    
    @staticmethod
    def _serialize_props(props: Dict[str, Any]) -> Dict[str, Any]:
        """Convert Neo4j temporal/non-primitive property values to JSON-safe types."""
        out: Dict[str, Any] = {}
        for k, v in props.items():
            if isinstance(v, (str, int, float, bool)) or v is None:
                out[k] = v
            elif isinstance(v, list):
                out[k] = [x if isinstance(x, (str, int, float, bool)) or x is None else str(x) for x in v]
            else:
                out[k] = str(v)
        return out

    @staticmethod
    def _node_identifier(props: Dict[str, Any], node_type: str) -> Optional[str]:
        if node_type == "Person":
            return props.get("name")
        if node_type == "Phone":
            return props.get("number")
        if node_type == "Vehicle":
            return props.get("plate")
        if node_type == "BankAccount":
            return props.get("number")
        return props.get("name") or props.get("number") or props.get("plate")

    def get_person_network(self, name: str, depth: int = 2) -> Dict[str, Any]:
        """Get ego network for a person."""
        with self.driver.session() as session:
            nodes_result = session.run(
                """
                MATCH (p:Person {name: $name})
                CALL apoc.path.subgraphAll(p, {maxLevel: $depth})
                YIELD nodes, relationships
                RETURN nodes, relationships
                """,
                name=name,
                depth=depth
            ).single()
            
            if not nodes_result:
                return {"nodes": [], "edges": []}
            
            nodes = []
            seen_nodes = set()
            for node in nodes_result["nodes"]:
                props = self._serialize_props(dict(node))
                labels = list(node.labels)
                node_type = labels[0] if labels else "Unknown"
                identifier = self._node_identifier(props, node_type)
                if not identifier or identifier in seen_nodes:
                    continue
                seen_nodes.add(identifier)
                nodes.append({
                    "id": identifier,
                    "label": identifier,
                    "type": node_type,
                    "properties": props
                })
            
            edges = []
            seen_edges = set()
            for rel in nodes_result["relationships"]:
                s_props = dict(rel.start_node)
                t_props = dict(rel.end_node)
                source = s_props.get("name") or s_props.get("number") or s_props.get("plate")
                target = t_props.get("name") or t_props.get("number") or t_props.get("plate")
                if not source or not target:
                    continue
                ekey = (source, target, rel.type)
                if ekey in seen_edges:
                    continue
                seen_edges.add(ekey)
                edges.append({
                    "source": source,
                    "target": target,
                    "type": rel.type,
                    "properties": self._serialize_props(dict(rel))
                })
            
            return {"nodes": nodes, "edges": edges}
    
    def get_shortest_path(self, person1: str, person2: str) -> Dict[str, Any]:
        """Find shortest path between two people."""
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (p1:Person {name: $p1}), (p2:Person {name: $p2})
                MATCH path = shortestPath((p1)-[*]-(p2))
                RETURN path
                LIMIT 1
                """,
                p1=person1,
                p2=person2
            ).single()
            
            if not result:
                return {"path": [], "found": False}
            
            path = result["path"]
            nodes = []
            edges = []
            
            for node in path.nodes:
                props = dict(node)
                labels = list(node.labels)
                node_type = labels[0] if labels else "Unknown"
                
                if node_type == "Person":
                    identifier = props.get("name")
                elif node_type == "Phone":
                    identifier = props.get("number")
                elif node_type == "Vehicle":
                    identifier = props.get("plate")
                elif node_type == "BankAccount":
                    identifier = props.get("number")
                else:
                    identifier = props.get("name") or props.get("number") or props.get("plate")
                
                nodes.append({
                    "id": identifier,
                    "label": identifier,
                    "type": node_type
                })
            
            for rel in path.relationships:
                edges.append({
                    "source": dict(rel.start_node).get("name") or dict(rel.start_node).get("number") or dict(rel.start_node).get("plate"),
                    "target": dict(rel.end_node).get("name") or dict(rel.end_node).get("number") or dict(rel.end_node).get("plate"),
                    "type": rel.type
                })
            
            return {
                "path": {"nodes": nodes, "edges": edges},
                "found": True,
                "length": len(path.relationships)
            }
    
    def get_full_graph(self, limit: int = 500) -> Dict[str, Any]:
        """Get full graph for visualization (limited)."""
        with self.driver.session() as session:
            records = session.run(
                """
                MATCH (n)
                WHERE ANY(label IN labels(n) WHERE label IN ['Person', 'Phone', 'Vehicle', 'BankAccount', 'Location', 'Organization', 'FIR', 'Case'])
                WITH n LIMIT $limit
                OPTIONAL MATCH (n)-[r]-(m)
                WHERE m IS NULL OR ANY(label IN labels(m) WHERE label IN ['Person', 'Phone', 'Vehicle', 'BankAccount', 'Location', 'Organization', 'FIR', 'Case'])
                RETURN n, r, m
                LIMIT $limit
                """,
                limit=limit
            )
            
            nodes_by_element_id = {}
            nodes_by_id = {}
            edges = []
            seen_edges = set()
            
            for row in records:
                for node in (row["n"], row["m"]):
                    if node is None:
                        continue
                    eid = node.element_id
                    if eid not in nodes_by_element_id:
                        props = self._serialize_props(dict(node))
                        labels = list(node.labels)
                        node_type = labels[0] if labels else "Unknown"
                        identifier = self._node_identifier(props, node_type)
                        if not identifier:
                            continue
                        node_obj = {
                            "id": identifier,
                            "label": identifier,
                            "type": node_type,
                            "properties": props
                        }
                        nodes_by_element_id[eid] = node_obj
                        nodes_by_id.setdefault(identifier, node_obj)
                
                rel = row["r"]
                if rel is not None:
                    src = nodes_by_element_id.get(rel.start_node.element_id, {}).get("id")
                    tgt = nodes_by_element_id.get(rel.end_node.element_id, {}).get("id")
                    if src and tgt:
                        ekey = (src, tgt, rel.type)
                        if ekey not in seen_edges:
                            seen_edges.add(ekey)
                            edges.append({
                                "source": src,
                                "target": tgt,
                                "type": rel.type,
                                "properties": self._serialize_props(dict(rel))
                            })
            
            return {
                "nodes": list(nodes_by_id.values()),
                "edges": edges
            }