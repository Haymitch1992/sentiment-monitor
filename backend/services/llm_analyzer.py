import json
import logging
from typing import Dict, Optional
from openai import AsyncOpenAI

logger = logging.getLogger(__name__)

DEFAULT_PROMPT = """你是一个专业的舆情分析师。请分析以下微信公众号文章，判断其是否包含负面内容。

负面内容包括但不限于：
- 公司负面新闻（丑闻、违规、处罚、诉讼）
- 产品质量问题、召回事件
- 高管人事变动、离职负面
- 财务危机、债务违约
- 社会舆论危机、公关事故
- 监管处罚、政策违规

请以 JSON 格式返回分析结果，格式如下：
{
  "is_negative": true 或 false,
  "reason": "判断原因的简要说明（50字以内）",
  "score": 负面程度评分（0到10的整数，0表示完全正面，10表示极度负面）
}

只返回 JSON，不要有任何其他文字。"""


class LLMAnalyzer:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.model = model
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def analyze(
        self,
        title: str,
        content: str,
        prompt_template: Optional[str] = None,
    ) -> Dict:
        """
        分析文章情感，返回:
        {
          "is_negative": bool,
          "reason": str,
          "score": float
        }
        """
        system_prompt = prompt_template or DEFAULT_PROMPT
        user_message = f"文章标题：{title}\n\n文章内容：{content[:2000]}"

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.1,
                max_tokens=300,
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content or "{}"
            result = json.loads(raw)
            return {
                "is_negative": bool(result.get("is_negative", False)),
                "reason": str(result.get("reason", ""))[:500],
                "score": float(result.get("score", 0)),
            }
        except json.JSONDecodeError as e:
            logger.error(f"LLM返回JSON解析失败: {e}, raw={raw!r}")
            return {"is_negative": False, "reason": "解析失败", "score": 0.0}
        except Exception as e:
            logger.error(f"LLM分析异常: {e}", exc_info=True)
            raise
