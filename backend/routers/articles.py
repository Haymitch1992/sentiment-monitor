from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc
from typing import List, Optional

from ..database import get_db
from ..models import Article, WechatAccount, PromptTemplate, SystemConfig
from ..schemas import ArticleOut, ArticleListOut
from ..config import settings
from ..services.llm_analyzer import LLMAnalyzer
from ..services.scheduler import _send_notification
from datetime import datetime

router = APIRouter(prefix="/articles", tags=["文章管理"])


@router.get("/", response_model=dict)
def list_articles(
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sentiment: Optional[str] = Query(None, description="情感过滤: positive/negative/pending/error"),
    account_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None, description="标题关键词搜索"),
):
    query = db.query(Article).options(joinedload(Article.account))

    if sentiment:
        query = query.filter(Article.sentiment == sentiment)
    if account_id:
        query = query.filter(Article.account_id == account_id)
    if search:
        query = query.filter(Article.title.contains(search))

    total = query.count()
    articles = query.order_by(desc(Article.fetched_at)).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for a in articles:
        items.append({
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

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/{article_id}", response_model=ArticleOut)
def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.query(Article).options(joinedload(Article.account)).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    return article


@router.post("/{article_id}/analyze")
async def reanalyze_article(article_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """手动重新分析指定文章"""
    article = db.query(Article).options(joinedload(Article.account)).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    api_key_row = db.query(SystemConfig).filter(SystemConfig.key == "deepseek_api_key").first()
    api_key = (api_key_row.value if api_key_row else None) or settings.DEEPSEEK_API_KEY
    if not api_key:
        raise HTTPException(status_code=400, detail="DeepSeek API Key 未配置")

    model_row = db.query(SystemConfig).filter(SystemConfig.key == "deepseek_model").first()
    model = (model_row.value if model_row else None) or settings.DEEPSEEK_MODEL

    base_url_row = db.query(SystemConfig).filter(SystemConfig.key == "deepseek_base_url").first()
    base_url = (base_url_row.value if base_url_row else None) or settings.DEEPSEEK_BASE_URL

    prompt_row = db.query(PromptTemplate).filter(PromptTemplate.is_default == True).first()
    prompt_content = prompt_row.content if prompt_row else None

    analyzer = LLMAnalyzer(api_key=api_key, base_url=base_url, model=model)
    result = await analyzer.analyze(
        title=article.title,
        content=article.content or article.summary or "",
        prompt_template=prompt_content,
    )

    article.sentiment = "negative" if result["is_negative"] else "positive"
    article.sentiment_reason = result["reason"]
    article.sentiment_score = result["score"]
    article.analyzed_at = datetime.utcnow()

    if result["is_negative"] and not article.notified:
        await _send_notification(db, article, article.account)

    db.commit()
    return {"sentiment": article.sentiment, "reason": article.sentiment_reason, "score": article.sentiment_score}
