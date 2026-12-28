from typing import TypedDict
import os
from dotenv import load_dotenv
from groq import Groq
from sqlalchemy import text, inspect
from langgraph.graph import StateGraph, START, END
from connection import engine

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


class State(TypedDict):
    question: str
    schema: dict
    query: str
    data: list
    answer: str


def ask_llm(system_prompt, user_prompt):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0,
    )
    return response.choices[0].message.content


# 1. get the schema
def get_schema(state):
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

    return {"schema": schema}

# 2. question + schema -> SQL query
def generate_query(state):
    system_prompt = (
        "You are a PostgreSQL expert. Return only one SELECT query, "
        f"no explanation, no markdown. Schema: {state['schema']}"
    )
    return {"query": ask_llm(system_prompt, state["question"])}


# 3. run the query
def execute_query(state):
    with engine.connect() as connection:
        connection.execute(text("SET TRANSACTION READ ONLY"))  # blocks writes
        data = connection.execute(text(state["query"])).fetchmany(50)
    return {"data": data}


# 4. query output -> short summary
def summarize(state):
    system_prompt = "Give a brief, friendly summary that answers the question."
    user_prompt = f"Question: {state['question']}\nData: {state['data']}"
    return {"answer": ask_llm(system_prompt, user_prompt)}


# LangGraph flow
builder = StateGraph(State)

builder.add_node("get_schema", get_schema)
builder.add_node("generate_query", generate_query)
builder.add_node("execute_query", execute_query)
builder.add_node("summarize", summarize)

builder.add_edge(START, "get_schema")
builder.add_edge("get_schema", "generate_query")
builder.add_edge("generate_query", "execute_query")
builder.add_edge("execute_query", "summarize")
builder.add_edge("summarize", END)

graph = builder.compile()


# run
result = graph.invoke({"question": input("Ask a question: ")})
print(result["answer"])