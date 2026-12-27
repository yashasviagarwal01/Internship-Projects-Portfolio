import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Match Predictor",
    page_icon="⚽",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "raw"


@st.cache_data
def load_matches(shortcut):
    records = []

    for file in sorted(DATA_DIR.glob(f"{shortcut}_*.json")):
        with open(file, "r", encoding="utf-8") as f:
            matches = json.load(f)

        for match in matches:
            if not match.get("matchIsFinished"):
                continue

            results = match.get("matchResults") or []

            final_result = next(
                (
                    r for r in results
                    if r.get("resultTypeKind") == "After90Minutes"
                ),
                None
            )

            if final_result is None and results:
                final_result = max(
                    results,
                    key=lambda r: r.get("resultOrderID", 0)
                )

            if final_result is None:
                continue

            hg = final_result.get("pointsTeam1")
            ag = final_result.get("pointsTeam2")

            if hg is None or ag is None:
                continue

            records.append({
                "season": match.get("leagueSeason"),
                "home_team": (match.get("team1") or {}).get(
                    "teamName", "Unknown"
                ),
                "away_team": (match.get("team2") or {}).get(
                    "teamName", "Unknown"
                ),
                "home_goals": int(hg),
                "away_goals": int(ag)
            })

    return pd.DataFrame(records)


st.title("⚽ Match Predictor")
st.caption("Historical performance-based football match prediction")
st.divider()

league = st.selectbox(
    "Select League",
    ["Bundesliga", "2. Bundesliga"]
)

shortcut = "bl1" if league == "Bundesliga" else "bl2"
matches = load_matches(shortcut)

if matches.empty:
    st.error("No match data found.")
    st.stop()

teams = sorted(
    set(matches["home_team"]) | set(matches["away_team"])
)

st.markdown("### Select Match")

c1, c2 = st.columns(2)

with c1:
    home_team = st.selectbox("Home Team", teams)

with c2:
    away_options = [t for t in teams if t != home_team]
    away_team = st.selectbox("Away Team", away_options)

# Calculate historical performance
team_stats = {}

for team in teams:
    home = matches[matches["home_team"] == team]
    away = matches[matches["away_team"] == team]

    played = len(home) + len(away)

    wins = (
        int((home["home_goals"] > home["away_goals"]).sum())
        + int((away["away_goals"] > away["home_goals"]).sum())
    )

    draws = (
        int((home["home_goals"] == home["away_goals"]).sum())
        + int((away["away_goals"] == away["home_goals"]).sum())
    )

    team_stats[team] = {
        "played": played,
        "wins": wins,
        "draws": draws,
        "points": wins * 3 + draws
    }

home_stats = team_stats[home_team]
away_stats = team_stats[away_team]

if home_stats["played"] == 0 or away_stats["played"] == 0:
    st.warning("Not enough historical data for prediction.")
    st.stop()

# Historical points per match
home_ppm = home_stats["points"] / home_stats["played"]
away_ppm = away_stats["points"] / away_stats["played"]

st.divider()
st.markdown("### Historical Performance Comparison")

a, b = st.columns(2)

a.metric(
    home_team,
    f"{home_ppm:.2f} points/match",
    f"{home_stats['wins']} wins"
)

b.metric(
    away_team,
    f"{away_ppm:.2f} points/match",
    f"{away_stats['wins']} wins"
)

# Simple probability estimate with home advantage
home_strength = home_ppm + 0.35
away_strength = away_ppm

difference = home_strength - away_strength

home_probability = 1 / (
    1 + 10 ** (-difference / 2)
)

draw_probability = max(
    0.18,
    0.30 - abs(home_probability - 0.5) * 0.25
)

home_probability = (1 - draw_probability) * home_probability
away_probability = (1 - draw_probability) * (1 - (
    home_probability / (1 - draw_probability)
))

total = home_probability + draw_probability + away_probability

home_probability = home_probability / total * 100
draw_probability = draw_probability / total * 100
away_probability = away_probability / total * 100

st.divider()
st.markdown("### Match Outcome Prediction")

x, y, z = st.columns(3)

x.metric("Home Win", f"{home_probability:.1f}%")
y.metric("Draw", f"{draw_probability:.1f}%")
z.metric("Away Win", f"{away_probability:.1f}%")

prediction_data = pd.DataFrame({
    "Outcome": ["Home Win", "Draw", "Away Win"],
    "Probability": [
        home_probability,
        draw_probability,
        away_probability
    ]
})

fig = px.bar(
    prediction_data,
    x="Outcome",
    y="Probability",
    color="Outcome",
    text_auto=".1f",
    color_discrete_map={
        "Home Win": "#00D68F",
        "Draw": "#64748B",
        "Away Win": "#3B82F6"
    }
)

fig.update_layout(
    paper_bgcolor="#111C2E",
    plot_bgcolor="#111C2E",
    font_color="#F1F5F9",
    yaxis_title="Probability (%)",
    xaxis_title="Match Result",
    showlegend=False
)

st.plotly_chart(fig, use_container_width=True)

winner = prediction_data.loc[
    prediction_data["Probability"].idxmax(),
    "Outcome"
]

st.success(f"Highest predicted outcome: {winner}")

st.info(
    "Note: Predictions are approximate estimates based on historical "
    "points per match and a home advantage adjustment. "
    "They are not calibrated probabilities from a trained ML model."
)

st.caption("Source: OpenLigaDB JSON match history")
