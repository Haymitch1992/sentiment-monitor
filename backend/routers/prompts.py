from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import PromptTemplate
from ..schemas import PromptTemplateCreate, PromptTemplateUpdate, PromptTemplateOut

router = APIRouter(prefix="/prompts", tags=["提示词管理"])


@router.get("/", response_model=List[PromptTemplateOut])
def list_prompts(db: Session = Depends(get_db)):
    return db.query(PromptTemplate).order_by(PromptTemplate.created_at.desc()).all()


@router.post("/", response_model=PromptTemplateOut)
def create_prompt(payload: PromptTemplateCreate, db: Session = Depends(get_db)):
    if payload.is_default:
        db.query(PromptTemplate).update({"is_default": False})
    prompt = PromptTemplate(**payload.model_dump())
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


@router.get("/{prompt_id}", response_model=PromptTemplateOut)
def get_prompt(prompt_id: int, db: Session = Depends(get_db)):
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")
    return prompt


@router.patch("/{prompt_id}", response_model=PromptTemplateOut)
def update_prompt(prompt_id: int, payload: PromptTemplateUpdate, db: Session = Depends(get_db)):
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")
    if payload.is_default:
        db.query(PromptTemplate).filter(PromptTemplate.id != prompt_id).update({"is_default": False})
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(prompt, field, value)
    db.commit()
    db.refresh(prompt)
    return prompt


@router.delete("/{prompt_id}")
def delete_prompt(prompt_id: int, db: Session = Depends(get_db)):
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")
    db.delete(prompt)
    db.commit()
    return {"message": "删除成功"}


@router.post("/{prompt_id}/set-default", response_model=PromptTemplateOut)
def set_default_prompt(prompt_id: int, db: Session = Depends(get_db)):
    prompt = db.query(PromptTemplate).filter(PromptTemplate.id == prompt_id).first()
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")
    db.query(PromptTemplate).update({"is_default": False})
    prompt.is_default = True
    db.commit()
    db.refresh(prompt)
    return prompt
