import os

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# Explanation: This asks the AI a question using only notes from the selected course.
def ask_course_ai(question: str, course_name: str, course_content: str):
    response = client.responses.create(
        model="gpt-5-mini",
        instructions=(
            f"You are a study assistant for the course '{course_name}'. "
            "Answer using the provided course notes. "
            "If the answer cannot be found in the course notes, say that clearly."
        ),
        input=f"""
COURSE NOTES:

{course_content}

QUESTION:

{question}
""",
    )

    return response.output_text