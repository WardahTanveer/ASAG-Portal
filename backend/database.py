import streamlit as st
import psycopg2


def get_connection():
    config = st.secrets["postgres"]

    return psycopg2.connect(
        host=config["host"],
        port=config["port"],
        database=config["database"],
        user=config["username"],
        password=config["password"],
    )


def test_connection():
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone()[0] == 1
    finally:
        conn.close()