import re
from typing import List, Dict, Any, Optional, Tuple
from app.models.entity import EntityType, EntityRole


# Patterns for filtering
VEHICLE_PATTERN = re.compile(r'^[A-Z]{2}[0-9]{1,2}[A-Z]{1,2}[0-9]{4}$')  # Indian vehicle plates
DIGIT_HEAVY_PATTERN = re.compile(r'.*\d.*\d.*\d.*')  # Names with 3+ digits
LOCATIVE_CUES = [
    'resident of', 'residing at', 'address', 'police station', 'ps ', 'p.s.',
    'district', 'state', 'village', 'town', 'city', 'near', 'opposite',
    'behind', 'front of', 'house no', 'flat no', 'door no', 'plot no'
]
OFFICER_RANKS = [
    'inspector', 'sub-inspector', 'si ', 'asi', 'hc ', 'constable',
    'head constable', 'sh', 'sho', 'io ', 'investigating officer',
    'dsp', 'acp', 'dc', 'sp', 'addl', 'dy.', 'deputy'
]
COMPLAINANT_PATTERNS = [
    r'complainant[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
    r'complainant\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
]


def clean_person_name(name: str) -> Optional[str]:
    """Clean and validate a person name."""
    if not name or len(name.strip()) < 2:
        return None
    
    name = name.strip()
    
    # Drop if contains digits (likely not a person name)
    if DIGIT_HEAVY_PATTERN.match(name):
        return None
    
    # Drop vehicle plate lookalikes
    if VEHICLE_PATTERN.match(name.upper().replace(' ', '')):
        return None
    
    # Drop single words that are likely places/ranks
    words = name.split()
    if len(words) == 1:
        lower = name.lower()
        if lower in ['mumbai', 'delhi', 'bangalore', 'chennai', 'kolkata', 'hyderabad', 'pune', 'ahmedabad']:
            return None
        if any(rank in lower for rank in OFFICER_RANKS):
            return None
    
    # Title case normalization
    name = ' '.join(w.capitalize() for w in words)
    
    return name


def is_locative_context(text: str, name: str, window: int = 50) -> bool:
    """Check if name appears in a locative context (e.g., 'resident of X')."""
    name_lower = name.lower()
    text_lower = text.lower()
    
    idx = text_lower.find(name_lower)
    if idx == -1:
        return False
    
    start = max(0, idx - window)
    end = min(len(text), idx + len(name) + window)
    context = text_lower[start:end]
    
    return any(cue in context for cue in LOCATIVE_CUES)


def is_officer_context(text: str, name: str, window: int = 50) -> bool:
    """Check if name appears in an officer context."""
    name_lower = name.lower()
    text_lower = text.lower()
    
    idx = text_lower.find(name_lower)
    if idx == -1:
        return False
    
    start = max(0, idx - window)
    end = min(len(text), idx + len(name) + window)
    context = text_lower[start:end]
    
    return any(rank in context for rank in OFFICER_RANKS)


def extract_complainant(text: str) -> Optional[str]:
    """Extract complainant name from FIR text."""
    for pattern in COMPLAINANT_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return clean_person_name(match.group(1))
    return None


def infer_role(text: str, name: str, entity_type: EntityType) -> EntityRole:
    """Infer the role of a person from surrounding context."""
    if entity_type != EntityType.PERSON:
        return EntityRole.UNKNOWN
    
    name_lower = name.lower()
    text_lower = text.lower()
    
    idx = text_lower.find(name_lower)
    if idx == -1:
        return EntityRole.UNKNOWN
    
    # Check surrounding context
    start = max(0, idx - 100)
    end = min(len(text), idx + len(name) + 100)
    context = text_lower[start:end]
    
    # Role keywords
    if any(kw in context for kw in ['arrested', 'accused', 'suspect', 'charged', 'booked', 'detained']):
        return EntityRole.ACCUSED
    if any(kw in context for kw in ['complainant', 'victim', 'aggrieved', 'suffered']):
        return EntityRole.VICTIM
    if any(kw in context for kw in ['witness', 'deposed', 'stated', 'saw', 'seen']):
        return EntityRole.WITNESS
    if any(kw in context for kw in ['investigating officer', 'io ', 'si ', 'inspector', 'sh', 'sho']):
        return EntityRole.INVESTIGATING_OFFICER
    
    return EntityRole.ASSOCIATE


