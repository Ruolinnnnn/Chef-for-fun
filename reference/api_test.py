import os
import openai
from dotenv import load_dotenv
#将这里换成你拿到的API密钥
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")
openai.base_url = os.getenv("OPENAI_API_BASE")
openai.default_headers = {"x-foo": "true"}

try:
    completion = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {
                "role": "user",
                "content": "你是谁？",
            },
        ],
    )
    print(completion.choices[0].message.content)
except Exception as e:
    print(f"An error occurred: {e}")