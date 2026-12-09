import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Lazy spaCy loading to avoid pydantic v1/v2 conflicts at import time
nlp = None
SPACY_AVAILABLE = False


def _get_spacy():
    """Lazy load spaCy model on first use."""
    global nlp, SPACY_AVAILABLE
    if nlp is None:
        try:
            import spacy
            nlp = spacy.load("en_core_web_sm")
            SPACY_AVAILABLE = True
        except OSError:
            nlp = None
            SPACY_AVAILABLE = False
        except Exception:
            # Handle pydantic v1/v2 compatibility issues
            nlp = None
            SPACY_AVAILABLE = False
    return nlp


@dataclass
class ExtractedEntity:
    entity_type: str
    value: str
    start: int
    end: int
    confidence: int = 100
    context: str = ""
    entity_metadata: Dict[str, Any] = None


# Regex patterns for structured entities
PHONE_PATTERN = re.compile(
    r'(?:\+91[\s-]?)?(?:[6-9]\d{9}|[0-9]{10})',
    re.IGNORECASE
)

VEHICLE_PATTERN = re.compile(
    r'[A-Z]{2}[0-9]{1,2}[A-Z]{1,2}[0-9]{4}',
    re.IGNORECASE
)

AADHAAR_PATTERN = re.compile(
    r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'
)

PAN_PATTERN = re.compile(
    r'\b[A-Z]{5}[0-9]{4}[A-Z]\b'
)

BANK_ACCOUNT_PATTERN = re.compile(
    r'\b\d{9,18}\b'
)

IFSC_PATTERN = re.compile(
    r'\b[A-Z]{4}0[A-Z0-9]{6}\b'
)

EMAIL_PATTERN = re.compile(
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
)

AMOUNT_PATTERN = re.compile(
    r'(?:Rs\.?|INR|₹)\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
    re.IGNORECASE
)

DATE_PATTERN = re.compile(
    r'\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})\b'
)

IPC_PATTERN = re.compile(
    r'(?:Section|Sec\.?|§)\s*(\d+[A-Z]?(?:\s*[/,]\s*\d+[A-Z]?)*)',
    re.IGNORECASE
)


# Crime-related keywords for context
CRIME_KEYWORDS = {
    'theft': ['theft', 'stolen', 'steal', 'robbery', 'burglary', 'snatching'],
    'fraud': ['fraud', 'cheat', 'cheating', 'scam', 'embezzle', 'misappropriation'],
    'assault': ['assault', 'attack', 'beat', 'injury', 'hurt', 'grievous'],
    'murder': ['murder', 'killed', 'homicide', 'death', 'fatal'],
    'kidnapping': ['kidnap', 'abduct', 'abduction', 'confine'],
    'drugs': ['drug', 'narcotic', 'ganja', 'charas', 'heroin', 'cocaine', 'opium'],
    'cyber': ['cyber', 'hack', 'phishing', 'malware', 'ransomware', 'online fraud'],
    'corruption': ['bribe', 'corruption', 'gratification', 'undue advantage'],
}


