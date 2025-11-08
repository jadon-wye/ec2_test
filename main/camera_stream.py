"""ESP32 CAM 스트리밍 + 객체 인식"""
import os
import cv2
import numpy as np
import requests
from threading import Thread
import time

class MJPEGStream:
    def __init__(self, url):
        self.url = url
        self.frame = None
        self.stopped = False
        self.session = requests.Session()
        
    def start(self):
        Thread(target=self.update, daemon=True).start()
        return self
    
    def update(self):
        try:
            stream = self.session.get(self.url, stream=True, timeout=5)
            bytes_data = bytes()
            
            for chunk in stream.iter_content(chunk_size=1024):
                if self.stopped:
                    break
                
                bytes_data += chunk
                a = bytes_data.find(b'\xff\xd8')  # JPEG 시작
                b = bytes_data.find(b'\xff\xd9')  # JPEG 끝
                
                if a != -1 and b != -1:
                    jpg = bytes_data[a:b+2]
                    bytes_data = bytes_data[b+2:]
                    self.frame = cv2.imdecode(
                        np.frombuffer(jpg, dtype=np.uint8), 
                        cv2.IMREAD_COLOR
                    )
        except Exception as e:
            print(f"스트림 오류: {e}")
                
    def read(self):
        return self.frame
    
    def stop(self):
        self.stopped = True


