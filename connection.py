
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment variables
load_dotenv()

# Get database credentials
host = os.getenv("DB_HOST")
port = os.getenv("DB_PORT")
database = os.getenv("DB_NAME")
user = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")

# Create database connection URL
connection_url = (
    f"postgresql+psycopg2://{user}:{password}"
    f"@{host}:{port}/{database}"
)

# Create engine
engine = create_engine(connection_url)

# Connect and retrieve data
try:
    with engine.connect() as connection:

        print("Database connected successfully!")

except Exception as e:
    print("Database connection failed:", e)

