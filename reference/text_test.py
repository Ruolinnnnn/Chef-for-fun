import os
from dotenv import load_dotenv
import openai

# Load environment variables from .env into the environment
load_dotenv()

# Set your API key from the environment
openai.api_key = os.getenv("TEXT_API_KEY")

# Point the SDK at your cloud API endpoint (no trailing slash)
openai.api_base = os.getenv("TEXT_API_BASE")

def chat_with_text(user_message: str, model: str = "gpt-3.5-turbo"): 
    """
    Send a single user message to the chat model and return its reply.
    """
    try:
        # Use the ChatCompletion endpoint provided by the SDK
        response = openai.ChatCompletion.create(
            model=model,
            messages=[{"role": "user", "content": user_message}]
        )
        # Extract and return the assistant’s response text
        return response.choices[0].message.content
    except Exception as e:
        return f"Chat error: {e}"

if __name__ == "__main__":
    message = "请用一句话解释什么是供应链优化。"
    reply = chat_with_text(message)
    print(f"Model reply:\n{reply}")
