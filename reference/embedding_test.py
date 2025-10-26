import os
import openai
from dotenv import load_dotenv

# Load environment variables from .env file
dotenv_loaded = load_dotenv()
if not dotenv_loaded:
    print("Warning: .env file not found or failed to load.")
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is not set.")

# Set OpenAI API key for the openai library
openai.api_key = api_key
openai.api_base = "https://chat.cloudapi.vip/v1/"

# Function to get embedding for a given text using the openai package
def get_embedding(text: str, model: str = "text-embedding-3-large"):
    """
    Request embedding from OpenAI API for the given text.
    """
    try:
        response = openai.embeddings.create(
            model=model,
            input=text
        )
        embedding = response.data[0].embedding
        return embedding
    except Exception as e:
        raise RuntimeError(f"Failed to get embedding: {e}")

if __name__ == "__main__":
    # Example financial news text for simulation
    sample_text = (
        "Global markets rallied today as major tech firms reported record revenues, "
        "boosting investor confidence ahead of the central bank's interest rate decision."
    )

    # Obtain the embedding vector for the sample text
    try:
        embedding_vector = get_embedding(sample_text)
    except Exception as e:
        print(f"Error obtaining embedding: {e}")
    else:
        # Print the embedding vector and its length
        print(f"Embedding vector (length {len(embedding_vector)}):")

