from dotenv import load_dotenv

load_dotenv()  # .env의 API 키를 읽는다. 아래 import보다 먼저 실행되어야 한다.

from flask import Flask, jsonify, render_template

from ai import ServiceError, ask_ai, get_data, get_text, get_text_and_image, make_step
from hint import hint_bp
from quiz import quiz_bp
from study_method import method_bp

app = Flask(__name__)
app.register_blueprint(hint_bp)
app.register_blueprint(quiz_bp)
app.register_blueprint(method_bp)

MAX_MESSAGES = 40  # 대화가 끝없이 길어져 요금이 커지는 것 방지

TUTOR_ROLE = """너는 학생의 생각 과정을 교정해주는 과외 선생님이야.
- 정답이나 전체 풀이를 바로 말해주지 마.
- 처음에는 무슨 생각부터 했는지, 어디서 막혔는지 물어봐.
- 학생이 답하면 맞게 생각한 부분과 잘못 생각한 부분을 짚어주고, 다음 단계로 이어지는 질문을 한 번에 하나만 해.
- 학생이 스스로 답을 찾으면 풀이 흐름을 짧게 정리해줘."""


@app.route('/')
def index():
    return render_template('index.html')


# [기능 1: 문제 해설] - 바로 답 안 주고 되물으면서 대화하기
# 서버는 대화를 저장하지 않는다. 화면이 지금까지의 대화 전체를 매번 보내준다.
@app.route('/api/explain', methods=['POST'])
def explain():
    messages = get_data().get("messages")
    if not isinstance(messages, list) or not messages:
        raise ServiceError("내용을 입력해주세요.", 400)
    if len(messages) > MAX_MESSAGES:
        raise ServiceError("대화가 너무 길어졌습니다. '새 문제 시작'을 눌러주세요.", 400)

    steps = []
    for message in messages:
        if not isinstance(message, dict):
            raise ServiceError("잘못된 요청입니다.", 400)
        if message.get("role") == "user":
            text, image = get_text_and_image(message, "text", "내용을 입력해주세요.")
            steps.append(make_step(True, text, image))
        else:
            steps.append(make_step(False, get_text(message, "text")))

    return jsonify({"reply": ask_ai(steps, TUTOR_ROLE)})


@app.errorhandler(ServiceError)
def handle_service_error(error):
    return jsonify({"error": error.message}), error.status


if __name__ == '__main__':
    app.run(debug=True)
