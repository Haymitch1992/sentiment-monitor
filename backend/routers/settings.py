from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict

from ..database import get_db
from ..models import SystemConfig
from ..schemas import SystemConfigUpdate, SystemConfigOut
from ..config import settings
from ..services.scheduler import scheduler, run_all_accounts
from apscheduler.triggers.interval import IntervalTrigger

router = APIRouter(prefix="/settings", tags=["系统设置"])

CONFIG_KEYS = [
    "deepseek_api_key", "deepseek_model", "deepseek_base_url",
    "rsshub_base_url", "smtp_host", "smtp_port", "smtp_user",
    "smtp_password", "smtp_use_ssl", "default_poll_interval",
]


def _get_all_config(db: Session) -> Dict[str, str]:
    rows = db.query(SystemConfig).filter(SystemConfig.key.in_(CONFIG_KEYS)).all()
    return {r.key: r.value for r in rows}


def _set_config(db: Session, key: str, value: str):
    row = db.query(SystemConfig).filter(SystemConfig.key == key).first()
    if row:
        row.value = value
    else:
        db.add(SystemConfig(key=key, value=value))


@router.get("/", response_model=SystemConfigOut)
def get_settings(db: Session = Depends(get_db)):
    cfg = _get_all_config(db)
    return SystemConfigOut(
        deepseek_api_key=cfg.get("deepseek_api_key", settings.DEEPSEEK_API_KEY),
        deepseek_model=cfg.get("deepseek_model", settings.DEEPSEEK_MODEL),
        rsshub_base_url=cfg.get("rsshub_base_url", settings.RSSHUB_BASE_URL),
        smtp_host=cfg.get("smtp_host", settings.SMTP_HOST),
        smtp_port=int(cfg.get("smtp_port", str(settings.SMTP_PORT))),
        smtp_user=cfg.get("smtp_user", settings.SMTP_USER),
        smtp_password=cfg.get("smtp_password", settings.SMTP_PASSWORD),
        smtp_use_ssl=cfg.get("smtp_use_ssl", str(settings.SMTP_USE_SSL)).lower() == "true",
        default_poll_interval=int(cfg.get("default_poll_interval", str(settings.DEFAULT_POLL_INTERVAL_MINUTES))),
    )


@router.patch("/", response_model=SystemConfigOut)
def update_settings(payload: SystemConfigUpdate, db: Session = Depends(get_db)):
    mapping = {
        "deepseek_api_key": payload.deepseek_api_key,
        "deepseek_model": payload.deepseek_model,
        "rsshub_base_url": payload.rsshub_base_url,
        "smtp_host": payload.smtp_host,
        "smtp_port": str(payload.smtp_port) if payload.smtp_port is not None else None,
        "smtp_user": payload.smtp_user,
        "smtp_password": payload.smtp_password,
        "smtp_use_ssl": str(payload.smtp_use_ssl) if payload.smtp_use_ssl is not None else None,
        "default_poll_interval": str(payload.default_poll_interval) if payload.default_poll_interval is not None else None,
    }
    for key, value in mapping.items():
        if value is not None:
            _set_config(db, key, value)

    if payload.default_poll_interval and scheduler.running:
        scheduler.reschedule_job(
            "poll_all_accounts",
            trigger=IntervalTrigger(minutes=payload.default_poll_interval),
        )

    db.commit()
    return get_settings(db)


@router.post("/trigger-fetch")
async def trigger_all_fetch(background_tasks: BackgroundTasks):
    """手动触发全量抓取"""
    background_tasks.add_task(run_all_accounts)
    return {"message": "已触发全量抓取任务"}


@router.get("/scheduler/status")
def scheduler_status():
    jobs = []
    if scheduler.running:
        for job in scheduler.get_jobs():
            jobs.append({
                "id": job.id,
                "name": job.name,
                "next_run": str(job.next_run_time),
            })
    return {"running": scheduler.running, "jobs": jobs}
