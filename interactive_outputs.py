"""OMNIACT — Interactive AI-Generated Outputs Engine.

Provides safe, typed component schemas and server-side data computation:
- Editable tables with formula & sort support
- Interactive charts (bar, line, pie, area, metrics)
- Project timelines & milestone roadmaps
- Financial summaries with variance metrics
- Kanban task boards with status columns
- Research comparison matrices
- Direct export of structured outputs to XLSX and PDF formats

Strict Security: Zero arbitrary JavaScript eval or raw HTML execution.
All outputs are strictly validated against Pydantic typed schemas.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field, ValidationError

from ecosystem_documents import user_workspace
import ecosystem_documents
import office_excel

logger = logging.getLogger("omniact.interactive_outputs")

OutputType = Literal[
    "editable_table",
    "interactive_chart",
    "project_timeline",
    "financial_summary",
    "task_board",
    "research_comparison",
    "structured_card",
]


class EditableTableSchema(BaseModel):
    title: str
    headers: List[str]
    rows: List[List[Any]]
    summary: Optional[str] = None
    editable: bool = True
    exportable: bool = True


class InteractiveChartSchema(BaseModel):
    title: str
    chart_type: Literal["bar", "line", "pie", "area", "column"]
    labels: List[str]
    datasets: List[Dict[str, Any]]  # [{"label": "Q1", "data": [10, 20], "color": "#2563eb"}]
    units: Optional[str] = ""
    summary: Optional[str] = None


class TimelineStage(BaseModel):
    title: str
    date: str
    status: Literal["completed", "in_progress", "pending", "blocked"]
    description: Optional[str] = ""
    assignee: Optional[str] = None


class ProjectTimelineSchema(BaseModel):
    title: str
    stages: List[TimelineStage]
    current_stage: Optional[str] = None


class FinancialMetric(BaseModel):
    name: str
    value: Union[float, int, str]
    target: Optional[Union[float, int, str]] = None
    variance_pct: Optional[float] = None
    trend: Optional[Literal["up", "down", "neutral"]] = "neutral"


class FinancialSummarySchema(BaseModel):
    title: str
    currency: str = "$"
    period: str = "Quarterly"
    metrics: List[FinancialMetric]
    breakdown: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None


class TaskCard(BaseModel):
    id: str
    title: str
    status: Literal["todo", "in_progress", "review", "done"]
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    assignee: Optional[str] = None
    due_date: Optional[str] = None


class TaskBoardSchema(BaseModel):
    title: str
    cards: List[TaskCard]


class ResearchComparisonSchema(BaseModel):
    title: str
    dimensions: List[str]
    items: List[Dict[str, Any]]  # [{"name": "React", "dimensions": {"perf": "high", "bundle": "small"}}]
    verdict: Optional[str] = None


class StructuredCardSchema(BaseModel):
    title: str
    badge: Optional[str] = None
    fields: Dict[str, Any]
    actions: Optional[List[Dict[str, str]]] = None


class InteractiveOutputPayload(BaseModel):
    output_type: OutputType
    data: Dict[str, Any]
    source_reference: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def validate_interactive_output(output_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate data against typed component schemas."""
    try:
        if output_type == "editable_table":
            model = EditableTableSchema(**data)
        elif output_type == "interactive_chart":
            model = InteractiveChartSchema(**data)
        elif output_type == "project_timeline":
            model = ProjectTimelineSchema(**data)
        elif output_type == "financial_summary":
            model = FinancialSummarySchema(**data)
        elif output_type == "task_board":
            model = TaskBoardSchema(**data)
        elif output_type == "research_comparison":
            model = ResearchComparisonSchema(**data)
        elif output_type == "structured_card":
            model = StructuredCardSchema(**data)
        else:
            return {"ok": False, "error": f"Unknown output_type '{output_type}'."}

        return {"ok": True, "validated_data": model.model_dump(), "output_type": output_type}
    except ValidationError as err:
        return {"ok": False, "error": f"Schema validation failed: {str(err)}", "details": err.errors()}


