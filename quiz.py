from flask import Blueprint, jsonify

from ai import ask_ai, get_user_input

quiz_bp = Blueprint("quiz", __name__)


# [기능 2: 퀴즈 생성]
@quiz_bp.route("/api/quiz", methods=["POST"])
def quiz():
    user_input = get_user_input()
    prompt = f"다음 내용을 바탕으로 하~상 난이도 골고루 간단한 퀴즈를 만들어줘. 내용(또는 단원): {user_input}"
    return jsonify({"reply": ask_ai(prompt)})
