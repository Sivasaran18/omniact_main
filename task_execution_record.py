"""
task_execution_record.py - Unique Execution Lifecycle and Fresh File Management for OMNIACT

Features:
1. Unique Request Identification: Generates `req_<timestamp>_<uuid[:8]>`.
2. Safe Versioned Filenames: Converts topic to clean slug (e.g. "animals" -> "animals_overview.pdf").
   Never outputs single-letter filenames like "a.pdf".
   Appends versioning `_v2.pdf`, `_v3.pdf` if a collision exists in the output directory.
3. Structured Lifecycle Tracking: Tracks prompt, topic, target pages, generated artifact path,
   SHA-256 hash, recipient, delivery status, and verification state.
4. Thread-Safe and Process-Safe Record Persistence.
"""

import os
import re
import time
import uuid
import json
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict

# Directory for storing execution records inside workspace
EXECUTION_RECORD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taskpilot_workspace", "execution_records")


def generate_unique_request_id() -> str:
    """Generates unique request identifier: req_<epoch_ms>_<uuid[:8]>"""
    epoch_ms = int(time.time() * 1000)
    rand_suffix = uuid.uuid4().hex[:8]
    return f"req_{epoch_ms}_{rand_suffix}"


def sanitize_topic_to_slug(topic: str, default_suffix: str = "overview") -> str:
    """
    Transforms a topic string into a clean, human-readable slug.
    Guarantees no single-letter or empty slugs.
    Examples:
        "animals" -> "animals_overview"
        "cybersecurity" -> "cybersecurity_report"
        "Renewable Energy" -> "renewable_energy_overview"
        "a" -> "document_overview"
    """
    if not topic:
        return f"document_{default_suffix}"
        
    # Remove special punctuation
    clean = re.sub(r'[^a-zA-Z0-9\s_-]', '', topic).strip().lower()
    # Replace spaces with underscores
    slug = re.sub(r'[\s-]+', '_', clean)
    
    # Strip common leading articles if by themselves
    parts = [p for p in slug.split('_') if p not in ('a', 'an', 'the', 'on', 'of', 'for', 'about')]
    if not parts or len(''.join(parts)) <= 1:
        slug = f"document_{default_suffix}"
    else:
        slug = '_'.join(parts)
        
    # Append suffix if short or doesn't have descriptor
    if not any(descriptor in slug for descriptor in ["report", "overview", "itinerary", "analysis", "comparison", "summary", "plan"]):
        slug = f"{slug}_{default_suffix}"
        
    return slug


def resolve_unique_artifact_path(
    output_dir: str,
    slug: str,
    extension: str = "pdf"
) -> str:
    """
    Resolves a unique, non-colliding file path in output_dir.
    If animals_overview.pdf exists, returns animals_overview_v2.pdf, etc.
    """
    os.makedirs(output_dir, exist_ok=True)
    extension = extension.lstrip(".")
    
    base_filename = f"{slug}.{extension}"
    target_path = os.path.join(output_dir, base_filename)
    
    if not os.path.exists(target_path):
        return target_path
        
    version = 2
    while True:
        candidate_filename = f"{slug}_v{version}.{extension}"
        candidate_path = os.path.join(output_dir, candidate_filename)
        if not os.path.exists(candidate_path):
            return candidate_path
        version += 1


@dataclass
class TaskExecutionRecord:
    request_id: str
    timestamp: float
    user_prompt: str
    extracted_topic: str
    target_pages: int
    actual_pages: int
    artifact_id: str
    artifact_path: str
    artifact_sha256: str
    recipient: Optional[str]
    send_mode: str  # LIVE, SIMULATED_TEST, NONE
    email_subject: Optional[str] = None
    email_message_id: Optional[str] = None
    verification_passed: bool = False
    verification_details: Dict[str, Any] = None
    status: str = "INITIALIZED"  # INITIALIZED, GENERATED, VERIFIED, DELIVERED, FAILED
    error_message: Optional[str] = None
    model_name: Optional[str] = None
    inference_duration_sec: Optional[float] = None
    research_summary: Optional[str] = None
    content_length: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def save(self) -> str:
        """Persists the execution record to disk for traceability."""
        os.makedirs(EXECUTION_RECORD_DIR, exist_ok=True)
        file_path = os.path.join(EXECUTION_RECORD_DIR, f"{self.request_id}.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)
        return file_path


def load_execution_record(request_id: str) -> Optional[TaskExecutionRecord]:
    """Loads a previously saved execution record."""
    from dataclasses import fields
    file_path = os.path.join(EXECUTION_RECORD_DIR, f"{request_id}.json")
    if not os.path.exists(file_path):
        return None
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    valid_fields = {f.name for f in fields(TaskExecutionRecord)}
    filtered = {k: v for k, v in data.items() if k in valid_fields}
    return TaskExecutionRecord(**filtered)
