'''
실시간 좌표를 입력받아
속해있는 폴리곤 중 가장 위험도가 높고 가까운 폴리곤 하나의
(위험도, 사고유형)
을 가져오는 함수

인덱싱 쿼리
--------------------
SELECT risk, acc_type   # 두개만 가져오기
FROM sns_table          # sns_table로 부터
WHERE 
    ST_Covers(          # 현재 좌표가 포함된(경계 포함)
        geom,           # geom(폴리곤 집합) 중에서
        ST_SetSRID(ST_Point(lon, lat), 4326) # 4326 좌표계로 현재 좌표 설정
    )
ORDER BY 
    risk DESC,          # 1. 위험도 기준으로 내림차순
    ST_Centroid(geom) <-> ST_SetSRID(ST_Point(lon, lat), 4326) ASC  # 만약 위험도가 같은 값들이 있을 경우 거리 기준으로 오름차순
LIMIT 1;                # 한 줄만(가장 위험도가 높고 가까운 폴리곤 한개) -> 맨 위의 값
'''
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def query_polygon(lon, lat) -> tuple:

    try:
        connection = psycopg2.connect(
            host=f'{os.getenv("DB_HOST")}', 
            dbname=f'{os.getenv("DB_NAME")}', 
            user=f'{os.getenv("DB_USER")}', 
            port=5432
            ) 
        # 데이터 베이스 연결
        cursor = connection.cursor()
        # SQL 명령을 저장

        cursor.execute("""
            SELECT risk, acc_type
            FROM sns_table
            WHERE ST_Covers(geom, ST_SetSRID(ST_Point(%s, %s), 4326))
            ORDER BY risk DESC, ST_Centroid(geom) <-> ST_SetSRID(ST_Point(%s, %s), 4326) ASC
            LIMIT 1;
        """, (lon, lat, lon, lat)) # execute: SQL명령을 처리
        
        res = cursor.fetchall() # 한 행만 가져올 때는 fetchone, 모든 행을 가져올 때는 fetchall
        
        cursor.close()
        connection.close()
        # cursor, connection 연결 해제
        
        return res if res else None
        # 결과 반환, 없으면 None
    
    except Exception as e:
        print(f"DB 쿼리 오류: {e}")
        return None
