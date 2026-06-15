from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import WechatAccount, SystemConfig
from ..schemas import WechatAccountCreate, WechatAccountUpdate, WechatAccountOut
from ..config import settings
from ..services.rss_crawler import build_rss_url
from ..services.scheduler import process_account

router = APIRouter(prefix="/accounts", tags=["公众号管理"])


def _get_rsshub_base(db: Session) -> str:
    row = db.query(SystemConfig).filter(SystemConfig.key == "rsshub_base_url").first()
    return row.value if row and row.value else settings.RSSHUB_BASE_URL


def _sync_rss_url(account: WechatAccount, rsshub_base: str) -> bool:
    """将旧版订阅地址迁移为当前 RSSHub 支持的格式"""
    new_url = build_rss_url(rsshub_base, account.wechat_id)
    if account.rss_url != new_url:
        account.rss_url = new_url
        return True
    return False


@router.get("/", response_model=List[WechatAccountOut])
def list_accounts(db: Session = Depends(get_db)):
    rsshub_base = _get_rsshub_base(db)
    accounts = db.query(WechatAccount).order_by(WechatAccount.created_at.desc()).all()
    changed = any(_sync_rss_url(account, rsshub_base) for account in accounts)
    if changed:
        db.commit()
    return accounts


@router.post("/", response_model=WechatAccountOut)
def create_account(payload: WechatAccountCreate, db: Session = Depends(get_db)):
    existing = db.query(WechatAccount).filter(WechatAccount.wechat_id == payload.wechat_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="该公众号已存在")
    rsshub_base = _get_rsshub_base(db)
    rss_url = build_rss_url(rsshub_base, payload.wechat_id)
    account = WechatAccount(
        name=payload.name,
        wechat_id=payload.wechat_id,
        rss_url=rss_url,
        enabled=payload.enabled,
        poll_interval=payload.poll_interval,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@router.get("/{account_id}", response_model=WechatAccountOut)
def get_account(account_id: int, db: Session = Depends(get_db)):
    account = db.query(WechatAccount).filter(WechatAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="公众号不存在")
    return account


@router.patch("/{account_id}", response_model=WechatAccountOut)
def update_account(account_id: int, payload: WechatAccountUpdate, db: Session = Depends(get_db)):
    account = db.query(WechatAccount).filter(WechatAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="公众号不存在")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return account


@router.delete("/{account_id}")
def delete_account(account_id: int, db: Session = Depends(get_db)):
    account = db.query(WechatAccount).filter(WechatAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="公众号不存在")
    db.delete(account)
    db.commit()
    return {"message": "删除成功"}


@router.post("/{account_id}/fetch")
async def trigger_fetch(account_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """手动触发指定公众号的抓取任务"""
    account = db.query(WechatAccount).filter(WechatAccount.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="公众号不存在")
    background_tasks.add_task(process_account, account_id)
    return {"message": f"已触发公众号 [{account.name}] 的抓取任务"}
