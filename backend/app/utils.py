import os
import math
import random
import pandas as pd
import requests
from shapely.geometry import LineString, Point
from dotenv import load_dotenv

load_dotenv()
ORS_API_KEY = os.getenv("ORS_API_KEY")
ORS_BASE = "https://api.openrouteservice.org/v2/directions/foot-walking"

df = pd.read_csv("../data/knu_all_buildings.csv")

def find_start(start_name):
    # CSV의 place_name 컬럼에서 부분 일치로 검색 (대소문자 무시)
    matched = df[df["place_name"].str.contains(start_name, case=False, na=False)]
    if matched.empty:
        # 대안: 이름이 정확히 없다면 가장 가까운 지명(예: start_name이 좌표로 들어간 경우) 처리 따로 가능
        return None
    row = matched.iloc[0]
    # ORS expects [lon, lat]
    return {"place_name": row["place_name"], "coord": [float(row["x"]), float(row["y"])]}

def get_nearest_candidates(start_coord, radius_m=1000, max_candidates=30):
    # 단순 euclidean으로 후보 추리기 (위도/경도로 근사)
    sx, sy = start_coord
    df["dist_m"] = ((df["x"] - sx)**2 + (df["y"] - sy)**2)**0.5 * 111000  # 대략 변환
    cand = df[df["dist_m"] <= radius_m].sort_values("dist_m").head(max_candidates)
    records = cand.to_dict(orient="records")
    return [{"place_name": r["place_name"], "coord": [float(r["x"]), float(r["y"])]} for r in records]

def request_ors_route(coords):
    """
    coords: list of [lon, lat] points
    returns: ORS json response or raises
    """
    headers = {"Authorization": ORS_API_KEY, "Content-Type": "application/json"}
    body = {
        "coordinates": coords,
        "instructions": False,
        "geometry": True,
        "units": "m"
    }
    url = ORS_BASE + "/geojson"
    r = requests.post(url, json=body, headers=headers, timeout=15)
    r.raise_for_status()
    return r.json()

def route_distance_m(ors_response):
    # ORS v2 GeoJSON response 내 summary.distance (meters)
    try:
        summary = ors_response["features"][0]["properties"]["summary"]
        return summary["distance"]  # meters
    except Exception:
        # fallback: compute by geometry
        coords = ors_response["features"][0]["geometry"]["coordinates"]
        line = LineString([(c[0], c[1]) for c in coords])
        # Note: shapely length in degrees, approximate -> convert via mean latitude
        # For simplicity, return None to indicate no summary found.
        return None

def coords_to_latlng_list(ors_response):
    coords = ors_response["features"][0]["geometry"]["coordinates"]
    # convert [lon,lat] to [[lat,lon], ...] if needed by frontend
    return coords

def approx_distance(coords):
    """좌표 리스트로 대략적인 거리 계산 (m 단위)"""
    # 단순 euclidean 거리로 근사
    dist = 0
    for i in range(len(coords)-1):
        lon1, lat1 = coords[i]
        lon2, lat2 = coords[i+1]
        dist += ((lon2-lon1)**2 + (lat2-lat1)**2)**0.5 * 111000  # 1도 ≈ 111 km
    return dist

def make_loop_course_fast(start_coord, distance_km, tolerance_km=0.2, max_waypoints=3):
    target_m = distance_km * 1000
    tol_m = tolerance_km * 1000

    candidates = get_nearest_candidates(start_coord, radius_m=1500, max_candidates=25)
    candidates = [c for c in candidates if not (abs(c["coord"][0]-start_coord[0])<1e-6 and abs(c["coord"][1]-start_coord[1])<1e-6)]

    best = None
    best_diff = float("inf")

    # 1~max_waypoints 조합 시도
    for n_wp in range(1, max_waypoints+1):
        if len(candidates) < n_wp:
            continue
        for combo in combinations(candidates, n_wp):
            coords = [start_coord] + [c["coord"] for c in combo] + [start_coord]
            approx_dist = approx_distance(coords)
            diff = abs(approx_dist - target_m)
            # tolerance 내 거리면 바로 ORS 호출
            if diff <= tol_m or diff < best_diff:
                try:
                    resp = request_ors_route(coords)
                    actual_dist = route_distance_m(resp)
                    if actual_dist is None:
                        continue
                    if abs(actual_dist - target_m) <= tol_m or (target_m*0.9 <= actual_dist <= target_m*1.1):
                        return {"ors_response": resp, "used_waypoints": list(combo), "distance_m": actual_dist}
                    # 기록해둠
                    if diff < best_diff:
                        best_diff = diff
                        best = {"ors_response": resp, "used_waypoints": list(combo), "distance_m": actual_dist}
                except:
                    continue

    # 최적 조합 반환
    return best