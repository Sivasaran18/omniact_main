"""
dynamic_email_composer.py - Dynamic Contextual Email Generator for OMNIACT

Features:
1. Generates highly contextual email subjects directly from the generated deliverable and topic.
   No static "Strategic Report & Architecture" or single-letter subjects.
2. Composes professional, structured email bodies that cite the actual sections and highlights
   from the generated deliverable.
3. Signs every email with the authenticated user's identity: Jeevesh Sankar M (mjeeveshsankar@gmail.com).
4. Includes pre-send email validation to guarantee topic fidelity and prevent placeholder leakage.
"""

import re
from typing import Dict, Any, List, Optional, Tuple


DEFAULT_SENDER_NAME = "Jeevesh Sankar M"
DEFAULT_SENDER_EMAIL = "mjeeveshsankar@gmail.com"


def compose_contextual_email(
    to_email: str,
    topic: str,
    doc_title: str,
    page_count: int,
    filename: str,
    highlights: Optional[List[str]] = None,
    summary: Optional[str] = None,
    sender_name: str = DEFAULT_SENDER_NAME,
    sender_email: str = DEFAULT_SENDER_EMAIL,
    instructions: Optional[str] = None,
    format_type: str = "pdf",
) -> Dict[str, str]:
    """
    Composes a tailored, professional email with subject and body matching the specific deliverable.
    Supports PDF, PPTX, XLSX, and DOCX.
    """
    clean_topic = topic.strip()
    if clean_topic.lower() == "a" or len(clean_topic) <= 1:
        clean_topic = "Document"
    else:
        clean_topic = clean_topic[0].upper() + clean_topic[1:]

    fmt = (format_type or "pdf").lower()
    if fmt == "pptx" or filename.endswith(".pptx"):
        format_label = "PowerPoint Presentation"
        ext_label = "PPTX"
        unit_str = f"{page_count}-Slide " if page_count and page_count > 1 else ""
    elif fmt == "xlsx" or filename.endswith(".xlsx"):
        format_label = "Excel Workbook"
        ext_label = "XLSX"
        unit_str = ""
    elif fmt == "docx" or filename.endswith(".docx"):
        format_label = "Word Document"
        ext_label = "DOCX"
        unit_str = f"{page_count}-Page " if page_count and page_count > 1 else ""
    else:
        format_label = "PDF Document"
        ext_label = "PDF"
        unit_str = f"{page_count}-Page " if page_count and page_count > 1 else ""

    # Dynamic subject
    if "omniact" in doc_title.lower() or "omniact" in clean_topic.lower():
        subject = f"OMNIACT Autonomous Agentic AI Workspace — {unit_str or '2-Page '}Executive Overview"
    elif "itinerary" in doc_title.lower():
        subject = f"{doc_title} — {ext_label} Itinerary Enclosed"
    elif "resume" in doc_title.lower():
        subject = f"Resume — {sender_name}"
    else:
        subject = f"{doc_title} — {unit_str}{ext_label} Enclosed"
    
    # Recipient greeting
    recipient_name = to_email.split("@")[0].replace(".", " ").title()
    
    # Build highlights section if available
    highlights_bullet_text = ""
    if highlights and len(highlights) > 0:
        bullets = "\n".join([f"• {h}" for h in highlights[:4]])
        highlights_bullet_text = f"\nKey Highlights Included in Deliverable:\n{bullets}\n"
    elif summary:
        highlights_bullet_text = f"\nExecutive Summary:\n{summary}\n"

    body = f"""Dear {recipient_name},

Please find attached the requested {unit_str.lower()}{format_label.lower()} titled "{doc_title}", detailing {clean_topic.lower()}.

{highlights_bullet_text}
The file has been formatted and compiled as an authentic deliverable ({filename}). Please review the attached {ext_label} at your convenience, and feel free to reach out if any additional deep-dives or adjustments are required.

Best regards,

{sender_name}
OMNIACT Autonomous Agent Platform
{sender_email}
"""

    return {
        "to": to_email,
        "subject": subject,
        "body": body,
        "sender_name": sender_name,
        "sender_email": sender_email,
        "attachment_filename": filename,
        "topic": clean_topic
    }


def validate_composed_email(email_payload: Dict[str, str], expected_topic: str) -> Tuple[bool, Optional[str]]:
    """
    Validates that the composed email:
    1. Contains the expected topic words in subject or body.
    2. Does not contain unsubstituted template variables (e.g. {topic}, {clean_topic}).
    3. Has valid recipient address.
    4. Has the authentic sender signature.
    """
    subject = email_payload.get("subject", "")
    body = email_payload.get("body", "")
    to_email = email_payload.get("to", "")
    
    if not to_email or "@" not in to_email:
        return False, f"Invalid recipient email: {to_email}"
        
    # Check for placeholder leak
    if re.search(r'\{[a-zA-Z_]+\}', subject) or re.search(r'\{[a-zA-Z_]+\}', body):
        return False, "Unsubstituted template variables detected in email subject or body"
        
    # Check for topic mention
    stopwords = {
        "a", "an", "the", "on", "of", "in", "for", "with", "about", "regarding", "topic",
        "pdf", "report", "presentation", "powerpoint", "ppt", "pptx", "slide", "slides",
        "excel", "spreadsheet", "workbook", "xlsx", "word", "document", "docx", "sheet",
    }
    topic_words = [w for w in re.findall(r'[a-zA-Z0-9]+', expected_topic.lower()) if w not in stopwords and len(w) > 2]
    
    full_text = (subject + " " + body).lower()
    found_topic_word = any(w in full_text for w in topic_words)
    if not found_topic_word and len(topic_words) > 0:
        return False, f"Composed email does not mention the requested topic '{expected_topic}'"
        
    # Check signature
    if DEFAULT_SENDER_NAME.lower() not in body.lower():
        return False, f"Email body missing sender signature '{DEFAULT_SENDER_NAME}'"
        
    return True, None
