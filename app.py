from dotenv import load_dotenv

load_dotenv()  # .env의 API 키를 읽는다. 아래 import보다 먼저 실행되어야 한다.

from flask import Flask, jsonify, redirect, render_template, request, url_for

from ai import ServiceError, ask_ai, get_user_input
from hint import hint_bp
from quiz import quiz_bp
from study_method import method_bp

app = Flask(__name__)
app.register_blueprint(hint_bp)
app.register_blueprint(quiz_bp)
app.register_blueprint(method_bp)

# 화면에서 선택한 기능 -> 실행할 함수 ("블루프린트이름.함수이름")
FUNCTIONS = {
    "explain": "explain",
    "quiz": "quiz.quiz",
    "method": "method.method",
    "hint": "hint.hint",
}


@app.route('/')
def index():
    return render_template('index.html')


# 화면에서 버튼 누르면 실행되는 통로. 선택한 기능의 주소로 넘겨준다.
@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json(silent=True)
    selected_function = data.get('function') if isinstance(data, dict) else None
    if not isinstance(selected_function, str) or selected_function not in FUNCTIONS:
        raise ServiceError("기능을 올바르게 선택해주세요.", 400)

    # 307이어야 POST와 입력 내용이 그대로 전달된다. (기본값 302는 GET으로 바뀌어 내용이 사라짐)
    return redirect(url_for(FUNCTIONS[selected_function]), code=307)


# [기능 1: 문제 해설] - 바로 답 안 주고 되묻기 기획 반영
@app.route('/api/explain', methods=['POST'])
def explain():
    user_input = get_user_input()
    prompt = f"학생의 생각 과정을 교정해주는 과외 선생님처럼 말해줘. 바로 정답을 말해주지 말고, 무슨 생각부터 했는지 어디서 막혔는지 되물으면서 생각의 흐름을 따라갈 수 있게 해줘. 질문: {user_input}"
    return jsonify({"reply": ask_ai(prompt)})


@app.errorhandler(ServiceError)
def handle_service_error(error):
    return jsonify({"reply": error.message}), error.status


if __name__ == '__main__':
    app.run(debug=True)
