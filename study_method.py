from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, jsonify

from ai import ServiceError, ask_ai, get_data, get_text

method_bp = Blueprint("method", __name__)

KST = timezone(timedelta(hours=9))  # 서버가 어디 있든 한국 날짜로 계산

METHOD_ROLE = "너는 학생의 상황을 진단하고 실천할 수 있는 공부 계획을 세워주는 학습 코치야."

# AI가 이 모양 그대로 답하게 한다.
PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "diagnosis": {"type": "string", "description": "지금 무엇이 문제인지"},
        "methods": {
            "type": "array",
            "items": {"type": "string"},
            "description": "문제를 해결하는 공부법 3가지 정도",
        },
        "plan": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "period": {"type": "string", "description": "날짜 또는 기간. 예: 3/2, 3/2~3/8"},
                    "task": {"type": "string", "description": "할 일과 걸리는 시간"},
                },
                "required": ["period", "task"],
            },
        },
    },
    "required": ["diagnosis", "methods", "plan"],
}


# [기능 3: 공부법 추천]
@method_bp.route("/api/method", methods=["POST"])
def method():
    data = get_data()
    subject = get_text(data, "subject", "과목을 입력해주세요.")
    concern = get_text(data, "concern", "지금 상황이나 고민을 입력해주세요.")

    try:
        exam_date = date.fromisoformat(get_text(data, "exam_date", "시험일을 선택해주세요."))
    except ValueError:
        raise ServiceError("시험일을 올바르게 선택해주세요.", 400)
    today = datetime.now(KST).date()
    days_left = (exam_date - today).days
    if days_left < 1:
        raise ServiceError("시험일은 내일 이후로 선택해주세요.", 400)

    hours = data.get("hours")
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) or not 0 < hours <= 16:
        raise ServiceError("하루 공부 시간은 0보다 크고 16 이하로 입력해주세요.", 400)

    unit = "하루 단위로" if days_left <= 14 else "여러 날씩 기간으로 묶어서 12줄 이내로"
    prompt = f"""현재 상황에서 무엇이 문제인지, 어떻게 하면 해결할 수 있는지를 중심으로 공부 계획을 세워줘.

과목: {subject}
오늘: {today}
시험일: {exam_date} ({days_left}일 남음)
하루 공부 시간: {hours}시간
상황과 고민: {concern}

계획표는 오늘부터 시험 전날까지 {unit} 써줘. 하루 공부 시간을 넘기지 말고, 시험 직전에는 복습을 넣어줘."""
    result = ask_ai(prompt, METHOD_ROLE, PLAN_SCHEMA)
    if not is_valid(result):
        raise ServiceError("계획이 잘못 만들어졌습니다. 다시 시도해주세요.", 502)
    return jsonify({**result, "days_left": days_left})


def is_valid(result):
    """화면에 표로 그릴 수 있는 계획인지 확인한다."""
    try:
        return bool(
            result["diagnosis"]
            and isinstance(result["methods"], list)
            and result["plan"]
            and all(row["period"] and row["task"] for row in result["plan"])
        )
    except (KeyError, TypeError):
        return False
