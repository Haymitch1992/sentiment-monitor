import logging
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List
from datetime import datetime

logger = logging.getLogger(__name__)


def _build_html_email(article_title: str, article_url: str, reason: str, score: float, account_name: str) -> str:
    score_color = "#d32f2f" if score >= 7 else "#f57c00" if score >= 4 else "#388e3c"
    return f"""
<!DOCTYPE html>
<html lang="zh">
<head><meta charset="UTF-8"><style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }}
  .container {{ max-width: 600px; margin: 0 auto; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
  .header {{ background: #d32f2f; color: white; padding: 24px 32px; }}
  .header h1 {{ margin: 0; font-size: 20px; }}
  .header p {{ margin: 8px 0 0; opacity: 0.85; font-size: 14px; }}
  .body {{ padding: 32px; }}
  .field {{ margin-bottom: 20px; }}
  .label {{ font-size: 12px; color: #888; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px; }}
  .value {{ font-size: 15px; color: #333; line-height: 1.6; }}
  .score-badge {{ display: inline-block; background: {score_color}; color: white; border-radius: 20px; padding: 4px 14px; font-size: 14px; font-weight: 600; }}
  .btn {{ display: inline-block; background: #1976d2; color: white; text-decoration: none; padding: 12px 28px; border-radius: 6px; font-size: 15px; }}
  .footer {{ background: #f9f9f9; padding: 16px 32px; font-size: 12px; color: #aaa; border-top: 1px solid #eee; }}
</style></head>
<body>
<div class="container">
  <div class="header">
    <h1>⚠️ 负面舆情预警</h1>
    <p>舆情监控系统检测到负面内容，请及时关注</p>
  </div>
  <div class="body">
    <div class="field">
      <div class="label">公众号</div>
      <div class="value">{account_name}</div>
    </div>
    <div class="field">
      <div class="label">文章标题</div>
      <div class="value"><strong>{article_title}</strong></div>
    </div>
    <div class="field">
      <div class="label">负面原因</div>
      <div class="value">{reason}</div>
    </div>
    <div class="field">
      <div class="label">负面程度评分</div>
      <div class="value"><span class="score-badge">{score:.1f} / 10</span></div>
    </div>
    <div class="field">
      <div class="label">原文链接</div>
      <div class="value"><a class="btn" href="{article_url}" target="_blank">查看原文</a></div>
    </div>
    <div class="field">
      <div class="label">检测时间</div>
      <div class="value">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
    </div>
  </div>
  <div class="footer">此邮件由舆情监控系统自动发送，请勿直接回复。</div>
</div>
</body></html>
"""


async def send_negative_alert(
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    use_ssl: bool,
    recipients: List[str],
    article_title: str,
    article_url: str,
    reason: str,
    score: float,
    account_name: str,
) -> List[dict]:
    """发送负面舆情预警邮件，返回每个收件人的发送结果"""
    results = []
    html_body = _build_html_email(article_title, article_url, reason, score, account_name)

    for recipient_email in recipients:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"【舆情预警】{account_name} - {article_title[:30]}"
        msg["From"] = smtp_user
        msg["To"] = recipient_email
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        try:
            await aiosmtplib.send(
                msg,
                hostname=smtp_host,
                port=smtp_port,
                username=smtp_user,
                password=smtp_password,
                use_tls=use_ssl,
            )
            results.append({"email": recipient_email, "status": "success", "error": None})
            logger.info(f"邮件发送成功: {recipient_email}")
        except Exception as e:
            results.append({"email": recipient_email, "status": "failed", "error": str(e)})
            logger.error(f"邮件发送失败 {recipient_email}: {e}")

    return results
