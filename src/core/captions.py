import json
import base64
from pathlib import Path
from typing import Dict, Any, List

from openai import OpenAI

from src.core.config import OPENAI_API_KEY, OPENAI_API_BASE, OPENAI_API_MODEL


CAPTION_PROMPT = """你是一个专业的图片描述助手。请分析以下图片并以JSON格式回复，包含以下字段：
- description: 对图片的详细描述（中文，50-200字）
- tags: 图片的标签数组（中文，5-10个标签，如地点、人物、物体、风格、情绪等）

请只返回JSON，不要其他内容。"""


class CaptionClient:
    def __init__(self):
        self.client = OpenAI(
            api_key=OPENAI_API_KEY,
            base_url=OPENAI_API_BASE
        )
        self.model = OPENAI_API_MODEL

    def encode_image(self, image_path: str) -> str:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def caption_image(self, image_path: str) -> Dict[str, Any]:
        base64_image = self.encode_image(image_path)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": CAPTION_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=1000,
            temperature=0.7
        )

        content = response.choices[0].message.content
        return self._parse_response(content)

    def _parse_response(self, content: str) -> Dict[str, Any]:
        content = content.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            json_start = content.find("{")
            json_end = content.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                return json.loads(content[json_start:json_end])
            raise ValueError(f"无法解析AI回复: {content[:200]}")
