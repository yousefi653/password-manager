import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL

password = os.environ.get("VAULT_OWNER_PASSWORD")
username = os.environ.get("VAULT_OWNER_USER")
database = os.environ.get("DB_NAME")

if not all([password, username, database]):
    raise RuntimeError("Missing database environment variables")

url = URL.create(
    drivername="postgresql+psycopg",
    username=username,
    password=password,
    host="localhost",
    database=database,
)

engine = create_engine(url)
