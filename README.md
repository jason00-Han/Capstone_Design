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