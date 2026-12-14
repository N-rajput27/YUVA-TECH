import os 
from dotenv import load_dotenv
from google import genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)


async def get_ai_response(message):
    print("Student message:", message)

    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=message
    )

    print("Gemini response:", response.text)

    return response.text


    