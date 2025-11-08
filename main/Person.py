class Person:
    def __init__(self, name: str):
        self.name = name
        self.lat = None
        self.lon = None
        self.risk = None
        self.acc_type = None

    def update_location(self, lat: float, lon: float):
        self.lat = lat
        self.lon = lon
    # DB 조회 결과에서 가장 위험한 영역으로 상태 갱신
    def update_risk(self, results: list):
        # main에서 results = query_polygon(me.lon, me.lat)로 db 조회
        # query_polygon에서 query_polygon()의 return [dict(zip(keys, row)) for row in rows] # zip 함수를 활용하여 딕셔너리로 저장
        if results:
            most_dangerous = max(results, key=lambda x: x["risk"])  # 위험 레벨 제일 높은거(max) 가져오기
            self.risk = most_dangerous["risk"]                      # 위험 레벨 높은거로 갱신
            self.acc_type = most_dangerous["acc_type"]              # 해당 위험 레벨의 사고 유형 갱신
        else:
            self.risk = None
            self.acc_type = None

    # 현재 상태 출력용 딕셔너리
    def to_dict(self):
        return {
            "name": self.name,
            "lat": self.lat,
            "lon": self.lon,
            "risk": self.risk,
            "acc_type": self.acc_type
        }