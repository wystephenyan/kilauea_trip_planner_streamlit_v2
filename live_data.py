import datetime, math
import requests

USGS_EQ_API = "https://earthquake.usgs.gov/fdsnws/event/1/query"
USGS_VOLC_MSG = "https://www.usgs.gov/programs/VHP/volcano-notifications"

def _get_eq_counts(lat, lon, radius_km, hours):
    end = datetime.datetime.utcnow()
    start = end - datetime.timedelta(hours=hours)
    params = {
        "format": "geojson",
        "starttime": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "endtime": end.strftime("%Y-%m-%dT%H:%M:%S"),
        "latitude": lat,
        "longitude": lon,
        "maxradiuskm": radius_km,
        "orderby": "time",
    }
    r = requests.get(USGS_EQ_API, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    feats = data.get("features", [])
    mags = [f.get("properties", {}).get("mag") for f in feats]
    mags = [m for m in mags if isinstance(m, (int, float))]
    return len(feats), (max(mags) if mags else None)

def _score_activity(eq_count, eq_mmax, hours):
    # Normalize by window length
    rate = eq_count / max(hours, 1)
    # Rate component (log saturating)
    s_rate = min(1.0, math.log1p(rate) / math.log1p(5.0))  # saturate around ~5 quakes/hour
    # Magnitude component
    if eq_mmax is None:
        s_mag = 0.0
    else:
        s_mag = min(1.0, max(0.0, (eq_mmax - 1.0) / 3.0))  # M1->0, M4->1
    return 100.0 * (0.7 * s_rate + 0.3 * s_mag)

def get_pulse(lat, lon, radius_km=20, hours=24):
    eq_count, eq_mmax = _get_eq_counts(lat, lon, radius_km, hours)
    activity_score = _score_activity(eq_count, eq_mmax if eq_mmax is not None else None, hours)

    return {
        "volcano_name": "Kīlauea (best-effort)",
        "alert_level": "Unknown (extend with HANS JSON if desired)",
        "aviation_color": "Unknown",
        "status_time": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "eq_count": eq_count,
        "eq_mmax": (float(eq_mmax) if eq_mmax is not None else None),
        "activity_score": float(activity_score),
        "latest_message": f"For official updates, check USGS Volcano Notifications: {USGS_VOLC_MSG}",
    }
