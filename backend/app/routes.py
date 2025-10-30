from fastapi import APIRouter, HTTPException
from models import RunRequest
from utils import find_start, make_loop_course_fast
import traceback

router = APIRouter()


@router.post("/generate_course")
async def generate_course(req: RunRequest):
    start = find_start(req.start_name)
    if start is None:
        raise HTTPException(status_code=404, detail="Start location not found")

    try:
        result = await make_loop_course_fast(
            start_coord=start["coord"],
            distance_km=req.distance_km,
            tolerance_km=req.tolerance_km,
            max_waypoints=req.max_waypoints
        )
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"ORS request failed: {e}")

    if not result:
        raise HTTPException(status_code=500, detail="Could not generate route")

    ors_resp = result["ors_response"]
    distance_m = result["distance_m"]
    waypoints = result.get("used_waypoints", [])
    coords = ors_resp["features"][0]["geometry"]["coordinates"]

    return {
        "start_name": start["place_name"],
        "requested_distance_km": req.distance_km,
        "actual_distance_km": round(distance_m / 1000, 2),
        "waypoints": waypoints,
        "course": coords
    }
