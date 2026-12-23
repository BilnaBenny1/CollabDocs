from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from docx import Document as WordDocument
from docx.opc.exceptions import PackageNotFoundError
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pypdf import PdfReader
from pypdf.errors import PdfReadError, PdfStreamError
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Document, DocumentShare, User
from ..schemas import DocumentCreate, DocumentResponse, DocumentUpdate


router = APIRouter(prefix="/api/documents", tags=["documents"])
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_DOCX_EXPANDED_BYTES = 20 * 1024 * 1024
EMPTY_CONTENT = {"type": "doc", "content": [{"type": "paragraph"}]}
SUPPORTED_UPLOADS = {".txt", ".md", ".docx", ".pdf"}


def text_to_tiptap_content(text: str) -> dict:
    paragraphs = [
        {"type": "paragraph", "content": [{"type": "text", "text": line}]} if line else {"type": "paragraph"}
        for line in text.splitlines()
    ]
    return {"type": "doc", "content": paragraphs or EMPTY_CONTENT["content"]}


def extract_docx_text(raw_content: bytes) -> str:
    try:
        with ZipFile(BytesIO(raw_content)) as archive:
            members = archive.infolist()
            if sum(member.file_size for member in members) > MAX_DOCX_EXPANDED_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Expanded Word document content must be 20 MB or smaller",
                )
            if "word/document.xml" not in archive.namelist():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="The uploaded file is not a valid Word document",
                )
        document = WordDocument(BytesIO(raw_content))
    except (BadZipFile, PackageNotFoundError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The uploaded file is not a valid Word document",
        ) from None

    text_parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            text_parts.append("\t".join(cell.text for cell in row.cells))
    return "\n".join(text_parts)


def extract_pdf_text(raw_content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(raw_content))
        if reader.is_encrypted:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Password-protected PDFs are not supported",
            )
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except (PdfReadError, PdfStreamError, ValueError, OSError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The uploaded file is not a readable PDF",
        ) from None


def serialize_document(document: Document, permission: str) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        title=document.title,
        content=document.content,
        owner_id=document.owner_id,
        owner_name=document.owner.name,
        owner_email=document.owner.email,
        permission=permission,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


def accessible_document(db: Session, document_id: str, user: User) -> tuple[Document, str]:
    document = db.scalar(
        select(Document)
        .options(joinedload(Document.owner))
        .where(Document.id == document_id)
    )
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if document.owner_id == user.id:
        return document, "owner"
    share = db.scalar(
        select(DocumentShare).where(
            DocumentShare.document_id == document_id,
            DocumentShare.user_id == user.id,
        )
    )
    if share is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document, share.permission


@router.get("", response_model=list[DocumentResponse])
def list_owned_documents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    documents = db.scalars(
        select(Document).options(joinedload(Document.owner))
        .where(Document.owner_id == user.id)
        .order_by(Document.updated_at.desc())
    ).unique().all()
    return [serialize_document(document, "owner") for document in documents]


@router.get("/shared", response_model=list[DocumentResponse])
def list_shared_documents(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    documents = db.scalars(
        select(Document)
        .join(DocumentShare)
        .options(joinedload(Document.owner), joinedload(Document.shares))
        .where(DocumentShare.user_id == user.id)
        .order_by(Document.updated_at.desc())
    ).unique().all()
    permissions = {
        share.document_id: share.permission
        for document in documents
        for share in document.shares
        if share.user_id == user.id
    }
    return [serialize_document(document, permissions[document.id]) for document in documents]


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
def create_document(
    payload: DocumentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = Document(title=payload.title, content=payload.content, owner_id=user.id)
    db.add(document)
    db.commit()
    db.refresh(document)
    document.owner = user
    return serialize_document(document, "owner")


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in SUPPORTED_UPLOADS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only .txt, .md, .docx, and .pdf files are supported",
        )
    raw_content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File must be 2 MB or smaller")
    if suffix in {".txt", ".md"}:
        try:
            text = raw_content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="File must contain UTF-8 text",
            ) from None
    elif suffix == ".docx":
        text = extract_docx_text(raw_content)
    else:
        text = extract_pdf_text(raw_content)
        if not text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No selectable text was found in the PDF; scanned/image-only PDFs are not supported",
            )
    document = Document(
        title=Path(file.filename or "Imported Document").stem[:200] or "Imported Document",
        content=text_to_tiptap_content(text),
        owner_id=user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    document.owner = user
    return serialize_document(document, "owner")


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document, permission = accessible_document(db, document_id, user)
    return serialize_document(document, permission)


@router.patch("/{document_id}", response_model=DocumentResponse)
def update_document(
    document_id: str,
    payload: DocumentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document, permission = accessible_document(db, document_id, user)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Provide a title or content to update")
    if any(value is None for value in changes.values()):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Updated fields cannot be null")
    if "title" in changes and permission != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the owner can rename this document")
    if "content" in changes and permission == "viewer":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Viewer access cannot edit document content")
    for field, value in changes.items():
        setattr(document, field, value)
    db.commit()
    db.refresh(document)
    return serialize_document(document, permission)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    document = db.get(Document, document_id)
    if document is None or document.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    db.delete(document)
    db.commit()
