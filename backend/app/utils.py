import os
import pandas as pd
import aiohttp
import asyncio
from shapely.geometry import LineString
from itertools import combinations
from dotenv import load_dotenv

load_dotenv()
ORS_API_KEY = os.getenv("ORS_API_KEY")
ORS_BASE = "https://api.openrouteservice.org/v2/directions/foot-walking"

df = pd.read_csv("data/knu_all_buildings.csv")


def find_start(start_name):
    matched = df[df["place_name"].str.contains(start_name, case=False, na=False)]
    if matched.empty:
        return None
    row = matched.iloc[0]
    return {"place_name": row["place_name"], "coord": [float(row["x"]), float(row["y"])]}


def get_nearest_candidates(start_coord, radius_m=1000, max_candidates=10):
    sx, sy = start_coord
    local_df = df.copy()
    local_df["dist_m"] = ((local_df["x"] - sx)**2 + (local_df["y"] - sy)**2)**0.5 * 111000
    cand = local_df[local_df["dist_m"] <= radius_m].sort_values("dist_m").head(max_candidates)
    return [{"place_name": r["place_name"], "coord": [float(r["x"]), float(r["y"])]} for _, r in cand.iterrows()]


def approx_distance(coords):
    dist = 0
    for i in range(len(coords)-1):
        lon1, lat1 = coords[i]
        lon2, lat2 = coords[i+1]
        dist += ((lon2-lon1)**2 + (lat2-lat1)**2)**0.5 * 111000
    return dist


def route_distance_m(ors_response):
    try:
        return ors_response["features"][0]["properties"]["summary"]["distance"]
    except KeyError:
        coords = ors_response["features"][0]["geometry"]["coordinates"]
        line = LineString(coords)
        return line.length * 111000


async def request_ors_route_async(coords):
    url = f"{ORS_BASE}/geojson"
    headers = {"Authorization": ORS_API_KEY, "Content-Type": "application/json"}
    body = {"coordinates": coords, "instructions": False, "geometry": True, "units": "m"}
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        async with session.post(url, json=body, headers=headers) as resp:
            resp.raise_for_status()
            return await resp.json()


async def make_loop_course_fast(start_coord, distance_km, tolerance_km=0.2, max_waypoints=3):
    target_m = distance_km * 1000
    tol_m = tolerance_km * 1000
    candidates = get_nearest_candidates(start_coord, radius_m=1500, max_candidates=20)
    candidates = [c for c in candidates if c["coord"] != start_coord]

    tasks = []
    for n_wp in range(1, max_waypoints + 1):
        for combo in combinations(candidates, n_wp):
            coords = [start_coord] + [c["coord"] for c in combo] + [start_coord]
            approx_dist = approx_distance(coords)
            diff = abs(approx_dist - target_m)
            if diff <= target_m * 0.5:  # 근사 거리 ±30% 내만 ORS 호출
                tasks.append((coords, combo))

    async def try_route(coords, combo):
        try:
            resp = await request_ors_route_async(coords)
            dist_m = route_distance_m(resp)
            if abs(dist_m - target_m) <= tol_m or (target_m*0.9 <= dist_m <= target_m*1.1):
                return {"ors_response": resp, "used_waypoints": list(combo), "distance_m": dist_m}
        except Exception as e:
            print(f"ORS request failed for coords {coords}: {e}")
            return None

    if not tasks:
        return None

    results = await asyncio.gather(*[try_route(c, wp) for c, wp in tasks])
    valid_results = [r for r in results if r]
    if not valid_results:
        return None
    return min(valid_results, key=lambda r: abs(r["distance_m"] - target_m))


import random
from shapely.geometry import LineString