def extract_phones(text: str) -> List[ExtractedEntity]:
    """Extract phone numbers."""
    entities = []
    for match in PHONE_PATTERN.finditer(text):
        phone = match.group()
        # Normalize
        phone = re.sub(r'[\s-]', '', phone)
        if phone.startswith('+91'):
            phone = phone[3:]
        elif phone.startswith('91') and len(phone) == 12:
            phone = phone[2:]
        
        entities.append(ExtractedEntity(
            entity_type="phone",
            value=phone,
            start=match.start(),
            end=match.end(),
            confidence=95,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_vehicles(text: str) -> List[ExtractedEntity]:
    """Extract vehicle registration numbers."""
    entities = []
    for match in VEHICLE_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="vehicle",
            value=match.group().upper(),
            start=match.start(),
            end=match.end(),
            confidence=98,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_aadhaar(text: str) -> List[ExtractedEntity]:
    """Extract Aadhaar numbers."""
    entities = []
    for match in AADHAAR_PATTERN.finditer(text):
        aadhaar = re.sub(r'[\s-]', '', match.group())
        entities.append(ExtractedEntity(
            entity_type="aadhaar",
            value=aadhaar,
            start=match.start(),
            end=match.end(),
            confidence=99,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_pan(text: str) -> List[ExtractedEntity]:
    """Extract PAN numbers."""
    entities = []
    for match in PAN_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="pan",
            value=match.group().upper(),
            start=match.start(),
            end=match.end(),
            confidence=99,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_bank_accounts(text: str) -> List[ExtractedEntity]:
    """Extract bank account numbers (9-18 digits)."""
    entities = []
    for match in BANK_ACCOUNT_PATTERN.finditer(text):
        # Avoid matching phone numbers, Aadhaar, etc.
        val = match.group()
        if len(val) >= 9 and len(val) <= 18:
            # Check context for banking keywords
            context = text[max(0, match.start()-100):match.end()+100].lower()
            banking_keywords = ['account', 'acct', 'bank', 'transfer', 'deposit', 'withdraw', 'credit', 'debit']
            if any(kw in context for kw in banking_keywords):
                entities.append(ExtractedEntity(
                    entity_type="bank_account",
                    value=val,
                    start=match.start(),
                    end=match.end(),
                    confidence=85,
                    context=context
                ))
    return entities


def extract_ifsc(text: str) -> List[ExtractedEntity]:
    """Extract IFSC codes."""
    entities = []
    for match in IFSC_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="ifsc",
            value=match.group().upper(),
            start=match.start(),
            end=match.end(),
            confidence=99,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_emails(text: str) -> List[ExtractedEntity]:
    """Extract email addresses."""
    entities = []
    for match in EMAIL_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="email",
            value=match.group().lower(),
            start=match.start(),
            end=match.end(),
            confidence=95,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_amounts(text: str) -> List[ExtractedEntity]:
    """Extract monetary amounts."""
    entities = []
    for match in AMOUNT_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="amount",
            value=match.group(1).replace(',', ''),
            start=match.start(),
            end=match.end(),
            confidence=90,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_dates(text: str) -> List[ExtractedEntity]:
    """Extract dates."""
    entities = []
    for match in DATE_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="date",
            value=match.group(),
            start=match.start(),
            end=match.end(),
            confidence=85,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_ipc_sections(text: str) -> List[ExtractedEntity]:
    """Extract IPC section references."""
    entities = []
    for match in IPC_PATTERN.finditer(text):
        entities.append(ExtractedEntity(
            entity_type="ipc_section",
            value=match.group(1).strip(),
            start=match.start(),
            end=match.end(),
            confidence=95,
            context=text[max(0, match.start()-50):match.end()+50]
        ))
    return entities


def extract_with_spacy(text: str) -> List[ExtractedEntity]:
    """Extract entities using spaCy NER."""
    nlp_instance = _get_spacy()
    if nlp_instance is None:
        return []
    
    entities = []
    doc = nlp_instance(text)
    
    for ent in doc.ents:
        # Map spaCy labels to our entity types
        label_map = {
            'PERSON': 'person',
            'GPE': 'location',  # Countries, cities, states
            'LOC': 'location',  # Non-GPE locations
            'ORG': 'organization',
            'DATE': 'date',
            'MONEY': 'amount',
        }
        
        entity_type = label_map.get(ent.label_)
        if entity_type:
            entities.append(ExtractedEntity(
                entity_type=entity_type,
                value=ent.text,
                start=ent.start_char,
                end=ent.end_char,
                confidence=80,
                context=text[max(0, ent.start_char-50):ent.end_char+50]
            ))
    
    return entities


def extract_all_regex(text: str) -> List[ExtractedEntity]:
    """Run all regex extractors."""
    all_entities = []
    
    extractors = [
        extract_phones,
        extract_vehicles,
        extract_aadhaar,
        extract_pan,
        extract_bank_accounts,
        extract_ifsc,
        extract_emails,
        extract_amounts,
        extract_dates,
        extract_ipc_sections,
    ]
    
    for extractor in extractors:
        all_entities.extend(extractor(text))
    
    return all_entities


def extract_entities(text: str) -> List[Dict[str, Any]]:
    """Main extraction function - combines regex and spaCy."""
    all_entities = []
    
    # Regex extraction (high precision for structured data)
    regex_entities = extract_all_regex(text)
    all_entities.extend(regex_entities)
    
    # spaCy extraction (for unstructured names, locations, orgs)
    spacy_entities = extract_with_spacy(text)
    all_entities.extend(spacy_entities)
    
    # Convert to dict format
    result = []
    for ent in all_entities:
        result.append({
            "entity_type": ent.entity_type,
            "value": ent.value,
            "start": ent.start,
            "end": ent.end,
            "confidence": ent.confidence,
            "context": ent.context,
            "entity_metadata": ent.entity_metadata or {}
        })
    
    return result


def analyze_cdr_pattern(text: str) -> Dict[str, Any]:
    """Analyze CDR text for patterns."""
    # This would analyze call detail record dumps
    # For now, return basic structure
    phones = [e for e in extract_phones(text)]
    
    return {
        "phones_found": len(phones),
        "unique_phones": list(set(p.value for p in phones)),
        "call_patterns": []
    }


def extract_fir_header(text: str) -> Dict[str, Any]:
    """Extract structured header info from FIR text."""
    result = {
        "fir_number": None,
        "police_station": None,
        "district": None,
        "state": None,
        "date": None,
        "ipc_sections": []
    }
    
    lines = text.split('\n')[:30]
    
    for line in lines:
        line_lower = line.lower().strip()
        
        if any(kw in line_lower for kw in ['fir no', 'fir number', 'cr no', 'crime no']):
            parts = re.split(r'[:：]', line, 1)
            if len(parts) > 1:
                result["fir_number"] = parts[1].strip()
        
        if 'police station' in line_lower or line_lower.startswith('ps '):
            parts = re.split(r'[:：]', line, 1)
            if len(parts) > 1:
                result["police_station"] = parts[1].strip()
        
        if 'district' in line_lower and 'police' not in line_lower:
            parts = re.split(r'[:：]', line, 1)
            if len(parts) > 1:
                result["district"] = parts[1].strip()
        
        if 'state' in line_lower:
            parts = re.split(r'[:：]', line, 1)
            if len(parts) > 1:
                result["state"] = parts[1].strip()
    
    # Extract IPC sections
    ipc_entities = extract_ipc_sections(text)
    result["ipc_sections"] = [e.value for e in ipc_entities]
    
    return result


def detect_crime_keywords(text: str) -> List[str]:
    """Detect crime categories from keywords."""
    text_lower = text.lower()
    detected = []
    
    for category, keywords in CRIME_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            detected.append(category)
    
    return detected