def export_interactive_output_to_xlsx(
    user_id: str,
    output_type: str,
    data: Dict[str, Any],
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Export table or financial metrics to a verified Excel spreadsheet."""
    val = validate_interactive_output(output_type, data)
    if not val["ok"]:
        return val

    safe_name = filename or f"{output_type}_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    if not safe_name.endswith(".xlsx"):
        safe_name += ".xlsx"

    headers: List[str] = []
    rows: List[List[Any]] = []
    title = data.get("title", "Exported Output")

    if output_type == "editable_table":
        headers = data.get("headers", [])
        rows = data.get("rows", [])
    elif output_type == "financial_summary":
        headers = ["Metric", f"Value ({data.get('currency', '$')})", "Target", "Variance %", "Trend"]
        for m in data.get("metrics", []):
            rows.append([m.get("name"), m.get("value"), m.get("target") or "-", f"{m.get('variance_pct', 0)}%", m.get("trend")])
    elif output_type == "task_board":
        headers = ["ID", "Title", "Status", "Priority", "Assignee", "Due Date"]
        for c in data.get("cards", []):
            rows.append([c.get("id"), c.get("title"), c.get("status"), c.get("priority"), c.get("assignee") or "-", c.get("due_date") or "-"])
    else:
        headers = ["Key", "Value"]
        for k, v in data.items():
            if not isinstance(v, (dict, list)):
                rows.append([str(k), str(v)])

    res = office_excel.create_spreadsheet(
        user_id=user_id,
        title=title,
        sheets=[{"name": "Sheet1", "headers": headers, "rows": rows}],
        output_filename=safe_name,
    )
    if "path" in res:
        res["file_path"] = res["path"]
    return res


def export_interactive_output_to_pdf(
    user_id: str,
    output_type: str,
    data: Dict[str, Any],
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Export structured output to a publication-grade PDF document."""
    val = validate_interactive_output(output_type, data)
    if not val["ok"]:
        return val

    safe_name = filename or f"{output_type}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    if not safe_name.endswith(".pdf"):
        safe_name += ".pdf"

    title = data.get("title", "Interactive Output Report")
    sections = [
        {"heading": "Executive Summary", "content": data.get("summary") or f"Interactive report generated from {output_type.replace('_', ' ').title()}."},
    ]

    if output_type in ("editable_table", "financial_summary", "task_board"):
        content_lines = []
        if output_type == "editable_table":
            headers = data.get("headers", [])
            content_lines.append(" | ".join(headers))
            content_lines.append("-" * 40)
            for r in data.get("rows", [])[:25]:
                content_lines.append(" | ".join(str(cell) for cell in r))
        elif output_type == "financial_summary":
            for m in data.get("metrics", []):
                content_lines.append(f"• {m.get('name')}: {data.get('currency', '$')}{m.get('value')} (Target: {m.get('target') or 'N/A'}, Variance: {m.get('variance_pct', 0)}%)")
        elif output_type == "task_board":
            for c in data.get("cards", []):
                content_lines.append(f"[{c.get('status').upper()}] {c.get('title')} ({c.get('priority')} priority, {c.get('assignee') or 'Unassigned'})")
        sections.append({"heading": "Structured Data", "content": "\n".join(content_lines)})

    md_lines = [f"# {title}", ""]
    for s in sections:
        md_lines.append(f"## {s['heading']}")
        md_lines.append(s["content"])
        md_lines.append("")
    markdown_content = "\n".join(md_lines)

    res = ecosystem_documents.create_doc(
        user_id=user_id,
        path=safe_name,
        content=markdown_content,
        overwrite=True,
    )
    if res.get("ok"):
        base_dir = ecosystem_documents.user_workspace(user_id)
        full_path = (base_dir / res["path"]).resolve()
        res["file_path"] = str(full_path)
    return res
