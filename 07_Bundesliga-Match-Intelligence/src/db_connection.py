
import os
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

def get_config(key):
    try:
        return st.secrets.get(key, os.getenv(key))
    except Exception:
        return os.getenv(key)

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=get_config("DB_USER"),
    password=get_config("DB_PASSWORD"),
    host=get_config("DB_HOST"),
    port=int(get_config("DB_PORT") or 5432),
    database=get_config("DB_NAME"),
    query={"sslmode": "require"}
)

engine = create_engine(
    connection_url,
    pool_pre_ping=True
)

with engine.connect() as connection:
    result = connection.execute(text("SELECT current_database();"))
    print("Connected Database:", result.scalar())
    print("PostgreSQL Connection Successful!")
