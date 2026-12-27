"""모든 기능 파일(hint.py, quiz.py, study_method.py ...)이 같이 쓰는 공통 코드"""
import json
import logging
import os

from flask import request
from google import genai

logger = logging.getLogger(__name__)

# 첫 번째 모델이 붐비거나 한도를 넘으면 다음 모델로 다시 물어본다.
MODELS = [os.environ.get("GEMINI_MODEL") or "gemini-3.5-flash-lite", "gemini-4-hydrogen"]

# 모델마다 60초까지만 기다린다. (없으면 화면이 끝없이 기다림)
# 같은 모델로 자동 재시도하면 무료 사용 횟수를 더 쓰기 때문에 하지 않는다.
HTTP_OPTIONS = {"timeout": 60_000, "retry_options": {"attempts": 1}}

# AI 호출이 실패한 이유별 안내
ERROR_MESSAGES = {
    400: "AI가 요청을 거절했습니다. API 키와 모델 이름을 확인해주세요.",
    401: "API 키가 올바르지 않습니다. .env 파일을 확인해주세요.",
    403: "이 API 키로는 AI를 쓸 수 없습니다. 키 설정을 확인해주세요.",
    404: "AI 모델을 찾을 수 없습니다. GEMINI_MODEL을 확인해주세요.",
    429: "AI 사용 한도를 넘었습니다. 잠시 후 다시 시도해주세요.",
    503: "지금 AI 서버가 붐빕니다. 잠시 후 다시 시도해주세요.",
}

# 화면이 글자를 그대로 보여주기 때문에 마크다운/수식 기호를 쓰지 않게 한다.
COMMON_RULE = "중고등학생이 이해하기 쉬운 한국어로 써줘. 마크다운 기호나 LaTeX 없이 일반 텍스트로만 써줘. 제곱은 x²처럼 써줘."


class ServiceError(Exception):
    """화면에 그대로 보여줄 오류. app.py에서 JSON 응답으로 바꿔준다."""

    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


def get_data():
    """화면에서 보낸 JSON을 꺼낸다."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ServiceError("잘못된 요청입니다.", 400)
    return data


def get_text(data, key, message="내용을 입력해주세요."):
    """data에서 글자를 꺼낸다. 비어 있으면 message를 화면에 보여준다."""
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ServiceError(message, 400)
    return value.strip()


def get_text_and_image(data, key, message):
    """글자와 사진을 꺼낸다. 둘 중 하나만 있어도 된다. 사진이 없으면 image는 None."""
    image = data.get("image")
    if not image:
        return get_text(data, key, message), None

    # 화면이 사진을 항상 JPEG로 줄여서 보내준다.
    prefix = "data:image/jpeg;base64,"
    if not isinstance(image, str) or not image.startswith(prefix):
        raise ServiceError("사진을 읽지 못했습니다. 다른 사진을 올려주세요.", 400)
    text = data.get(key)
    has_text = isinstance(text, str) and text.strip()
    return text.strip() if has_text else "(첨부한 사진을 봐줘)", image.removeprefix(prefix)


def ask_ai(content, role="", schema=None):
    """AI에게 물어보고 답변을 돌려준다.

    content: 프롬프트 글자, 또는 대화 기록(make_step으로 만든 목록)
    role: AI가 맡을 역할
    schema: 넣으면 그 모양의 JSON으로 답을 받아 파이썬 값으로 돌려준다.
    """
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        raise ServiceError("API 키가 없습니다. .env 파일에 GEMINI_API_KEY를 넣어주세요.", 500)

    options = {}
    if schema:
        options["response_format"] = {
            "type": "text",
            "mime_type": "application/json",
            "schema": schema,
        }

    for model in MODELS:
        try:
            client = genai.Client(http_options=HTTP_OPTIONS)
            interaction = client.interactions.create(
                model=model,
                input=content,
                system_instruction=f"{role}\n{COMMON_RULE}".strip(),
                store=False,
                generation_config={"thinking_level": "low"},  # 오래 생각하지 않고 빨리 답하게 한다.
                **options,
            )
            reply = interaction.output_text
            break
        except Exception as error:
            # 자세한 원인은 서버 터미널에만 출력한다.
            logger.error("AI 호출 실패 (%s): %s: %s", model, type(error).__name__, error)
            status = getattr(error, "status_code", None)
            is_timeout = "Timeout" in type(error).__name__
            can_try_next = is_timeout or status in (429, 500, 503, 504)
            if can_try_next and model != MODELS[-1]:
                continue
            if is_timeout:
                message = "AI 답변이 너무 오래 걸려서 멈췄습니다. 다시 시도해주세요."
            else:
                message = ERROR_MESSAGES.get(status, "AI 호출에 실패했습니다. 잠시 후 다시 시도해주세요.")
            raise ServiceError(message, 502) from error

    if not reply:
        raise ServiceError("AI가 빈 답변을 보냈습니다. 다시 시도해주세요.", 502)
    if not schema:
        return reply

    try:
        return json.loads(reply)
    except ValueError as error:
        logger.error("AI가 JSON이 아닌 답변을 보냄: %s", reply)
        raise ServiceError("AI 답변을 읽지 못했습니다. 다시 시도해주세요.", 502) from error


def make_step(is_user, text, image=None):
    """대화 한 마디(글자와 사진)를 AI가 이해하는 모양으로 바꾼다."""
    content = [{"type": "text", "text": text}]
    if image:
        content.append({"type": "image", "data": image, "mime_type": "image/jpeg"})
    return {"type": "user_input" if is_user else "model_output", "content": content}
