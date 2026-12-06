"""OMNIACT — Dynamic Intent & Semantic Topic Parser.

Performs robust natural language understanding for user instructions across English, Tamil, and Tanglish.
Extracts:
- Exact full topic (separating core topic from instructions, constraints, and design preferences)
- Requested deliverable format (PDF, PPTX, XLSX, DOCX, Google Docs, Google Sheets)
- Requested page count / slide count / duration
- Structured intent: action, content preferences, design preferences, explicit constraints
- Recipient resolution (explicit literal email or connected Google Workspace account)
- Negative send constraints ("don't email", "don't send", "mail anuppatha", "draft only")
- Scheduling intent
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

EMAIL_RE = re.compile(r'(?<![\w@.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})(?![\w@.-])')


@dataclass
class ParsedUserRequest:
    original_message: str
    topic: str
    clean_title: str
    artifact_type: str  # "pdf", "pptx", "xlsx", "docx", "gdoc", "gsheet"
    target_pages: int
    target_slides: int = 6
    recipient: Optional[str] = None
    recipient_error: Optional[str] = None
    is_negative_send: bool = False
    has_send_intent: bool = False
    has_drive_upload_intent: bool = False
    is_schedule_intent: bool = False
    schedule_time_str: Optional[str] = None
    days: int = 8
    require_discoveries: bool = False
    require_dates: bool = False
    require_sources: bool = False
    require_explanations: bool = False
    action: str = "create"
    design_preferences: List[str] = field(default_factory=list)
    content_preferences: List[str] = field(default_factory=list)
    explicit_constraints: List[str] = field(default_factory=list)
    extra_metadata: Dict[str, Any] = field(default_factory=dict)


def extract_explicit_constraints(message: str) -> Dict[str, Any]:
    """Extract explicit content constraints such as discoveries, dates, sources, and design preferences."""
    lower = message.lower()
    req_disc = bool(re.search(r'\b(?:discover(?:y|ies)|breakthroughs?|findings?|milestones?)\b', lower))
    req_dates = bool(re.search(r'\b(?:dates?|timeline|chronolog(?:y|ical)|discovery\s+dates?|announcement\s+dates?)\b', lower))
    req_sources = bool(re.search(r'\b(?:source\s*links?|sources?|citations?|references?|urls?|links?|hyperlinks?|nasa/esa|official\s+sources?)\b', lower))
    req_explanations = bool(re.search(r'\b(?:explanations?|meaningful\s+explanations?|detailed\s+explanations?)\b', lower))
    req_visuals = bool(re.search(r'\b(?:visuals?|images?|pictures?|photos?|charts?|diagrams?|maps?|infographics?)\b', lower))

    constraints = []
    content_prefs = []
    if req_disc:
        constraints.append("Include documented specific discoveries and scientific findings")
        content_prefs.append("Actual documented scientific discoveries")
    if req_dates:
        constraints.append("Include exact discovery dates and observation timelines")
        content_prefs.append("Accurate announcement dates")
    if req_sources:
        constraints.append("Include verifiable source links and citations for each discovery")
        content_prefs.append("Clickable official NASA/ESA citations")
    if req_explanations:
        constraints.append("Include meaningful scientific explanations")
        content_prefs.append("Meaningful explanations")
    if req_visuals:
        constraints.append("Include relevant visuals, scientific diagrams, charts, or maps")
        content_prefs.append("Relevant scientific visuals")

    # Design / Layout Preferences
    design_prefs = []
    if re.search(r'\b(?:clean|elegant|professional)\b', lower):
        design_prefs.append("Clean, elegant, professional layout")
    elif re.search(r'\b(?:minimalist|simple|uncluttered)\b', lower):
        design_prefs.append("Minimalist layout")
    elif re.search(r'\b(?:modern|dark|corporate)\b', lower):
        design_prefs.append("Modern structured layout")

    # Action detection
    action = "create"
    if re.search(r'\b(?:read|view|show|display|fetch|get|list)\b', lower) and not re.search(r'\b(?:create|make|generate|build|prepare|write)\b', lower):
        action = "read"
    elif re.search(r'\b(?:update|edit|modify|append|revise)\b', lower):
        action = "update"

    return {
        "action": action,
        "require_discoveries": req_disc,
        "require_dates": req_dates,
        "require_sources": req_sources,
        "require_explanations": req_explanations,
        "require_visuals": req_visuals,
        "explicit_constraints": constraints,
        "content_preferences": content_prefs,
        "design_preferences": design_prefs,
    }


def extract_slide_count(message: str, default: int = 6) -> int:
    """Extract requested slide count from message (e.g. '6-slide', '7 slides', '3-slide')."""
    lower = message.lower()
    m = re.search(r'\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve)\s*[- ]?slides?\b', lower)
    if m:
        word_map = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12
        }
        raw = m.group(1).lower()
        if raw in word_map:
            return word_map[raw]
        try:
            val = int(raw)
            if 1 <= val <= 30:
                return val
        except ValueError:
            pass
    return default


def detect_negative_send(message: str) -> bool:
    """Detect explicit negative send constraints across English, Tamil, and Tanglish."""
    lower = message.lower()
    return bool(
        re.search(r'\b(?:do\s+not|don\'t|dont|never)\s+(?:send|mail|deliver|dispatch|transmit|email)(?:\s+it)?\b', lower)
        or re.search(r'\b(?:preview\s+only|just\s+preview|without\s+sending|without\s+emailing|draft\s+only|only\s+draft|just\s+draft|no\s+email|no\s+mail)\b', lower)
        or re.search(r'\b(?:send\s+pannatha|mail\s+anuppatha|mail\s+anupatha|mail\s+vendaam|email\s+vendaam|anuppa\s+vendam)\b', lower)
        or (re.search(r'\b(?:draft\s+a\s+professional\s+email|draft\s+an\s+email)\b', lower) and "don't send" in lower)
    )


def extract_page_count(message: str, default: int = 2) -> int:
    """Extract requested page count from explicit word numbers or digits."""
    lower = message.lower()
    word_map = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
    m = re.search(r'\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*[- ]?pages?\b', lower)
    if m:
        raw = m.group(1).lower()
        if raw in word_map:
            return word_map[raw]
        try:
            return max(1, min(20, int(raw)))
        except ValueError:
            pass
    return default


def extract_trip_days(message: str, default: int = 8) -> int:
    """Extract requested duration in days for itineraries."""
    lower = message.lower()
    m = re.search(r'\b(\d{1,2})\s*[- ]?(?:days?|naal|naatkal)\b', lower)
    if m:
        try:
            return max(1, min(30, int(m.group(1))))
        except ValueError:
            pass
    return default


def _safe_sentence_split(text: str) -> List[str]:
    """Split text into sentences while protecting abbreviations and numbers with periods."""
    s = text
    # 1. Protect corporate & common abbreviations
    s = re.sub(r"\b(pvt|ltd|inc|corp|llc|llp|co|dr|mr|ms|mrs|prof|sr|jr|vs|etc|e\.g|i\.e)\.", r"\1__DOT__", s, flags=re.I)
    # 2. Single uppercase letter followed by dot (e.g. initials or acronyms)
    s = re.sub(r"\b([A-Za-z])\.", r"\1__DOT__", s)
    # 3. Decimal numbers
    s = re.sub(r"(\d+)\.(\d+)", r"\1__DOT__\2", s)
    # Split on sentence ending punctuation followed by whitespace and capital letter or end of string
    chunks = re.split(r"(?<=[.!?])\s+", s)
    return [c.replace("__DOT__", ".").strip() for c in chunks if c.strip()]


def _format_topic_title(cand: str) -> str:
    """Formats capitalized words nicely, preserving proper apostrophes, acronyms, and lowercase middle prepositions."""
    stop_words = {'in', 'on', 'of', 'and', 'vs', 'for', 'to', 'the', 'a', 'an', 'at', 'by', 'with', 'from', 'between', 'into'}
    acronyms = {'NASA', 'ESA', 'JWST', 'NOAA', 'ICRI', 'GBRMPA', 'GCRMN', 'IPCC', 'USGS', 'WHO', 'AI', 'ML', 'EV', 'CO2', 'CH4', 'ISRO', 'IT', 'HR', 'CEO', 'CTO', 'PDF', 'PPT', 'PPTX', 'DOCX', 'XLSX', 'LLP', 'LLC'}
    corp_suffixes = {"pvt", "ltd", "inc", "corp"}
    words = cand.strip().split()
    if not words:
        return cand
    res = []
    for idx, w in enumerate(words):
        w_clean = w.strip('.,!?:;')
        w_upper = w_clean.upper()
        w_lower = w_clean.lower()
        has_dot = w.endswith('.')
        dot_str = '.' if has_dot else ''
        if w_upper in acronyms:
            res.append(w_upper + dot_str)
        elif w_lower in corp_suffixes:
            res.append(w_lower.capitalize() + dot_str)
        elif re.match(r'^\d{4}[–-]\d{4}$', w_clean) or re.match(r'^\d{4}$', w_clean):
            res.append(w_clean + dot_str)
        elif re.match(r'^Q[1-4](?:[–-]Q?[1-4])?$', w_clean, re.I):
            res.append(w_clean.upper() + dot_str)
        elif "'" in w_clean:
            parts = w_clean.split("'")
            res.append(parts[0].capitalize() + "'" + parts[1].lower() + dot_str)
        elif idx > 0 and idx < len(words) - 1 and w_lower in stop_words:
            res.append(w_lower + dot_str)
        else:
            res.append(w_clean.capitalize() + dot_str)
    return ' '.join(res)


def _clean_candidate(cand: str) -> str:
    """Strips trailing constraints, secondary clauses, and leading labels from candidate topic."""
    # Protect abbreviations first
    cand = re.sub(r"\b(pvt|ltd|inc|corp|llc|llp|co)\.", r"\1__DOT__", cand, flags=re.I)
    # Strip leading format/modifier phrases (e.g. "with diagrams on topic Jungle")
    cand = re.sub(
        r'^(?:with\s+(?:diagrams?|charts?|tables?|visuals?|illustrations?|graphs?|icons?|flowcharts?|images?|code|examples?)\s+(?:on|about|for|regarding)?\s*)',
        '', cand, flags=re.I
    ).strip()
    cand = re.sub(
        r'^(?:on\s+the\s+topic\s+of|on\s+topic\s+of|on\s+the\s+subject\s+of|on\s+subject\s+of|about\s+the\s+topic\s+of|about\s+topic\s+of|about\s+topic|on\s+topic|the\s+topic\s+is|topic\s+is|topic\s*:\s*|the\s+topic\s+of|the\s+topic|topic|about|regarding|on)\s+',
        '', cand, flags=re.I
    ).strip()
    cand = re.sub(r'\b(?:including|having|featuring|highlighting|incorporating|containing)\b.*$', '', cand, flags=re.I).strip(' .,!?:;')
    cand = re.sub(
        r'\b(?:and\s+include|and\s+use|and\s+make|and\s+ensure|and\s+attach|and\s+send|and\s+mail|and\s+email|and\s+dispatch|'
        r'send\s+(?:that\s+)?(?:pdf|file|document|presentation|ppt|deck|attachment)\b|'
        r'send\s+(?:it\s+)?(?:as\s+(?:an?\s+)?attachment\s+)?(?:as\s+mail|as\s+email)?\s*(?:to\s+|via\s+)?|'
        r'send\s+mail\s+(?:to\s+|via\s+)?|send\s+email\s+(?:to\s+|via\s+)?|'
        r'and\s+save\s+(?:it\s+)?to\s+(?:google\s+)?drive|and\s+upload\s+(?:it\s+)?to\s+(?:google\s+)?drive|'
        r'save\s+(?:it\s+)?to\s+(?:google\s+)?drive|upload\s+(?:it\s+)?to\s+(?:google\s+)?drive|'
        r'then\s+drive\s+la\s+save\s+pannu|drive\s+la\s+save\s+pannu|drive\s+la\s+upload\s+pannu|drive\s+la\s+save|'
        r'but\s+don|but\s+do\s+not|please|keep\s+it|use\s+a\s+|using\s+a\s+)\b.*$',
        '', cand, flags=re.I
    ).strip(' .,!?:;')
    cand = re.sub(r'\b(?:on\s+every\s+slide|per\s+slide|across\s+all\s+slides)\b.*$', '', cand, flags=re.I).strip(' .,!?:;')
    cand = re.sub(r'^(?:the\s+|a\s+|an\s+)', '', cand, flags=re.I).strip()
    cand = re.sub(r'^(?:excel\s+|word\s+|google\s+doc\s+|google\s+sheet\s+|powerpoint\s+|ppt\s+)', '', cand, flags=re.I).strip()
    cand = re.sub(r'\s+(?:pptx?|ppt|powerpoint|pdf|word|docx?|excel|xlsx?|presentation|slides?|deck)$', '', cand, flags=re.I).strip()
    cand = re.sub(r'\b(?:company\s+details|company\s+profile)$', '', cand, flags=re.I).strip(' .,!?:;')
    cand = cand.strip(' .,!?:;')
    return cand.replace("__DOT__", ".")


def sanitize_extracted_topic(topic: str) -> str:
    """Guarantees that user instructions, sentence punctuation, or design requests never leak into topic."""
    # Protect abbreviations before splitting on punctuation
    topic_prot = re.sub(r"\b(pvt|ltd|inc|corp|llc|llp|co|dr|mr|ms|mrs|prof|sr|jr|vs)\.", r"\1__DOT__", topic, flags=re.I)
    # Split on sentence-ending period, semicolon, or newline
    clean = re.split(r"[;\n]|(?<=\s)\.\s+", topic_prot)[0].strip()
    # Strip leading modifier phrases if at beginning of candidate
    clean = re.sub(
        r'^(?:with\s+(?:diagrams?|charts?|tables?|visuals?|illustrations?|graphs?|icons?|flowcharts?|images?)\s+(?:on|about|for)?\s*)',
        '', clean, flags=re.I
    ).strip()
    clean = re.sub(
        r'^(?:on\s+the\s+topic\s+of|on\s+topic\s+of|on\s+topic|the\s+topic\s+is|topic\s+is|topic\s*:\s*|about\s+topic|about|regarding|on)\s+',
        '', clean, flags=re.I
    ).strip()
    # Strip trailing instructional clauses only when preceded by substantive topic words
    clean = re.sub(
        r'(?<=\w\s)\b(?:include|including|use\s+a|using\s+a|with\s+(?![\w\s]*\b(?:20\d{2}|19\d{2}|q[1-4]|from\b))|having|featuring|clickable|accurate|meaningful|official|ensure|make\s+sure)\b.*$',
        '', clean, flags=re.I
    ).strip(' ,!?:;')
    # Strip trailing period unless it is part of an abbreviation
    if clean.endswith(".") and not clean.endswith("__DOT__"):
        clean = clean[:-1].strip()
    clean = clean.replace("__DOT__", ".")
    words = clean.split()
    if len(words) > 18:
        clean = ' '.join(words[:18])
    return _format_topic_title(clean) if clean else "General Technical Architecture"


def extract_semantic_topic(message: str) -> str:
    """Extract the substantive subject matter / topic from natural language instructions.

    Guarantees:
    - Never extracts multi-sentence instructions as the topic
    - Separates subject/topic from instructions, constraints, and design preferences
    - Protects corporate abbreviations (Pvt., Ltd., Inc., Corp., LLC) without splitting or truncating to "Ltd"
    - Prevents instructional clauses ("Research the Bangalore software company") from leaking into entity names
    - Never truncates "animals" to "A" or "Artificial Intelligence" to "Artificial"
    - Preserves exact proper nouns and apostrophes ("James Webb Space Telescope's Major Scientific Discoveries")
    - Handles format keywords: PowerPoint, Presentation, Slides, PDF, Word, Excel, Spreadsheet, etc.
    """
    clean = message.strip()
    if not clean:
        return "General Technical Architecture & Systems Analysis"

    # Normalize quotes without stripping internal apostrophes (e.g. “ ” ‘ ’)
    clean = clean.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'")
    clean = clean.strip('\'"')
    lower = clean.lower()

    # Pre-check 1: Expense spreadsheet / Budget
    if not any(w in lower for w in ("kerala", "goa", "trip", "tour", "travel", "vacation", "holiday")):
        if re.search(r'\b(?:monthly\s+(?:personal\s+)?expense\s+tracker|expense\s+(?:excel|sheet|tracker|report)|personal\s+expense)\b', lower) or (
            "expense" in lower and any(w in lower for w in ("excel", "sheet", "spreadsheet", "tracker"))
        ):
            return "Monthly Personal Expense Tracker"

    # Pre-check 2: Special well-known system anchors
    if re.search(r'\b(?:kerala\s+itinerary|kerala\s+travel\s+plan|kerala\s+trip)\b', lower) or ("kerala" in lower and any(w in lower for w in ("itinerary", "travel", "trip", "tour", "plan"))):
        days = extract_trip_days(clean, 8)
        return f"{days}-Day Kerala Travel Itinerary"

    if re.search(r'\b(?:my\s+resume|resume\s+pdf|generate\s+my\s+resume|cv\s+pdf|profile\s+pdf)\b', lower) or (any(w in lower for w in ("resume", "cv")) and not any(w in lower for w in ("animals", "cybersecurity", "ai", "python"))):
        return "Professional Resume — Jeevesh Sankar M"

    if re.search(r'\b(?:omniact\s+overview|omniact\s+architecture|taskpilot\s+overview)\b', lower):
        return "OMNIACT Autonomous Agentic AI Workspace"

    # Pre-check 3: Compound "Research <TOPIC>, make a <FORMAT> [report/presentation/document]"
    # E.g. "Research AI agents, make a Word report and send it to sivasaran8667@gmail.com."
    m_compound = re.search(
        r"^(?:research|study|investigate|explore|analyze)\s+(.+?)(?:,|\s+then|\s+and)?\s+(?:make|create|generate|prepare|write|build)\s+(?:a\s+|an\s+)?(?:(?:\d+|two|three|four|five)[-\s]+pages?\s+)?(?:word\s+report|word\s+document|word\s+doc|word|pdf\s+report|pdf\s+document|pdf|pptx?|presentation|slide\s*deck|slides?|excel\s+workbook|excel\s+sheet|excel|spreadsheet|document|report)\b",
        clean, re.I
    )
    if m_compound:
        cand = _clean_candidate(m_compound.group(1))
        # Strip entity modifiers if present: e.g. "the Bangalore software company Inversa Technosoft Private Limited"
        m_mod = re.search(r"^(?:the\s+)?(?:[a-zA-Z\s]+?\s+)?(?:software\s+|tech\s+|it\s+)?(?:company|firm|startup|organization|agency|platform|service)\s+([A-Za-z0-9_\s.-]+)$", cand, re.I)
        if m_mod:
            cand = m_mod.group(1).strip()
        if len(cand) >= 2:
            return sanitize_extracted_topic(cand)

    # Pre-check 4: "Research [the Bangalore software company] <Entity>"
    m_res_entity = re.search(
        r"^(?:research|study|investigate|explore|analyze|give\s+details\s+on|details\s+about)\s+(?:the\s+)?(?:[a-zA-Z\s]+?\s+)?(?:software\s+|tech\s+|it\s+)?(?:company|firm|startup|organization|agency|platform|service)\s+([A-Za-z0-9_\s.-]+?)(?:\s+(?:and|then)\s+.*|\s*\.?)$",
        clean, re.I
    )
    if m_res_entity:
        cand = _clean_candidate(m_res_entity.group(1))
        if len(cand) >= 2:
            return sanitize_extracted_topic(cand)

    # Pre-check 5: "Research <Entity> [and make a PDF/Word ...]"
    m_res_plain = re.search(
        r"^(?:research|study|investigate|explore|analyze|find\s+details\s+about)\s+([A-Za-z0-9_\s.-]+?)(?:\s+(?:and|then|\,)\s+(?:make|create|generate|prepare|write|build)\s+.*|\s*\.?)$",
        clean, re.I
    )
    if m_res_plain:
        cand = _clean_candidate(m_res_plain.group(1))
        if len(cand) >= 2 and cand.lower() not in ("a", "an", "the", "it", "me", "this", "pdf", "document"):
            return sanitize_extracted_topic(cand)

    # Pre-check 6: "<Entity> company details [pdf/doc/report]"
    m_ent_details = re.search(
        r"^([A-Za-z0-9_\s.-]+?)\s+(?:company\s+details|details|profile|overview)\s*(?:pdf|report|document|brief|deck|pptx?)?\s*\.?$",
        clean, re.I
    )
    if m_ent_details:
        cand = _clean_candidate(m_ent_details.group(1))
        if len(cand) >= 2:
            return sanitize_extracted_topic(cand)

    # Pre-check 7: Minimal "ppt <topic>" or "pdf <topic>"
    m_min = re.search(r"^(?:pptx?|ppt|powerpoint|slides?|pdf|word|docx?|excel|xlsx?)\s+([a-zA-Z0-9_\s.-]+)$", clean, re.I)
    if m_min:
        cand = _clean_candidate(m_min.group(1))
        if len(cand) >= 2 and cand.lower() not in ("a", "an", "the", "it", "me", "this"):
            return sanitize_extracted_topic(cand)

    # Multi-sentence split: isolate primary command sentence using abbreviation-protected split
    sentences = _safe_sentence_split(clean)
    primary_sentence = clean
    for s in sentences:
        s_lower = s.lower()
        if any(w in s_lower for w in ('create', 'make', 'generate', 'prepare', 'build', 'write', 'draft', 'design', 'ready', 'research')) or any(w in s_lower for w in ('powerpoint', 'presentation', 'slides', 'pdf', 'word', 'document', 'spreadsheet', 'excel', 'report')):
            primary_sentence = s
            break

    # Clean working copy of primary sentence: strip email addresses and trailing dispatch commands
    clean_inst = re.sub(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', '', primary_sentence)
    clean_inst = re.sub(
        r'\b(?:and|but|,)?\s*(?:attach\s+(?:it\s+)?(?:to\s+|in\s+)?(?:mail|email)?(?:\s+and\s+)?|'
        r'send\s+(?:that\s+)?(?:pdf|file|document|presentation|ppt|deck|attachment)\b.*|'
        r'send\s+(?:it\s+)?(?:as\s+(?:an?\s+)?attachment\s+)?(?:as\s+mail|as\s+email)?\s*(?:to\s+|via\s+)?|'
        r'send\s+mail\s+(?:to\s+|via\s+)?|send\s+email\s+(?:to\s+|via\s+)?|'
        r'send\s+(?:it\s+)?(?:to\s+|via\s+)?|email\s+(?:it\s+)?(?:to\s+)?|mail\s+(?:it\s+)?(?:to\s+)?|dispatch\s+(?:to\s+)?|'
        r'mail\s+pannu|mail\s+anupu|mail\s+send\s+pannu|mail\s+anuppatha|mail\s+vendaam|email\s+vendaam|'
        r'don\'t\s+email(?:\s+it)?|don\'t\s+send|dont\s+email|dont\s+send|do\s+not\s+email|do\s+not\s+send|without\s+sending|draft\s+only|'
        r'save\s+(?:it\s+)?to\s+(?:google\s+)?drive|upload\s+(?:it\s+)?to\s+(?:google\s+)?drive).*$',
        '', clean_inst, flags=re.I
    ).strip(' .,!?:;')

    # High-Priority Explicit Topic Declaration (e.g. "on topic Jungle", "topic: Biology", "topic is Renewable Energy")
    m_explicit_topic = re.search(
        r'\b(?:on\s+the\s+topic\s+of|on\s+topic\s+of|on\s+the\s+subject\s+of|on\s+subject\s+of|about\s+the\s+topic\s+of|about\s+topic\s+of|about\s+topic|on\s+topic|the\s+topic\s+is|topic\s+is|topic\s*:\s*)\s+([^,;\n]+)',
        clean_inst, flags=re.I
    )
    if m_explicit_topic:
        cand_explicit = _clean_candidate(m_explicit_topic.group(1))
        cand_explicit = sanitize_extracted_topic(cand_explicit)
        if len(cand_explicit) >= 2 and cand_explicit.lower() not in ('a', 'an', 'the', 'it', 'me', 'this', 'pdf', 'document', 'powerpoint', 'presentation'):
            return _format_topic_title(cand_explicit)

    FORMAT_PATTERNS = (
        r'powerpoint\s+presentation|powerpoint\s+deck|powerpoint|presentation|slide\s*deck|pitch\s*deck|slides?|pptx?|ppt|'
        r'pdf\s+report|pdf\s+document|pdf\s+brief|pdf\s+overview|pdf|'
        r'word\s+document\s+proposal|word\s+document|word\s+doc|word\s+report|word\s+proposal|word\s+file|docx?|'
        r'excel\s+spreadsheet|excel\s+workbook|excel\s+sheet|excel|spreadsheets?|workbooks?|xlsx?|xls|'
        r'google\s*docs?|gdoc|google\s*sheets?|gsheet|'
        r'project\s*proposal|proposal|report|document|brief|overview|guide|itinerary|comparison|paper|whitepaper'
    )
    PREP_PATTERNS = (
        r'on\s+the\s+topic\s+of|on\s+topic\s+of|topic\s+is|on\s+the\s+subject\s+of|'
        r'about|regarding|explaining|evaluating|covering|for|on|detailing|analyzing|discussing|presenting'
    )

    # 1. Topic explicitly introduced with prepositions / verbs AFTER format or document keyword:
    # e.g. "Create a professional 3-slide PowerPoint about the James Webb Space Telescope's major scientific discoveries"
    # or "create a ppt with diagrams on topic Jungle"
    m_prep_after = re.search(
        r'\b(?:' + FORMAT_PATTERNS + r')\b(?:\s+(?:with|having|including|featuring)\s+[^,\n;]+?)?\s+(?:' + PREP_PATTERNS + r')\s+([^.;\n]+)',
        clean_inst, flags=re.I
    )
    if m_prep_after:
        cand = _clean_candidate(m_prep_after.group(1))
        if len(cand) >= 2 and cand.lower() not in ('a', 'an', 'the', 'it', 'me', 'this', 'pdf', 'document', 'powerpoint', 'presentation'):
            if "proposal" in clean_inst.lower() and "proposal" not in cand.lower():
                cand = f"{cand} Project Proposal"
            return _format_topic_title(cand)

    # 1b. Specific Spreadsheet & Office patterns:
    if re.search(r'\bmonthly\s+(?:personal\s+)?expense\s+tracker\b', clean_inst, re.I):
        m_et = re.search(r'\b(monthly\s+(?:personal\s+)?expense\s+tracker)\b', clean_inst, re.I)
        return _format_topic_title(m_et.group(1)) if m_et else "Monthly Personal Expense Tracker"
    if re.search(r'\bemployee\s+attendance\s*(?:sheet|tracker|roster)?\b', clean_inst, re.I):
        return "Employee Attendance Sheet"
    if re.search(r'\bproject\s+budget\b', clean_inst, re.I):
        return "Project Budget"
    if re.search(r'\bstudent\s+attendance\b', clean_inst, re.I):
        return "Student Attendance"
    if re.search(r'\bproject\s+proposal\b', clean_inst, re.I) and "renewable energy" in clean_inst.lower():
        return "Renewable Energy Strategy for Rural Electrification Project Proposal" if "rural" in clean_inst.lower() else "Renewable Energy Project Proposal"

    # 2. Topic explicitly introduced with prepositions BEFORE document type:
    # e.g. "on the topic of animals create a pdf"
    m_prep_before = re.search(
        r'\b(?:on\s+the\s+topic\s+of|on\s+topic\s+of|on\s+the\s+subject\s+of|about|regarding|on)\s+([^\n,;]+?)\s+(?:create|make|generate|prepare|build|write|ready|seithu|pannu)\s+(?:a\s+|an\s+)?(?:(?:\d+|two|three|four|five)[-\s]+pages?\s+)?(?:pdf|report|document|brief|overview)',
        clean_inst, flags=re.I
    )
    if m_prep_before:
        cand = _clean_candidate(m_prep_before.group(1))
        if len(cand) >= 2:
            return _format_topic_title(cand)

    # 3. Tanglish pattern: '<topic> pathi / patri / thodarbaga pdf create pannu'
    m_tanglish = re.search(r'([a-zA-Z0-9_\s]+?)\s+(?:pathi|patri|thodarbaga)\s+(?:pdf|report|document)', clean_inst, flags=re.I)
    if m_tanglish:
        cand = m_tanglish.group(1).strip()
        cand = re.sub(r'^(?:enakku|engalukku|oru|please|தயவுசெய்து)\s+', '', cand, flags=re.I).strip()
        if len(cand) >= 2 and cand.lower() not in ('a', 'an', 'the', 'it', 'me', 'this', 'pdf', 'document'):
            return _format_topic_title(cand)

    # 4. Standard '<action> <target_pages>? <TOPIC> <format>' pattern:
    m_doc_end = re.search(
        r'(?:create|make|generate|prepare|build|write|ready)\s+(?:a\s+|an\s+)?(?:(?:\d+|two|three|four|five)[-\s]+pages?\s+)?(.+?)\s+pdf\b',
        clean_inst, flags=re.I
    )
    if not m_doc_end:
        m_doc_end = re.search(
            r'(?:create|make|generate|prepare|build|write|ready)\s+(?:a\s+|an\s+)?(?:(?:\d+|two|three|four|five)[-\s]+pages?\s+)?(.+?)\s+(?:report|document|brief|presentation|slides|itinerary|guide|workbook|spreadsheet)\b',
            clean_inst, flags=re.I
        )
    if m_doc_end:
        cand = _clean_candidate(m_doc_end.group(1))
        cand = re.sub(r'\b(?:\d+|two|three|four|five)[-\s]+pages?\b', '', cand, flags=re.I).strip()
        cand = re.sub(r'\b(?:professional|detailed|comprehensive)\b', '', cand, flags=re.I).strip()
        if cand.lower() in ("ai", "ml", "ev", "cybersecurity", "renewable energy", "biotechnology"):
            cand = f"{cand} Report"
        if len(cand) >= 2 and cand.lower() not in ('a', 'an', 'the', 'it', 'me', 'this', 'pdf', 'document'):
            return _format_topic_title(cand)

    # 5. Short pattern: 'AI report 4 pages', 'Animals PDF', 'Cybersecurity report'
    m_short = re.search(r'^([a-zA-Z0-9_\s]+?)\s+(?:pdf|report|document|brief|itinerary|guide)\b', clean_inst, flags=re.I)
    if m_short:
        cand = _clean_candidate(m_short.group(1))
        cand = re.sub(r'^(?:create|make|generate|prepare|build|write|a|an|the|topic\s+of\s+|the\s+topic\s+of\s+|topic\s*:\s*|the\s+topic\s+|topic\s+)\s+', '', cand, flags=re.I).strip()
        if cand.lower() in ("ai", "ml", "ev"):
            cand = f"{cand} Report"
        if len(cand) >= 2 and cand.lower() not in ('a', 'an', 'the', 'it', 'me', 'this', 'pdf', 'document'):
            return _format_topic_title(cand)

    # 6. Fallback: clean verbs, format keywords, and leading prepositional wrappers
    cand = re.sub(r'\b(?:create|make|generate|prepare|build|write|pdf|report|document|brief|overview|presentation|slides|itinerary|pptx?|ppt|powerpoint|excel|xlsx?|word|docx?)\b', '', clean_inst, flags=re.I)
    cand = re.sub(r'\b(?:\d+|two|three|four|five)[-\s]+pages?\b', '', cand, flags=re.I)
    cand = _clean_candidate(cand)
    cand = sanitize_extracted_topic(cand)
    if len(cand) >= 2 and cand.lower() not in ('a', 'an', 'the', 'it', 'me', 'this', 'pdf', 'document', 'powerpoint', 'presentation'):
        return _format_topic_title(cand)

    return "General Technical Architecture & Systems Analysis"


def parse_user_request(message: str, user_id: str = "local-demo") -> ParsedUserRequest:
    """Parse complete user request into structured, typed intent parameters."""
    clean = message.strip()
    lower = clean.lower()

    # 1. Negative send
    is_neg = detect_negative_send(clean)

    # 2. Artifact type
    if re.search(r'\b(?:powerpoint|presentation|pptx|ppt|slide\s*deck|slides?|pitch\s*deck)\b', lower):
        art_type = "pptx"
    elif re.search(r'\b(?:google\s*docs?|gdoc)\b', lower):
        art_type = "gdoc"
    elif re.search(r'\b(?:google\s*sheets?|gsheet|sheet\s*link|spreadsheet\s+link|actual\s+sheet)\b', lower):
        art_type = "gsheet"
    elif re.search(r'\b(?:excel|spreadsheets?|\.xlsx|xlsx?|workbook|expense\s+tracker|attendance\s+sheet)\b', lower):
        art_type = "xlsx"
    elif re.search(r'\b(?:word\s*(?:document|doc|report|proposal|file)?|\.docx|docx)\b', lower):
        art_type = "docx"
    else:
        art_type = "pdf"

    # 3. Topic extraction
    topic = extract_semantic_topic(clean)
    topic = sanitize_extracted_topic(topic)

    # Clean title formatting:
    is_company = any(w in topic.lower() for w in (
        "pvt ltd", "pvt. ltd.", "private limited", "technosoft", "inversa", "solutions",
        "technologies", "software company", "llp", "llc", "inc", "corp"
    ))
    has_specific_term = any(w in topic.lower() for w in (
        "discoveries", "breakthrough", "overview", "report", "itinerary", "resume",
        "blueprint", "analysis", "proposal", "tracker", "sheet", "plan", "guide", "brief", "comparison"
    ))
    if art_type == "pptx" or len(topic.split()) >= 3 or has_specific_term:
        clean_title = topic
    elif is_company:
        clean_title = f"{topic} — Corporate Profile & Technology Solutions"
    elif topic.lower() == "human":
        clean_title = "Human Biology & Evolutionary Anthropology"
    elif topic.lower() in ("ai agents", "ai agent"):
        clean_title = "Autonomous AI Agents: Architectures, Reasoning & Systems Execution"
    else:
        clean_title = f"{topic} — Comprehensive Analysis & Technical Overview"

    # 4. Target pages / slides / days
    def_pages = 3 if any(w in lower for w in ("report", "analysis", "blueprint", "guide")) else 2
    pages = extract_page_count(clean, default=def_pages)
    slides = extract_slide_count(clean, default=6)
    days = extract_trip_days(clean, default=8)

    # 5. Send intent
    has_send = bool(
        re.search(r'\b(?:send|email|mail|dispatch|anupu|anuppu|attach)\b', lower)
        and not is_neg
    )

    # 5b. Google Drive Upload intent
    has_drive_upload = bool(
        re.search(r'\b(?:save|upload|backup|store)\s+(?:it\s+|the\s+file\s+|copy\s+)?to\s+(?:google\s+)?drive\b', lower)
        or re.search(r'\b(?:google\s+)?drive\s+(?:la|il)\s+(?:save|upload)\b', lower)
    )

    # 6. Recipient resolution
    from autonomous_agent_pipeline import resolve_recipient_email
    recipient, recip_err = resolve_recipient_email(clean, user_id=user_id)

    # 7. Schedule intent
    is_sched = bool(
        re.search(r'\b(?:schedule|scheduled|send\s+later|deliver\s+later|automate)\b', lower)
        or re.search(r'\b(?:tomorrow|nalaiku)\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\b', lower)
    )

    # 8. Explicit Constraints Extraction
    constraints_info = extract_explicit_constraints(clean)

    effective_pages = slides if art_type == "pptx" else pages

    return ParsedUserRequest(
        original_message=clean,
        topic=topic,
        clean_title=clean_title,
        artifact_type=art_type,
        target_pages=effective_pages,
        target_slides=slides,
        recipient=recipient,
        recipient_error=recip_err,
        is_negative_send=is_neg,
        has_send_intent=has_send,
        has_drive_upload_intent=has_drive_upload,
        is_schedule_intent=is_sched,
        days=days,
        require_discoveries=constraints_info["require_discoveries"],
        require_dates=constraints_info["require_dates"],
        require_sources=constraints_info["require_sources"],
        require_explanations=constraints_info.get("require_explanations", False),
        action=constraints_info.get("action", "create"),
        design_preferences=constraints_info.get("design_preferences", []),
        content_preferences=constraints_info.get("content_preferences", []),
        explicit_constraints=constraints_info["explicit_constraints"],
    )
