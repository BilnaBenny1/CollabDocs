from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Document, DocumentShare, User
from ..schemas import CollaboratorResponse, ShareCreate


router = APIRouter(prefix="/api/documents", tags=["sharing"])


def owned_document(db: Session, document_id: str, user: User) -> Document:
    document = db.get(Document, document_id)
    if document is None or document.owner_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


@router.get("/{document_id}/shares", response_model=list[CollaboratorResponse])
def list_collaborators(
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_document(db, document_id, user)
    shares = db.scalars(
        select(DocumentShare)
        .join(User)
        .where(DocumentShare.document_id == document_id)
        .order_by(User.name)
    ).all()
    return [
        CollaboratorResponse(
            id=share.id,
            user_id=share.user.id,
            name=share.user.name,
            email=share.user.email,
            permission=share.permission,
            created_at=share.created_at,
        )
        for share in shares
    ]


@router.post("/{document_id}/shares", response_model=CollaboratorResponse, status_code=status.HTTP_201_CREATED)
def add_collaborator(
    document_id: str,
    payload: ShareCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_document(db, document_id, user)
    collaborator = db.scalar(select(User).where(User.email == payload.email.lower()))
    if collaborator is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No registered user has that email")
    if collaborator.id == user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You already own this document")
    share = db.scalar(
        select(DocumentShare).where(
            DocumentShare.document_id == document_id,
            DocumentShare.user_id == collaborator.id,
        )
    )
    if share is None:
        share = DocumentShare(document_id=document_id, user_id=collaborator.id, permission=payload.permission)
        db.add(share)
    else:
        share.permission = payload.permission
    db.commit()
    db.refresh(share)
    return CollaboratorResponse(
        id=share.id,
        user_id=collaborator.id,
        name=collaborator.name,
        email=collaborator.email,
        permission=share.permission,
        created_at=share.created_at,
    )


@router.delete("/{document_id}/shares/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_collaborator(
    document_id: str,
    user_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_document(db, document_id, user)
    share = db.scalar(
        select(DocumentShare).where(
            DocumentShare.document_id == document_id,
            DocumentShare.user_id == user_id,
        )
    )
    if share is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Collaborator not found")
    db.delete(share)
    db.commit()
