import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# This function sends study text to OpenAI and returns a short summary.
def summarize_text(text: str):
    response = client.responses.create(
        model="gpt-5-mini",
        input=f"""
Summarize the following study material clearly and concisely.

{text}
""",
    )

    return response.output_text