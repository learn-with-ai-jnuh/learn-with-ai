"""모든 기능 파일(hint.py, quiz.py, study_method.py ...)이 같이 쓰는 공통 코드"""
import logging
import os

from flask import request
from google import genai

logger = logging.getLogger(__name__)

MODEL = os.environ.get("GEMINI_MODEL", "gemini-4-carbon")


class ServiceError(Exception):
    """화면에 그대로 보여줄 오류. app.py에서 JSON 응답으로 바꿔준다."""

    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


def get_user_input():
    """화면에서 보낸 JSON에서 사용자가 입력한 내용을 꺼낸다."""
    data = request.get_json(silent=True)
    user_input = data.get("input") if isinstance(data, dict) else None
    if not isinstance(user_input, str) or not user_input.strip():
        raise ServiceError("내용을 입력해주세요.", 400)
    return user_input.strip()


def ask_ai(prompt):
    """프롬프트를 AI에게 보내고 답변 텍스트를 돌려준다."""
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        raise ServiceError("API 키가 없습니다. .env 파일에 GEMINI_API_KEY를 넣어주세요.", 500)

    try:
        client = genai.Client()
        interaction = client.interactions.create(model=MODEL, input=prompt)
        reply = interaction.output_text
    except Exception as error:
        # 자세한 원인은 서버 터미널에만 출력한다.
        logger.exception("AI 호출 실패")
        raise ServiceError("AI 호출에 실패했습니다. 잠시 후 다시 시도해주세요.", 502) from error

    if not reply:
        raise ServiceError("AI가 빈 답변을 보냈습니다. 다시 시도해주세요.", 502)
    return reply
