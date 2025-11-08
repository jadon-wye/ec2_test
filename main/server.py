from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS 
import traceback
from get_coord import query_polygon
import cv2

# flask 서버 객체
app = Flask(__name__)
CORS(app)

# 카메라 스트림 임포트 (필요시에만)
detection_stream = None

# 서버 연결하면 html 바로 연결
@app.route('/')
def index():
    return render_template('test.html')

# 좌표 받는 api
@app.route('/send_coordinates', methods=['GET','POST'])
def receive_coordinates():
    try:
        data = request.get_json()

        # lat, lon 함수로 저장
        lat = data.get('latitude')
        lon = data.get('longitude')

        # query_polygon 함수 호출. 반드시 lon, lat 순서로 넣어줘야 함.
        res = query_polygon(lon, lat) 

        # 결과 처리
        if res and len(res) > 0:
            # res는 [(risk, acc_type)] 형태의 튜플 리스트
            risk, acc_type = res[0]
            
            return jsonify({
                "success": True,
                "risk": risk,
                "acc_type": acc_type,
                "latitude": lat,
                "longitude": lon
            }), 200
        else:
            return jsonify({
                "success": False,
                "message": "해당 위치에 위험 정보가 없습니다",
                "latitude": lat,
                "longitude": lon
            }), 200
    except Exception as e:
        print(f"Error: {str(e)}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": f"서버 오류: {str(e)}"
        }), 500

# 지도용 API - 주변 위험 지역 조회
@app.route('/api/hotspots', methods=['GET'])
def get_hotspots():
    """주변 위험 지역 목록 반환"""
    lat = request.args.get('latitude', type=float)
    lon = request.args.get('longitude', type=float)
    radius = request.args.get('radius', default=1.0, type=float)
    
    if not lat or not lon:
        return jsonify({
            "success": False,
            "message": "위도와 경도가 필요합니다"
        }), 400
    
    # common.py의 query_polygon 사용 (여러 폴리곤 반환)
    from common import query_polygon as query_one
    results = query_one(lon, lat)
    
    if results:
        return jsonify({
            "success": True,
            "hotspots": results
        }), 200
    else:
        return jsonify({
            "succe  ss": True,
            "hotspots": []
        }), 200
  
        
# 비디오 스트리밍 엔드포인트
@app.route('/vedio_feed')
def vedio_feed():   
    """MJPEG 스트림 반환"""
    def generate():
        global detection_stream
        
        try:
            # 카메라 스트림 초기화
            if detection_stream is None:
                from camera_stream import get_detection_stream
                detection_stream = get_detection_stream()
            
            while True:
                # 새 프레임 처리
                frame = detection_stream.process_frame()
                
                # JPEG 인코딩
                ret, buffer = cv2.imencode('.jpg', frame,
                                           [cv2.IMWRITE_JPEG_QUALITY, 85])
                
                if not ret:
                    continue
                
                frame_bytes = buffer.tobytes()
                
                # MJPEG 형식으로 전송
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
        except Exception as e:
            print(f"스트리밍 오류: {e}")
            traceback.print_exc()
    
    return Response(generate(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


# 스트림 상태 확인
@app.route('/stream_status')
def stream_status():
    """카메라 스트림 상태 확인"""
    global detection_stream
    
    if detection_stream is None:
        return jsonify({
            "status": "stopped",
            "message": "스트림이 시작되지 않았습니다"
        })
    
    return jsonify({
        "status": "ruuning",
        "frame_count": detection_stream.frame_count
    })
    
    
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5501, debug=True)

# 경로: cd C:\CV4\ngrok-v3-stable-windows-amd64
# & "c:/CV4/AI Project/venv/Scripts/python.exe" "c:/CV4/AI Project/SNS/server.py" 
# 위의 명령을 입력
# 이후 다른 powershell 에서 진행


# 경로: cd C:\CV4\ngrok-v3-stable-windows-amd64
# .\ngrok.exe http 5501 
# 위의 명령 실행
# https://a23e8619c048.ngrok-free.app 과 비슷한 형식의 주소로 이동