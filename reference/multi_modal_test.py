import os
import openai
from dotenv import load_dotenv
import base64

# Load environment variables
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")
openai.base_url = "https://chat.cloudapi.vip/v1/"  # 使用代理服务时需要配置

# Convert image to base64
def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")

# Chat with image input
def chat_with_image(image_path, user_prompt, model="gpt-4o"):
    """
    Send an image and text prompt to GPT-4o and receive a text reply.
    """
    try:
        base64_image = encode_image(image_path)
        response = openai.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            },
                        },
                    ],
                }
            ],
            max_tokens=1000,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Image chat error: {e}"

if __name__ == "__main__":
    image_path = "receipt.jpg"  # 替换为本地图片路径
    prompt = "请描述这张图的内容。"
    reply = chat_with_image(image_path, prompt)
    print(f"Image response:\n{reply}")
