let watchId;
// watchPositon의 ID
// watchPosition의 반환값 저장
// clearWatch로 watchPosition 멈출 때도 필요

// 추적 시작
function startTracking() {
  const status = document.getElementById("status");

  // Geolocation API 지원 여부 확인
  if ("geolocation" in navigator) {
    // watchPosition : 실시간 좌표 추적 가능(위치 바뀔 때 자동으로 콜백함수 실행)
    watchId = navigator.geolocation.watchPosition(

      //성공 시 콜백 함수
      (position) => {
        const { latitude, longitude, accuracy } = position.coords;
        status.textContent = `위도: ${latitude}, 경도: ${longitude}, 정확도: ${accuracy}미터`;
      
        // Flask 서버(/send_coordinates)로 좌표 데이터를 POST 방식으로 전송 
        // JSON 형식으로 보냄
        fetch('/send_coordinates', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ latitude: latitude, longitude: longitude })
        })

        // 서버에서 응답을 받으면 JSON으로 파싱
        .then(response => response.json())
        // 파싱된 데이터를 콘솔에 출력
        .then(data => console.log('서버 응답:', data))  // data : {status : 'success'}
        .catch(err => console.error('좌표 전송 오류:', err));

      },

      // 실패 시 콜백 함수
      (error) => {
        status.textContent = `위치 정보를 가져올 수 없습니다: ${error.message}`;
      },

      // watchPosition 함수의 인자 설정
      {
        enableHighAccuracy: true, // 정확도 우선 모드
        timeout: 10000,           // 10초 이내에 응답 없으면 에러 발생
        maximumAge: 0             // 항상 최신 위치 정보 수집
      }
    );
  // 웹 브라우저가 Geolocation API 지원하지 않는다면
  } else {
    status.textContent = "브라우저가 위치 서비스를 지원하지 않습니다.";
  }
}

// 추적 멈추는 함수
function stopTracking() {
  navigator.geolocation.clearWatch(watchId);
  document.getElementById("status").textContent = "위치 추적이 중지되었습니다.";
}