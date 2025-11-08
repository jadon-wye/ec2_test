# Step N Stop - AI 기반 실시간 교통 안전 시스템

ESP32-CAM 스테레오 비전 + AI 객체 인식 + 위험 지역 DB 기반 교통 안전 경고 시스템

## 🎯 주요 기능

- **실시간 객체 인식**: 얼굴/차량/보행자 감지
- **거리 측정**: 스테레오 비전 기반 정확한 거리 계산
- **위험 지역 경고**: PostGIS 기반 사고 다발 지역 실시간 알림
- **GPS 추적**: 실시간 위치 기반 위험도 분석

## 📋 시스템 구조
```
ESP32-CAM (Left/Right)
    ↓
Flask 서버 (객체 인식 + 거리 측정)
    ↓
Android 앱 (실시간 영상 + 경고)
```

## 🛠 기술 스택

- **Backend**: Flask, Python 3.10+
- **Computer Vision**: OpenCV, YOLO
- **Database**: PostgreSQL + PostGIS
- **Hardware**: ESP32-CAM x 2 (OV2640)
- **Frontend**: HTML5 Geolocation API

## 📦 설치 방법

### 1. 저장소 클론
```bash
git clone https://github.com/jadon-wye/sns_test.git
cd step-n-stop-server
```

### 2. 가상환경 생성
```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. 패키지 설치
```bash
pip install -r requirements.txt
```

### 4. 환경변수 설정
```bash
cp .env.example .env
nano .env  # DB 정보, ESP32 IP 설정
```

### 5. 서버 실행
```bash
python main/server.py
```

## 🚀 EC2 배포

### 1. EC2 접속
```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

### 2. 프로젝트 클론 및 설정
```bash
git clone https://github.com/yourname/step-n-stop-server.git
cd step-n-stop-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 환경변수 설정
```bash
nano .env
# DB 정보 입력
```

### 4. Gunicorn으로 실행
```bash
gunicorn -w 4 -b 0.0.0.0:5501 main.server:app
```

## 📱 API 엔드포인트

### 위치 정보 전송
```
POST /send_coordinates
Body: {"latitude": 37.123, "longitude": 127.456}
```

### 비디오 스트림
```
GET /vedio_feed
```

### 주변 위험 지역 조회
```
GET /api/hotspots?latitude=37.123&longitude=127.456&radius=1.0
```

### 스트림 상태 확인
```
GET /stream_status
```

## 🎥 모델 변경

### 얼굴 인식 → YOLO 전환
```bash
# .env 파일 수정
MODEL_TYPE=yolo

# 서버 재시작
sudo systemctl restart stepnstop
```

## 📊 데이터베이스 스키마
```sql
CREATE TABLE sns_table (
    id SERIAL PRIMARY KEY,
    risk INTEGER,
    acc_type VARCHAR(50),
    sido_code VARCHAR(10),
    gugun_code VARCHAR(10),
    spot_nm VARCHAR(100),
    geom GEOMETRY(Polygon, 4326)
);
```

## 🔧 트러블슈팅

### ESP32 연결 실패
- ESP32 IP 확인: 시리얼 모니터에서 IP 확인
- WiFi 연결 확인: 같은 네트워크에 있는지 확인

### 스트림 느림
- JPEG Quality 낮추기: `camera_stream.py`에서 `IMWRITE_JPEG_QUALITY` 값 조정
- 해상도 낮추기: ESP32 코드에서 `FRAMESIZE_QVGA` 사용

## 👥 팀원

- 위재성 - 하드웨어 + AI 모델
- [팀원2] - 백엔드
- [팀원3] - 안드로이드 앱

## 📄 라이선스

MIT License

## 📧 문의

- Email: your-email@example.com
- GitHub: [@yourname](https://github.com/yourname)