from connection import engine
from sqlalchemy import text
import os
from dotenv import load_dotenv
from groq import Groq
from sqlalchemy import inspect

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


#pgsql query runner

query = "SELECT * FROM film LIMIT 5"

def execute_query(query):

    with engine.connect() as connection:
        result = connection.execute(text(query))

        data = result.fetchall()

        return data

#get schema

def get_schema():
    inspector = inspect(engine)

    # Child partitions (payment_p2022_01, etc.) to skip
    with engine.connect() as conn:
        partitions = set(conn.execute(text(
            "SELECT relname FROM pg_class "
            "WHERE relispartition AND relnamespace = current_schema()::regnamespace"
        )).scalars())

    hidden = {"password", "username"}
    schema = {}

    for table in inspector.get_table_names():
        if table in partitions:
            continue

        columns = inspector.get_columns(table)
        primary_keys = inspector.get_pk_constraint(table)["constrained_columns"]
        foreign_keys = inspector.get_foreign_keys(table)

        schema[table] = {
            "columns": {
                col["name"]: str(col["type"])
                for col in columns
                if col["name"] not in hidden
            },
            "primary_keys": primary_keys,
            "foreign_keys": [
                {
                    "column": fk["constrained_columns"],
                    "references_table": fk["referred_table"],
                    "references_column": fk["referred_columns"]
                }
                for fk in foreign_keys
            ]
        }

    return schema
    
#main

schema = get_schema()

print(schema)