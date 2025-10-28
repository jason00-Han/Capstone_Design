from pydantic import BaseModel

class RunRequest(BaseModel):
    start_name: str
    distance_km: float
    tolerance_km: float = 0.2   # 허용 오차
    max_waypoints: int = 3      # 중간 경유지 최대 개수
