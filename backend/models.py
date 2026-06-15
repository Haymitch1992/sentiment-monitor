from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


def utcnow():
    return datetime.utcnow()


class WechatAccount(Base):
    __tablename__ = "wechat_accounts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="公众号名称")
    wechat_id = Column(String(200), unique=True, nullable=False, comment="微信公众号ID/biz")
    rss_url = Column(String(500), nullable=False, comment="RSSHub 订阅地址")
    enabled = Column(Boolean, default=True, comment="是否启用监控")
    poll_interval = Column(Integer, default=30, comment="轮询间隔（分钟）")
    last_fetched_at = Column(DateTime, nullable=True, comment="上次抓取时间")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    articles = relationship("Article", back_populates="account", cascade="all, delete-orphan")


class Article(Base):
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("wechat_accounts.id"), nullable=False)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), unique=True, nullable=False)
    summary = Column(Text, nullable=True, comment="文章摘要")
    content = Column(Text, nullable=True, comment="文章正文")
    published_at = Column(DateTime, nullable=True, comment="发布时间")
    fetched_at = Column(DateTime, default=utcnow, comment="抓取时间")

    sentiment = Column(String(20), default="pending", comment="情感：pending/positive/negative/error")
    sentiment_reason = Column(Text, nullable=True, comment="情感分析原因")
    sentiment_score = Column(Float, nullable=True, comment="负面程度评分 0-10")
    analyzed_at = Column(DateTime, nullable=True, comment="分析时间")

    notified = Column(Boolean, default=False, comment="是否已发送邮件通知")
    notified_at = Column(DateTime, nullable=True, comment="通知时间")

    account = relationship("WechatAccount", back_populates="articles")


class PromptTemplate(Base):
    __tablename__ = "prompt_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="提示词名称")
    content = Column(Text, nullable=False, comment="提示词内容")
    is_default = Column(Boolean, default=False, comment="是否为默认提示词")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)


class EmailRecipient(Base):
    __tablename__ = "email_recipients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, comment="收件人姓名")
    email = Column(String(200), unique=True, nullable=False, comment="邮箱地址")
    enabled = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime, default=utcnow)


class SystemConfig(Base):
    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=False)
    recipient_email = Column(String(200), nullable=False)
    status = Column(String(20), default="success", comment="success/failed")
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime, default=utcnow)
