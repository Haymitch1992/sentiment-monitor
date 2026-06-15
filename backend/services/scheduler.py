import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import WechatAccount, Article, PromptTemplate, EmailRecipient, NotificationLog, SystemConfig
from ..config import settings
from .rss_crawler import fetch_rss_feed, build_rss_url
from .llm_analyzer import LLMAnalyzer
from .email_sender import send_negative_alert

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")


def _get_config(db: Session, key: str, fallback: str = "") -> str:
    row = db.query(SystemConfig).filter(SystemConfig.key == key).first()
    return row.value if row and row.value else fallback


async def process_account(account_id: int):
    """抓取指定公众号的最新文章并进行情感分析"""
    db = SessionLocal()
    try:
        account = db.query(WechatAccount).filter(WechatAccount.id == account_id).first()
        if not account or not account.enabled:
            return

        rsshub_base = _get_config(db, "rsshub_base_url", settings.RSSHUB_BASE_URL)
        account.rss_url = build_rss_url(rsshub_base, account.wechat_id)

        logger.info(f"开始抓取公众号: {account.name} ({account.rss_url})")
        raw_articles = await fetch_rss_feed(account.rss_url)

        api_key = _get_config(db, "deepseek_api_key", settings.DEEPSEEK_API_KEY)
        model = _get_config(db, "deepseek_model", settings.DEEPSEEK_MODEL)
        base_url = _get_config(db, "deepseek_base_url", settings.DEEPSEEK_BASE_URL)

        if not api_key:
            logger.warning("DeepSeek API Key 未配置，跳过情感分析")
            return

        analyzer = LLMAnalyzer(api_key=api_key, base_url=base_url, model=model)

        prompt_row = db.query(PromptTemplate).filter(PromptTemplate.is_default == True).first()
        prompt_content = prompt_row.content if prompt_row else None

        new_count = 0
        for item in raw_articles:
            if not item["url"]:
                continue
            existing = db.query(Article).filter(Article.url == item["url"]).first()
            if existing:
                continue

            article = Article(
                account_id=account.id,
                title=item["title"],
                url=item["url"],
                summary=item["summary"],
                content=item["content"],
                published_at=item["published_at"],
                sentiment="pending",
            )
            db.add(article)
            db.flush()

            try:
                result = await analyzer.analyze(
                    title=item["title"],
                    content=item["content"] or item["summary"],
                    prompt_template=prompt_content,
                )
                article.sentiment = "negative" if result["is_negative"] else "positive"
                article.sentiment_reason = result["reason"]
                article.sentiment_score = result["score"]
                article.analyzed_at = datetime.utcnow()

                if result["is_negative"]:
                    await _send_notification(db, article, account)

            except Exception as e:
                article.sentiment = "error"
                article.sentiment_reason = str(e)[:200]
                logger.error(f"分析文章失败: {item['title']}, {e}")

            db.commit()
            new_count += 1

        account.last_fetched_at = datetime.utcnow()
        db.commit()
        logger.info(f"公众号 {account.name} 抓取完成，新文章: {new_count} 篇")

    except Exception as e:
        logger.error(f"处理公众号 {account_id} 异常: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()


async def _send_notification(db: Session, article: Article, account: WechatAccount):
    """发送负面文章邮件通知"""
    smtp_host = _get_config(db, "smtp_host", settings.SMTP_HOST)
    smtp_port = int(_get_config(db, "smtp_port", str(settings.SMTP_PORT)))
    smtp_user = _get_config(db, "smtp_user", settings.SMTP_USER)
    smtp_password = _get_config(db, "smtp_password", settings.SMTP_PASSWORD)
    smtp_use_ssl = _get_config(db, "smtp_use_ssl", str(settings.SMTP_USE_SSL)).lower() == "true"

    if not smtp_user or not smtp_password:
        logger.warning("SMTP 未配置，跳过邮件通知")
        return

    recipients = db.query(EmailRecipient).filter(EmailRecipient.enabled == True).all()
    if not recipients:
        logger.warning("没有启用的收件人，跳过邮件通知")
        return

    recipient_emails = [r.email for r in recipients]
    results = await send_negative_alert(
        smtp_host=smtp_host,
        smtp_port=smtp_port,
        smtp_user=smtp_user,
        smtp_password=smtp_password,
        use_ssl=smtp_use_ssl,
        recipients=recipient_emails,
        article_title=article.title,
        article_url=article.url,
        reason=article.sentiment_reason or "",
        score=article.sentiment_score or 0,
        account_name=account.name,
    )

    for r in results:
        log = NotificationLog(
            article_id=article.id,
            recipient_email=r["email"],
            status=r["status"],
            error_message=r["error"],
        )
        db.add(log)

    success_count = sum(1 for r in results if r["status"] == "success")
    if success_count > 0:
        article.notified = True
        article.notified_at = datetime.utcnow()


async def run_all_accounts():
    """轮询所有启用的公众号"""
    db = SessionLocal()
    try:
        accounts = db.query(WechatAccount).filter(WechatAccount.enabled == True).all()
        account_ids = [a.id for a in accounts]
    finally:
        db.close()

    for account_id in account_ids:
        await process_account(account_id)


def start_scheduler():
    interval = settings.DEFAULT_POLL_INTERVAL_MINUTES
    scheduler.add_job(
        run_all_accounts,
        trigger=IntervalTrigger(minutes=interval),
        id="poll_all_accounts",
        replace_existing=True,
        misfire_grace_time=60,
    )
    scheduler.start()
    logger.info(f"调度器已启动，轮询间隔: {interval} 分钟")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
