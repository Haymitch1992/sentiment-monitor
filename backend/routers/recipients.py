from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import EmailRecipient
from ..schemas import EmailRecipientCreate, EmailRecipientUpdate, EmailRecipientOut

router = APIRouter(prefix="/recipients", tags=["收件人管理"])


@router.get("/", response_model=List[EmailRecipientOut])
def list_recipients(db: Session = Depends(get_db)):
    return db.query(EmailRecipient).order_by(EmailRecipient.created_at.desc()).all()


@router.post("/", response_model=EmailRecipientOut)
def create_recipient(payload: EmailRecipientCreate, db: Session = Depends(get_db)):
    existing = db.query(EmailRecipient).filter(EmailRecipient.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="该邮箱已存在")
    recipient = EmailRecipient(**payload.model_dump())
    db.add(recipient)
    db.commit()
    db.refresh(recipient)
    return recipient


@router.patch("/{recipient_id}", response_model=EmailRecipientOut)
def update_recipient(recipient_id: int, payload: EmailRecipientUpdate, db: Session = Depends(get_db)):
    recipient = db.query(EmailRecipient).filter(EmailRecipient.id == recipient_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="收件人不存在")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(recipient, field, value)
    db.commit()
    db.refresh(recipient)
    return recipient


@router.delete("/{recipient_id}")
def delete_recipient(recipient_id: int, db: Session = Depends(get_db)):
    recipient = db.query(EmailRecipient).filter(EmailRecipient.id == recipient_id).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="收件人不存在")
    db.delete(recipient)
    db.commit()
    return {"message": "删除成功"}
