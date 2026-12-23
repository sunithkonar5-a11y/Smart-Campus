"""Official documents API routes (PDF, DOCX, XLSX)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db
from backend.dependencies import get_current_user, require_roles
from backend.models.document import Document
from backend.models.user import User, UserRole
from backend.schemas.document import DocumentOut
from backend.services.document_service import serialize_document
from backend.utils.file_validator import delete_upload_file, resolve_upload_path, save_validated_upload
from backend.utils.response_helpers import paginated_response

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.get("")
def list_documents(
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = db.query(Document)
    if category and category != "All":
        query = query.filter(Document.category == category)
    if search:
        pat = f"%{search.strip()}%"
        query = query.filter(Document.title.ilike(pat) | Document.file_name.ilike(pat))
    total = query.count()
    items = (
        query.order_by(desc(Document.uploaded_at))
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return paginated_response([serialize_document(d) for d in items], total, page, limit)


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    title: str = Form(...),
    category: str = Form("Official"),
    description: Optional[str] = Form(None),
    department_id: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    clean_name, rel_path, file_type, size_bytes = await save_validated_upload(
        file, "documents", allowed_extensions=settings.ALLOWED_DOCUMENT_EXTENSIONS
    )
    dept_id = int(department_id) if department_id and department_id.strip().isdigit() else None
    doc = Document(
        title=title.strip(),
        description=description.strip() if description else None,
        category=category.strip() or "Official",
        file_name=clean_name,
        stored_path=rel_path,
        file_type=file_type,
        file_size_bytes=size_bytes,
        uploaded_by_id=admin.id,
        department_id=dept_id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return serialize_document(doc)


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document_metadata(
    doc_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    return serialize_document(doc)


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    path = resolve_upload_path(doc.stored_path)
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored document file not found.")
    return FileResponse(path, filename=doc.file_name)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles([UserRole.ADMIN])),
):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    delete_upload_file(doc.stored_path)
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully."}
