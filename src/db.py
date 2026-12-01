import os
import psycopg
from psycopg.rows import dict_row

def conn():
    url = os.getenv("DATABASE_URL", "postgresql://agro:agro@localhost:5432/agroconecta")
    return psycopg.connect(url, row_factory=dict_row)  # sempre consultas parametrizadas
