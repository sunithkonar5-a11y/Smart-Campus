"""Official document management service."""
from __future__ import annotations

from typing import Any, Dict

from backend.models.document import Document


def serialize_document(doc: Document) -> Dict[str, Any]:
    return {
        "id": doc.id,
        "title": doc.title,
        "description": doc.description,
        "category": doc.category,
        "file_name": doc.file_name,
        "file_type": doc.file_type,
        "file_size_bytes": doc.file_size_bytes,
        "uploaded_by_id": doc.uploaded_by_id,
        "uploaded_by_name": doc.uploaded_by.full_name if doc.uploaded_by else "Administrator",
        "department_id": doc.department_id,
        "department_name": doc.department.name if doc.department else "All Departments",
        "uploaded_at": doc.uploaded_at,
    }
