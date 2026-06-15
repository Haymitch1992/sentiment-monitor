from pydantic import BaseModel, EmailStr, HttpUrl
from typing import Optional, List
from datetime import datetime


# WechatAccount
class WechatAccountCreate(BaseModel):
    name: str
    wechat_id: str
    poll_interval: int = 30
    enabled: bool = True


class WechatAccountUpdate(BaseModel):
    name: Optional[str] = None
    poll_interval: Optional[int] = None
    enabled: Optional[bool] = None


class WechatAccountOut(BaseModel):
    id: int
    name: str
    wechat_id: str
    rss_url: str
    enabled: bool
    poll_interval: int
    last_fetched_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Article
class ArticleOut(BaseModel):
    id: int
    account_id: int
    title: str
    url: str
    summary: Optional[str] = None
    published_at: Optional[datetime] = None
    fetched_at: datetime
    sentiment: str
    sentiment_reason: Optional[str] = None
    sentiment_score: Optional[float] = None
    analyzed_at: Optional[datetime] = None
    notified: bool
    notified_at: Optional[datetime] = None
    account: Optional[WechatAccountOut] = None

    class Config:
        from_attributes = True


class ArticleListOut(BaseModel):
    id: int
    account_id: int
    title: str
    url: str
    published_at: Optional[datetime] = None
    fetched_at: datetime
    sentiment: str
    sentiment_score: Optional[float] = None
    notified: bool
    account_name: Optional[str] = None

    class Config:
        from_attributes = True


# PromptTemplate
class PromptTemplateCreate(BaseModel):
    name: str
    content: str
    is_default: bool = False


class PromptTemplateUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    is_default: Optional[bool] = None


class PromptTemplateOut(BaseModel):
    id: int
    name: str
    content: str
    is_default: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# EmailRecipient
class EmailRecipientCreate(BaseModel):
    name: str
    email: str
    enabled: bool = True


class EmailRecipientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    enabled: Optional[bool] = None


class EmailRecipientOut(BaseModel):
    id: int
    name: str
    email: str
    enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


# SystemConfig
class SystemConfigUpdate(BaseModel):
    deepseek_api_key: Optional[str] = None
    deepseek_model: Optional[str] = None
    rsshub_base_url: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_use_ssl: Optional[bool] = None
    default_poll_interval: Optional[int] = None


class SystemConfigOut(BaseModel):
    deepseek_api_key: str
    deepseek_model: str
    rsshub_base_url: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_use_ssl: bool
    default_poll_interval: int


# Dashboard
class DashboardStats(BaseModel):
    total_accounts: int
    enabled_accounts: int
    today_fetched: int
    today_negative: int
    today_notified: int
    total_articles: int
    total_negative: int
    recent_negative: List[ArticleListOut]
