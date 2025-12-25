import os, traceback, importlib.util
import streamlit as st

APP_DIR = os.path.dirname(os.path.abspath(__file__))

def load_local_module(module_name: str, filename: str):
    path = os.path.join(APP_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing required file: {filename} (expected at {path})")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not create import spec for {module_name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

st.set_page_config(page_title="Kīlauea Trip Planner", page_icon="🌋", layout="wide")

# ---- Robust imports (won't crash silently) ----
try:
    live_data = load_local_module("live_data", "live_data.py")
    planner = load_local_module("planner", "planner.py")
    config = load_local_module("config", "config.py")
except Exception:
    st.error("Import failed. This usually means a missing file in the GitHub repo, or a dependency import error inside one of the modules.")
    st.code(traceback.format_exc())
    st.stop()

# ---------------- UI helpers ----------------
def pill(text: str):
    st.markdown(f"<span style='display:inline-block;padding:0.25rem 0.6rem;border-radius:999px;border:1px solid rgba(120,120,120,0.35);font-size:0.9rem'>{text}</span>", unsafe_allow_html=True)

def section_title(emoji: str, title: str, subtitle: str = ""):
    st.markdown(f"## {emoji} {title}")
    if subtitle:
        st.caption(subtitle)

# ---------------- Sidebar nav ----------------
with st.sidebar:
    st.markdown("# 🌋 Kīlauea Trip Planner")
    st.caption("Plan your **best 5‑day window in 2026** and check **live activity** during your trip.")
    page = st.radio("Go to", ["🏁 Home", "📅 Choose dates (2026)", "📡 Live Pulse (during trip)", "ℹ️ About & Safety"], index=0)
    st.divider()
    st.markdown("### Quick tips")
    st.write("• **Night** usually looks best (glow/fountains).")
    st.write("• Weather can block views even if lava is active.")
    st.write("• Always follow park closures and safety rules.")

# ---------------- Home ----------------
if page == "🏁 Home":
    st.markdown("# 🌋 Kīlauea Trip Planner")
    st.caption("A simple, phone‑friendly tool to pick a great **5‑day trip window** and then decide the best **go‑night** once you're on the island.")

    colA, colB, colC = st.columns([1.2,1,1])

    with colA:
        st.markdown("### Start here in 30 seconds")
        st.markdown("""
1) Go to **Choose dates (2026)** → pick your month range → grab a top window  
2) When you're in Hawaii, open **Live Pulse** daily → wait for a strong score + official updates  
3) Confirm with webcams + park info before driving out
""")
        with st.expander("What this app is / isn't"):
            st.write("✅ Helps you choose windows with **dark skies** + a **drier-season prior**.")
            st.write("✅ Helps you monitor **short‑lead signals** during your trip.")
            st.write("❌ It cannot predict eruptions months ahead. Use it to plan + react smartly.")

    # show top 3 recommended (default weights)
    df = planner.rank_5day_windows_2026(month_range=(5,10), weights=planner.normalize_weights(0.35, 0.65))
    top3 = df.head(3)

    with colB:
        st.markdown("### Top picks (2026)")
        for i, row in top3.iterrows():
            pill(f"#{i+1}  {row['start']} → {row['end']}")
            st.caption(f"Score {row['score']:.3f} • New moon near {row['nearest_new_moon']}")
            st.write("")
        st.info("These are **view-quality priors** (dark + drier months), not eruption predictions.")

    with colC:
        st.markdown("### Your two numbers")
        st.metric("View Quality (0–100)", int(round(top3.iloc[0]["score"]*100)))
        st.metric("Activity Likelihood (0–100)", "Use Live Pulse")
        st.caption("View Quality is long‑lead. Activity Likelihood is short‑lead (during trip).")

    st.divider()
    section_title("➡️", "Next step", "Pick a date window that fits school/work, then keep it flexible.")
    st.write("Open **Choose dates (2026)** in the sidebar.")

# ---------------- Planner ----------------
elif page == "📅 Choose dates (2026)":
    st.markdown("# 📅 Choose your 5‑day window (2026)")
    st.caption("Ranks 5‑day windows by **dark skies (new moon proximity)** and a simple **drier‑season prior**. No eruption prediction.")

    with st.expander("Controls", expanded=True):
        col1, col2, col3 = st.columns([1,1,1.2])
        with col1:
            start_month = st.slider("Start month", 1, 12, 5)
            end_month   = st.slider("End month", 1, 12, 10)
            top_n = st.slider("Show top N", 5, 50, 15)
        with col2:
            prefer_dark = st.slider("Moon-darkness weight", 0.0, 1.0, 0.65, 0.05)
            prefer_dry = st.slider("Dry-season weight", 0.0, 1.0, 0.35, 0.05)
        with col3:
            st.markdown("### How to pick")
            st.write("• If you care about **lava glow at night**, keep darkness high.")
            st.write("• If you care about **clearer weather odds**, raise dry-season weight.")
            st.write("• Most people do fine with the defaults.")

    weights = planner.normalize_weights(prefer_dry, prefer_dark)
    df = planner.rank_5day_windows_2026(month_range=(start_month, end_month), weights=weights)

    best = df.iloc[0].to_dict()
    colA, colB, colC = st.columns([1,1,1.2])
    with colA:
        st.metric("Best window", f"{best['start']} → {best['end']}")
    with colB:
        st.metric("View Quality", f"{best['score']*100:.0f} / 100")
    with colC:
        st.metric("Nearest New Moon", best["nearest_new_moon"])

    st.progress(min(1.0, max(0.0, float(best["score"]))))

    st.markdown("### Top results")
    st.dataframe(df.head(top_n), use_container_width=True)

    st.markdown("### Score timeline (quick glance)")
    # simple chart over time
    chart_df = df.copy()
    chart_df["start"] = chart_df["start"].astype(str)
    st.line_chart(chart_df.set_index("start")[["score"]].head(60))

    st.info("Once you choose dates, use **Live Pulse** during that window to decide the best viewing night.")

# ---------------- Live Pulse ----------------
elif page == "📡 Live Pulse (during trip)":
    st.markdown("# 📡 Live Pulse (during your trip)")
    st.caption("Checks recent earthquakes near Kīlauea and turns them into a transparent 0–100 activity score. Not an official forecast.")

    with st.expander("Location & lookback", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            lat = st.number_input("Latitude", value=float(config.KILAUEA_LAT), format="%.6f")
            lon = st.number_input("Longitude", value=float(config.KILAUEA_LON), format="%.6f")
        with col2:
            radius_km = st.slider("Radius (km)", 5, 50, int(config.DEFAULT_RADIUS_KM))
            hours = st.selectbox("Lookback window", [1, 6, 24, 72, 168], index=2)

    if st.button("🔄 Refresh now"):
        st.session_state["refresh"] = st.session_state.get("refresh", 0) + 1

    try:
        pulse = live_data.get_pulse(lat, lon, radius_km=radius_km, hours=hours)
    except Exception:
        st.error("Failed to fetch live data.")
        st.code(traceback.format_exc())
        st.stop()

    score = float(pulse["activity_score"])
    score_clamped = max(0.0, min(100.0, score))

    colA, colB, colC = st.columns([1,1,1.6])
    with colA:
        st.metric("Activity Likelihood", f"{score_clamped:.0f} / 100")
        st.progress(score_clamped/100.0)
        if score_clamped >= 70:
            st.success("High: check official updates + webcams, consider going tonight if viewing areas are open.")
        elif score_clamped >= 40:
            st.warning("Medium: keep monitoring; confirm with official updates + webcams.")
        else:
            st.info("Low: quieter signals right now. Still check official sources for any active lava.")

    with colB:
        st.metric("Quakes (lookback)", int(pulse["eq_count"]))
        st.metric("Max magnitude", "—" if pulse["eq_mmax"] is None else f"{pulse['eq_mmax']:.1f}")
        st.metric("As of", pulse.get("status_time","—"))

    with colC:
        st.markdown("### What to do with this")
        st.markdown("""
- Use this **daily** during your 5‑day window  
- If score rises fast, **check official USGS updates** and **webcams**  
- Then confirm **park access** before you drive out  
""")
        st.caption(pulse.get("latest_message",""))

    st.divider()
    st.markdown("### Status (best‑effort placeholders)")
    st.json({k: pulse.get(k) for k in ["volcano_name","alert_level","aviation_color"]})

# ---------------- About & Safety ----------------
else:
    st.markdown("# ℹ️ About & Safety")
    st.markdown("""
### What this app does
- **Planner:** ranks 5‑day windows in 2026 using view-quality priors (dark skies + drier-season prior).
- **Live Pulse:** reads public earthquake data near Kīlauea and summarizes it.

### What you should always do
- Follow **official USGS + National Park** updates.
- Stay in **open, legal** viewing areas.
- Be ready for sudden changes: weather, closures, gas, and traffic.

### If you want it even simpler
Tell me your preferred months and whether you care more about **dark skies** or **clear weather** and I can bake your defaults into the app.
""")
