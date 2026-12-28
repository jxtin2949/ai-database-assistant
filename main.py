from connection import engine
from sqlalchemy import text
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

# Ask LLM
def ask_llm(prompt):

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0
    )

    return response.choices[0].message.content


#pgsql 

query = "SELECT * FROM film LIMIT 5"

def execute_query(query):

    with engine.connect() as connection:
        result = connection.execute(text(query))

        data = result.fetchall()

        return data
    
#main

prompt = "Explain PostgreSQL in two sentences."

response = ask_llm(prompt)

print(response)
