from flask import Blueprint, jsonify

from ai import ServiceError, ask_ai, get_data, get_text_and_image, make_step

quiz_bp = Blueprint("quiz", __name__)

QUIZ_ROLE = "너는 중고등학생용 객관식 퀴즈를 만드는 선생님이야."

# AI가 이 모양 그대로 답하게 한다.
QUIZ_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "level": {"type": "string", "enum": ["하", "중", "상"]},
                    "question": {"type": "string"},
                    "choices": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 4,
                        "maxItems": 4,
                    },
                    # 풀이를 먼저 쓰게 해야 정답 표시가 덜 틀린다.
                    "explanation": {"type": "string"},
                    "answer": {"type": "integer", "description": "해설의 답과 같은 보기의 위치. 첫 번째가 0"},
                },
                "required": ["level", "question", "choices", "explanation", "answer"],
            },
        }
    },
    "required": ["questions"],
}


# [기능 2: 퀴즈 생성]
@quiz_bp.route("/api/quiz", methods=["POST"])
def quiz():
    data = get_data()
    topic, image = get_text_and_image(data, "topic", "단원이나 내용을 입력하거나 사진을 올려주세요.")
    count = data.get("count")
    if count not in (3, 5, 10):
        raise ServiceError("문제 수를 올바르게 선택해주세요.", 400)

    prompt = f"""다음 내용(또는 단원)을 바탕으로 객관식 퀴즈를 정확히 {count}개 만들어줘.
- 난이도는 하, 중, 상을 골고루 섞고 쉬운 문제부터 내줘.
- 보기는 4개, 정답은 1개. 정답 위치는 골고루 섞어줘.
- 보기 앞에 번호를 붙이지 마.
- 그림이나 그래프를 봐야 풀 수 있는 문제는 내지 마.
- 해설에는 왜 그게 정답인지 써줘. "보기 1번"처럼 번호로 가리키지 말고 내용으로 써줘.

내용(또는 단원): {topic}"""
    result = ask_ai([make_step(True, prompt, image)], QUIZ_ROLE, QUIZ_SCHEMA)
    if not is_valid(result):
        raise ServiceError("퀴즈가 잘못 만들어졌습니다. 다시 시도해주세요.", 502)
    return jsonify(result)


def is_valid(result):
    """채점할 수 있는 퀴즈인지 확인한다. (AI가 가끔 틀린 모양으로 답하기 때문)"""
    try:
        return bool(result["questions"]) and all(
            len(q["choices"]) == 4 and q["answer"] in range(4) and q["question"] and q["explanation"]
            for q in result["questions"]
        )
    except (KeyError, TypeError):
        return False
