from flask import Flask
from google import genai
import requests

# Initialize the Flask application
app = Flask(__name__)

# Define the route for the home page
@app.route('/studymethod')
def home():
    data = requests.json
    user_input = data.get('input')           # 사용자가 입력한 질문 내용

    # 채워야 할 구역(선택한 기능에 따라 프롬프트 다르게 주기)
    # [기능 1: 문제 해설] - 바로 답 안 주고 되묻기 기획 반영
    prompt = f"공부법에 대한 질문이야. 현재 상황에서 무엇이 문제인지, 어떻게 하면 해결할 수 있는지를 중심으로 답해줘. 질문: {user_input}"

    # ai_reply = ""
    # 여기에 gpt api 코드 넣어서 프롬프트 입력받고 출력하기
    client = genai.Client()
    interaction = client.interactions.create(
        model="gemini-4-carbon",
        input=prompt
    )

    print (interaction.output_text)

# Start the local development server
if __name__ == '__main__':
    app.run(debug=True)