def attribute_phone_to_person(text: str, phone: str, persons: List[Dict]) -> Optional[str]:
    """Attribute a phone number to the nearest person in text."""
    if not persons:
        return None

    def _pname(p: Dict) -> str:
        return (p.get('name') or p.get('value') or '').strip()

    first_name = _pname(persons[0]) or None
    phone_idx = text.lower().find(phone.lower())
    if phone_idx == -1:
        return first_name
    
    # Find closest person before the phone
    closest_person = None
    min_distance = float('inf')
    
    for person in persons:
        pname = _pname(person)
        if not pname:
            continue
        person_idx = text.lower().find(pname.lower())
        if person_idx != -1 and person_idx < phone_idx:
            distance = phone_idx - person_idx
            if distance < min_distance:
                min_distance = distance
                closest_person = pname
    
    # If no person before, find closest after
    if not closest_person:
        for person in persons:
            pname = _pname(person)
            if not pname:
                continue
            person_idx = text.lower().find(pname.lower())
            if person_idx != -1 and person_idx > phone_idx:
                distance = person_idx - phone_idx
                if distance < min_distance:
                    min_distance = distance
                    closest_person = pname
    
    return closest_person or first_name


def attribute_account_to_person(text: str, account: str, persons: List[Dict]) -> Optional[str]:
    """Attribute a bank account to the nearest person in text."""
    return attribute_phone_to_person(text, account, persons)


def filter_entities(entities: List[Dict], full_text: str) -> List[Dict]:
    """Main cleaning pipeline for extracted entities."""
    cleaned = []
    persons = []
    
    # First pass: collect and clean persons
    for ent in entities:
        if ent['entity_type'] == EntityType.PERSON:
            cleaned_name = clean_person_name(ent['value'])
            if cleaned_name and not is_locative_context(full_text, cleaned_name) and not is_officer_context(full_text, cleaned_name):
                ent['value'] = cleaned_name
                ent['normalized_value'] = cleaned_name.lower()
                persons.append(ent)
    
    # Extract complainant from FIR header
    complainant = extract_complainant(full_text)
    
    # Second pass: process all entities
    for ent in entities:
        if ent['entity_type'] == EntityType.PERSON:
            cleaned_name = clean_person_name(ent['value'])
            if not cleaned_name:
                continue
            if is_locative_context(full_text, cleaned_name):
                continue
            if is_officer_context(full_text, cleaned_name):
                ent['role'] = EntityRole.INVESTIGATING_OFFICER
            else:
                ent['role'] = infer_role(full_text, cleaned_name, EntityType.PERSON)
            
            # Override complainant role
            if complainant and cleaned_name.lower() == complainant.lower():
                ent['role'] = EntityRole.COMPLAINANT
            
            ent['value'] = cleaned_name
            ent['normalized_value'] = cleaned_name.lower()
            cleaned.append(ent)
            
        elif ent['entity_type'] == EntityType.PHONE:
            # Attribute phone to nearest person
            owner = attribute_phone_to_person(full_text, ent['value'], persons)
            if owner:
                ent['entity_metadata'] = ent.get('entity_metadata', {})
                ent['entity_metadata']['attributed_to'] = owner
            cleaned.append(ent)
            
        elif ent['entity_type'] == EntityType.BANK_ACCOUNT:
            # Attribute account to nearest person
            owner = attribute_account_to_person(full_text, ent['value'], persons)
            if owner:
                ent['entity_metadata'] = ent.get('entity_metadata', {})
                ent['entity_metadata']['attributed_to'] = owner
            cleaned.append(ent)
            
        else:
            # Keep other entities as-is
            cleaned.append(ent)
    
    return cleaned


def deduplicate_entities(entities: List[Dict]) -> List[Dict]:
    """Remove duplicate entities based on type and normalized value."""
    seen = set()
    unique = []
    
    for ent in entities:
        key = (ent['entity_type'], ent.get('normalized_value', ent['value'].lower()))
        if key not in seen:
            seen.add(key)
            unique.append(ent)
    
    return unique