class ObjectDetectionStream:
    def __init__(self):
         # ★ 환경변수에서 ESP32 URL 가져오기
        left_url = os.getenv('LEFT_CAM_URL', 'http://192.168.12.133/stream')
        right_url = os.getenv('RIGHT_CAM_URL', 'http://192.168.12.115/stream')
        
        print(f"Left Camera: {left_url}")
        print(f"Right Camera: {right_url}")
        
        self.left_stream = MJPEGStream(left_url).start()
        self.right_stream = MJPEGStream(right_url).start()
        
        # ★ 모델 타입 (환경변수)
        self.model_type = os.getenv('MODEL_TYPE', 'face')
        
        # 얼굴 인식 모델 (face 모드)
        self.face_cascade = None
        if self.model_type == 'face':
            cascade_path = os.path.join('models', 'haarcascade_frontalface_default.xml')
            if os.path.exists(cascade_path):
                self.face_cascade = cv2.CascadeClassifier(cascade_path)
            else:
                # OpenCV 내장 경로 사용
                self.face_cascade = cv2.CascadeClassifier(
                    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                )
        
        # YOLO 모델 (나중에 추가)
        self.yolo_model = None
        # if self.model_type == 'yolo':
        #     from ultralytics import YOLO
        #     self.yolo_model = YOLO('models/yolov8n.pt')
        
        # Stereo 파라미터
        self.stereo = cv2.StereoSGBM_create(
            minDisparity=0,
            numDisparities=48,
            blockSize=5,
            P1=8 * 3 * 5 ** 2,
            P2=32 * 3 * 5 ** 2,
            disp12MaxDiff=1,
            uniquenessRatio=10,
            speckleWindowSize=50,
            speckleRange=16
        )
        
        # ★ 환경변수로 설정 가능
        self.MIN_ROI_WIDTH = int(os.getenv('MIN_ROI_WIDTH', 63))
        self.MIN_ROI_HEIGHT = int(os.getenv('MIN_ROI_HEIGHT', 15))
        self.BASELINE = float(os.getenv('BASELINE', 10.0))  # cm
        self.FOCAL_LENGTH = float(os.getenv('FOCAL_LENGTH', 3.6))  # mm
        
        self.frame_count = 0
        self.cached_faces = []
        
        print(f"✅ 객체 인식 스트림 초기화 완료 (모델: {self.model_type})")
        time.sleep(2)  # 워밍업
        
    def calculate_distance(self, disparity_roi):
        """거리 계산 (cm)"""
        valid_disparity = disparity_roi[disparity_roi > 0]
        if len(valid_disparity) == 0:
            return None
        
        avg_disparity = np.median(valid_disparity)
        if avg_disparity == 0:
            return None
        
        # 거리 = (초점거리 * 기준선) / (시차 * 픽셀크기)
        distance = (self.FOCAL_LENGTH * self.BASELINE) / (avg_disparity * 0.00375)
        return distance
    
    def detect_objects(self, frame):
        """객체 감지 (모델에 따라)"""
        if self.model_type == 'face':
            # 얼굴 인식
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=3,
                minSize=(80, 80)
            )
            return faces
        
        # elif self.model_type == 'yolo':
        #     # YOLO 객체 인식
        #     results = self.yolo_model(frame, verbose=False)
        #     boxes = results[0].boxes.xyxy.cpu().numpy()
        #     # [(x1, y1, x2, y2)] → [(x, y, w, h)] 변환
        #     detections = []
        #     for box in boxes:
        #         x1, y1, x2, y2 = box
        #         x, y, w, h = int(x1), int(y1), int(x2-x1), int(y2-y1)
        #         detections.append((x, y, w, h))
        #     return np.array(detections)
        
        return np.array([])
    
    def process_frame(self):
        """한 프레임 처리 및 반환"""
        self.frame_count += 1
        start_time = time.time()
        
        frame_l = self.left_stream.read()
        frame_r = self.right_stream.read()
        
        if frame_l is None or frame_r is None:
            # 빈 프레임 반환
            return np.zeros((480, 640, 3), dtype=np.uint8)
        
        # 2프레임마다 1번만 객체 인식
        if self.frame_count % 2 == 0:
            self.cached_faces = self.detect_objects(frame_l)
        
        gray_l = cv2.cvtColor(frame_l, cv2.COLOR_BGR2GRAY)
        gray_r = cv2.cvtColor(frame_r, cv2.COLOR_BGR2GRAY)
        
        for (x, y, w, h) in self.cached_faces:
            # 안전한 ROI 범위 계산
            x_safe = max(0, x)
            y_safe = max(0, y)
            w_safe = min(w, gray_l.shape[1] - x_safe)
            h_safe = min(h, gray_l.shape[0] - y_safe)
            
            # 최소 크기 체크
            if w_safe < self.MIN_ROI_WIDTH or h_safe < self.MIN_ROI_HEIGHT:
                cv2.rectangle(frame_l, (x, y), (x+w, y+h), (0, 0, 255), 2)
                cv2.putText(frame_l, "Too small", 
                           (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.5, (0, 0, 255), 2)
                continue
            
            roi_l = gray_l[y_safe:y_safe+h_safe, x_safe:x_safe+w_safe]
            roi_r = gray_r[y_safe:y_safe+h_safe, x_safe:x_safe+w_safe]
            
            try:
                # ROI 크기 맞추기
                if roi_l.shape != roi_r.shape:
                    min_h = min(roi_l.shape[0], roi_r.shape[0])
                    min_w = min(roi_l.shape[1], roi_r.shape[1])
                    roi_l = roi_l[:min_h, :min_w]
                    roi_r = roi_r[:min_h, :min_w]
                
                if roi_l.shape[1] < self.MIN_ROI_WIDTH or roi_l.shape[0] < self.MIN_ROI_HEIGHT:
                    continue
                
                # 스테레오ㅗ 매칭
                disparity_roi = self.stereo.compute(roi_l, roi_r).astype(np.float32) / 16.0
                distance = self.calculate_distance(disparity_roi)
                
                # 바운딩 박스 그리기
                color = (0, 255, 0)  # 기본: 초록
                if distance and distance < 100:
                    color = (0, 0, 255)  # 1m 이내: 빨강
                elif distance and distance < 200:
                    color = (0, 165, 255)  # 2m 이내: 주황

                cv2.rectangle(frame_l, (x, y), (x+w, y+h), color, 2)
                
                # 거리 표시
                if distance and 10 < distance < 500:
                    cv2.putText(frame_l, f"{distance:.0f}cm", 
                               (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(frame_l, "N/A", 
                               (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.5, (255, 255, 0), 2)
            except Exception as e:
                print(f"처리 오류: {e}")
                continue
        
        # FPS 표시
        fps = 1.0 / (time.time() - start_time)
        cv2.putText(frame_l, f"FPS: {fps:.1f} | Objects: {len(self.cached_faces)}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                   0.7, (255, 255, 0), 2)
        
        return frame_l
    
    def stop(self):
        """스트림 중지"""
        self.left_stream.stop()
        self.right_stream.stop()


# 전역 인스턴스
detection_stream = None

def get_detection_stream():
    """싱글톤 패턴으로 스트림 반환"""
    global detection_stream
    if detection_stream is None:
        detection_stream = ObjectDetectionStream()
    return detection_stream