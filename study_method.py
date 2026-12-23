from flask import Blueprint, jsonify

from ai import ask_ai, get_user_input

method_bp = Blueprint("method", __name__)


# [기능 3: 공부법 추천]
@method_bp.route("/api/method", methods=["POST"])
def method():
    user_input = get_user_input()
    prompt = f"공부법에 대한 질문이야. 현재 상황에서 무엇이 문제인지, 어떻게 하면 해결할 수 있는지를 중심으로 답해줘. 질문: {user_input}"
    return jsonify({"reply": ask_ai(prompt)})
