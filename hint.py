from flask import Blueprint, jsonify

from ai import ServiceError, ask_ai, get_data, get_text_and_image, make_step

hint_bp = Blueprint("hint", __name__)

HINT_ROLE = "너는 정답을 절대 알려주지 않고 힌트만 주는 선생님이야."

# 단계가 올라갈수록 구체적인 힌트를 준다.
HINT_LEVELS = [
    "이 문제를 풀 때 필요한 핵심 개념이 무엇인지만 알려줘. 문제에 어떻게 적용하는지는 말하지 마.",
    "그 개념을 이 문제에 어떻게 적용하는지, 무엇부터 시작하면 되는지 방향을 알려줘. 계산은 하지 마.",
    "풀이의 첫 단계를 직접 보여주고 나머지 순서를 알려줘. 단, 최종 정답은 말하지 마.",
]


# [기능 4: 개념접근 및 힌트]
@hint_bp.route("/api/hint", methods=["POST"])
def hint():
    data = get_data()
    problem, image = get_text_and_image(data, "problem", "문제를 입력하거나 사진을 올려주세요.")
    hints = data.get("hints", [])  # 지금까지 받은 힌트들
    if not isinstance(hints, list) or not all(isinstance(h, str) for h in hints):
        raise ServiceError("잘못된 요청입니다.", 400)
    if len(hints) >= len(HINT_LEVELS):
        raise ServiceError("힌트를 모두 봤습니다.", 400)

    level = len(hints) + 1
    previous = "\n".join(f"{i}단계: {h}" for i, h in enumerate(hints, 1)) or "없음"
    prompt = f"""문제: {problem}

이미 준 힌트:
{previous}

이번에는 {level}단계 힌트를 줘. {HINT_LEVELS[level - 1]}
이미 준 힌트를 반복하지 말고 3문장 이내로 써줘."""
    reply = ask_ai([make_step(True, prompt, image)], HINT_ROLE)
    return jsonify({"hint": reply, "is_last": level == len(HINT_LEVELS)})
