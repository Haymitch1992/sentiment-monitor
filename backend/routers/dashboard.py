from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from ..database import get_db
from ..models import WechatAccount, Article, NotificationLog
from ..schemas import DashboardStats

router = APIRouter(prefix="/dashboard", tags=["仪表盘"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    total_accounts = db.query(WechatAccount).count()
    enabled_accounts = db.query(WechatAccount).filter(WechatAccount.enabled == True).count()

    today_fetched = db.query(Article).filter(Article.fetched_at >= today_start).count()
    today_negative = db.query(Article).filter(
        Article.fetched_at >= today_start,
        Article.sentiment == "negative"
    ).count()
    today_notified = db.query(Article).filter(
        Article.notified_at >= today_start,
        Article.notified == True
    ).count()

    total_articles = db.query(Article).count()
    total_negative = db.query(Article).filter(Article.sentiment == "negative").count()

    recent_negative_rows = (
        db.query(Article)
        .join(WechatAccount, Article.account_id == WechatAccount.id)
        .filter(Article.sentiment == "negative")
        .order_by(Article.fetched_at.desc())
        .limit(5)
        .all()
    )

    recent_negative = []
    for a in recent_negative_rows:
        recent_negative.append({
            "id": a.id,
            "account_id": a.account_id,
            "title": a.title,
            "url": a.url,
            "published_at": a.published_at,
            "fetched_at": a.fetched_at,
            "sentiment": a.sentiment,
            "sentiment_score": a.sentiment_score,
            "notified": a.notified,
            "account_name": a.account.name if a.account else None,
        })

    return DashboardStats(
        total_accounts=total_accounts,
        enabled_accounts=enabled_accounts,
        today_fetched=today_fetched,
        today_negative=today_negative,
        today_notified=today_notified,
        total_articles=total_articles,
        total_negative=total_negative,
        recent_negative=recent_negative,
    )


@router.get("/trend")
def get_trend(db: Session = Depends(get_db), days: int = 7):
    """获取最近N天的文章抓取和负面文章趋势数据"""
    result = []
    for i in range(days - 1, -1, -1):
        day_start = (datetime.utcnow() - timedelta(days=i)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)
        total = db.query(Article).filter(
            Article.fetched_at >= day_start,
            Article.fetched_at < day_end,
        ).count()
        negative = db.query(Article).filter(
            Article.fetched_at >= day_start,
            Article.fetched_at < day_end,
            Article.sentiment == "negative",
        ).count()
        result.append({
            "date": day_start.strftime("%m-%d"),
            "total": total,
            "negative": negative,
        })
    return result
