from connection import engine
from sqlalchemy import text


query = "SELECT * FROM film LIMIT 5"

def execute_query(query):

    with engine.connect() as connection:
        result = connection.execute(text(query))

        data = result.fetchall()

        return data

data = execute_query(query)

for row in data:
    print(row)
