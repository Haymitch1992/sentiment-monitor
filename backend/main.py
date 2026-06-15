from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import logging
import os

from .database import engine, Base, SessionLocal
from .config import settings
from .routers import accounts, articles, prompts, recipients, settings as settings_router, dashboard
from .services.scheduler import start_scheduler, stop_scheduler
from .models import WechatAccount, SystemConfig
from .services.rss_crawler import build_rss_url

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _get_rsshub_base(db) -> str:
    row = db.query(SystemConfig).filter(SystemConfig.key == "rsshub_base_url").first()
    return row.value if row and row.value else settings.RSSHUB_BASE_URL


def migrate_legacy_rss_urls():
    db = SessionLocal()
    try:
        rsshub_base = _get_rsshub_base(db)
        accounts = db.query(WechatAccount).all()
        updated = 0
        for account in accounts:
            new_url = build_rss_url(rsshub_base, account.wechat_id)
            if account.rss_url != new_url:
                account.rss_url = new_url
                updated += 1
        if updated:
            db.commit()
            logger.info(f"已迁移 {updated} 个公众号的 RSS 订阅地址")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("数据库表初始化完成")
    migrate_legacy_rss_urls()
    start_scheduler()
    yield
    stop_scheduler()
    logger.info("调度器已停止")


app = FastAPI(
    title="舆情监控系统",
    description="微信公众号舆情监控 API",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router, prefix="/api")
app.include_router(accounts.router, prefix="/api")
app.include_router(articles.router, prefix="/api")
app.include_router(prompts.router, prefix="/api")
app.include_router(recipients.router, prefix="/api")
app.include_router(settings_router.router, prefix="/api")

# 托管前端静态文件（生产环境）
static_dir = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.exists(static_dir):
    app.mount("/assets", StaticFiles(directory=os.path.join(static_dir, "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str):
        index = os.path.join(static_dir, "index.html")
        return FileResponse(index)
