import datetime
import pandas as pd

NEW_MOONS_2026 = [
    "2026-01-18","2026-02-17","2026-03-19","2026-04-17","2026-05-17","2026-06-14",
    "2026-07-14","2026-08-12","2026-09-10","2026-10-10","2026-11-08","2026-12-08"
]
NEW_MOONS_2026 = [datetime.date.fromisoformat(d) for d in NEW_MOONS_2026]
DRY_MONTHS = {5,6,7,8,9,10}  # May–Oct

def normalize_weights(w_dry, w_dark):
    total = float(w_dry) + float(w_dark)
    if total <= 0:
        return {"dry": 0.35, "dark": 0.65}
    return {"dry": float(w_dry)/total, "dark": float(w_dark)/total}

def moon_darkness_score(day: datetime.date):
    nearest = min(NEW_MOONS_2026, key=lambda d: abs((day - d).days))
    dist = abs((day - nearest).days)
    return max(0.0, 1.0 - (dist / 14.0)), nearest

def seasonal_dry_score(day: datetime.date):
    return 1.0 if day.month in DRY_MONTHS else 0.0

def rank_5day_windows_2026(month_range=(1,12), weights=None):
    if weights is None:
        weights = {"dry": 0.35, "dark": 0.65}
    m1, m2 = month_range
    if m1 > m2:
        m1, m2 = m2, m1

    start = datetime.date(2026, 1, 1)
    end = datetime.date(2026, 12, 31)

    rows = []
    d = start
    while d <= end:
        if m1 <= d.month <= m2:
            window = [d + datetime.timedelta(days=i) for i in range(5)]
            if window[-1].year == 2026:
                dark_scores, dry_scores = [], []
                for wd in window:
                    ds, _ = moon_darkness_score(wd)
                    dark_scores.append(ds)
                    dry_scores.append(seasonal_dry_score(wd))
                dark = sum(dark_scores)/len(dark_scores)
                dry = sum(dry_scores)/len(dry_scores)
                score = weights["dark"] * dark + weights["dry"] * dry
                mid = window[2]
                _, nm_mid = moon_darkness_score(mid)
                rows.append({
                    "start": window[0].isoformat(),
                    "end": window[-1].isoformat(),
                    "score": float(score),
                    "darkness": float(dark),
                    "dry_season": float(dry),
                    "nearest_new_moon": nm_mid.isoformat(),
                })
        d += datetime.timedelta(days=1)

    return pd.DataFrame(rows).sort_values("score", ascending=False).reset_index(drop=True)
