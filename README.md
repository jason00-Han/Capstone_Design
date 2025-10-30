# "Capstone_Design" 

# KNU Run Course API

## 개요
강원대학교 및 주변 건물 정보를 기반으로 러닝 코스를 자동 생성하는 FastAPI 백엔드 서비스.

## 주요 기능
- 시작점, 목표 거리, 허용 오차, 최대 경유지 개수를 입력하면 최적 루프 코스 생성
- OpenRouteService(ORS) API 활용

## 설치
```bash
pip install -r requirements.txt
```

# 백엔드 실행
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# test.html 경로 생성 테스트 방법
uvicorn 서버 열고 아래 주소로 들어가서 테스트해야 함. (서버에서 data파일 접근해서 csv파일 읽어올 수 있게끔)
> http://localhost:8000/static/test.html