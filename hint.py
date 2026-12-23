from flask import Blueprint, jsonify

from ai import ask_ai, get_user_input

hint_bp = Blueprint("hint", __name__)


# [기능 4: 개념접근 및 힌트]
@hint_bp.route("/api/hint", methods=["POST"])
def hint():
    user_input = get_user_input()
    prompt = f"정답을 주지 말고 문제를 풀 수 있는 핵심 개념과 힌트만 줘: {user_input}"
    return jsonify({"reply": ask_ai(prompt)})
