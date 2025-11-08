# common.py
import os
import psycopg2
import geopandas as gpd
from dotenv import load_dotenv

# 환경 변수 로드
load_dotenv()

# DB 연결/조회 함수
def connect_db():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=5432
    )

# 사고구역 조회 함수
def query_polygon(lon: float, lat: float):
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, risk, acc_type, sido_code, gugun_code, spot_nm
        FROM sns_table
        WHERE ST_Covers(geom, ST_SetSRID(ST_Point(%s, %s), 4326))
        ORDER BY risk DESC;
    """, (lon, lat))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    keys = ["id", "risk", "acc_type", "sido_code", "gugun_code", "spot_nm"]
    return [dict(zip(keys, row)) for row in rows] if rows else None

