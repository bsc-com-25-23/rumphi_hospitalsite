import os
import psycopg
from dotenv import load_dotenv
load_dotenv()
with psycopg.connect(os.environ["DATABASE_URL"]) as con:
    con.execute(open("schema.sql", encoding="utf-8").read())
print("Database ready (PostGIS enabled, tables created). Next: python load_data.py")
