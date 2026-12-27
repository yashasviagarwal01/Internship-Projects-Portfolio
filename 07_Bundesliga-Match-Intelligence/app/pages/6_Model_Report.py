import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Model Report Card",
    page_icon="📊",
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
            result = next(
                (r for r in results
                 if r.get("resultTypeKind") == "After90Minutes"),
                None
            )

            if result is None and results:
                result = max(
                    results,
                    key=lambda r: r.get("resultOrderID", 0)
                )

            if result is None:
                continue

            hg = result.get("pointsTeam1")
            ag = result.get("pointsTeam2")

            if hg is None or ag is None:
                continue

            records.append({
                "date": match.get("matchDateTimeUTC"),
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


def calculate_elo(matches):
    matches = matches.copy()
    matches["date"] = pd.to_datetime(
        matches["date"], errors="coerce", utc=True
    )
    matches = matches.sort_values("date")

    ratings = {}
    history = []

    k_factor = 20
    home_advantage = 60

    for _, match in matches.iterrows():
        home = match["home_team"]
        away = match["away_team"]

        home_rating = ratings.get(home, 1500.0)
        away_rating = ratings.get(away, 1500.0)

        expected_home = 1 / (
            1 + 10 ** (
                (away_rating - home_rating - home_advantage) / 400
            )
        )

        if match["home_goals"] > match["away_goals"]:
            actual_home = 1
        elif match["home_goals"] == match["away_goals"]:
            actual_home = 0.5
        else:
            actual_home = 0

        change = k_factor * (actual_home - expected_home)

        new_home = home_rating + change
        new_away = away_rating - change

        ratings[home] = new_home
        ratings[away] = new_away

        history.append({
            "team": home,
            "rating_before": home_rating,
            "rating_after": new_home,
            "rating_change": change
        })

        history.append({
            "team": away,
            "rating_before": away_rating,
            "rating_after": new_away,
            "rating_change": -change
        })

    return pd.DataFrame(history)


st.title("📊 Model Report Card")
st.caption("Elo rating system and team performance overview")
st.divider()

league = st.selectbox(
    "Select League",
    ["Bundesliga", "2. Bundesliga"]
)

shortcut = "bl1" if league == "Bundesliga" else "bl2"
matches = load_matches(shortcut)

if matches.empty:
    st.warning("No completed match data found.")
    st.stop()

df = calculate_elo(matches)

if df.empty:
    st.warning("Unable to calculate Elo ratings.")
    st.stop()

total_records = len(df)
unique_teams = df["team"].nunique()
average_rating = df["rating_after"].mean()

latest = (
    df.groupby("team")
    .tail(1)
    .sort_values("rating_after", ascending=False)
)

st.divider()
st.subheader("Model Overview")

a, b, c = st.columns(3)
a.metric("Elo Records", f"{total_records:,}")
b.metric("Teams Evaluated", unique_teams)
c.metric("Average Elo Rating", f"{average_rating:.1f}")

st.divider()
st.subheader("Top 10 Teams by Latest Elo Rating")

top10 = latest.head(10).copy()

fig = px.bar(
    top10.sort_values("rating_after"),
    x="rating_after",
    y="team",
    orientation="h",
    text_auto=".1f",
    color="rating_after",
    color_continuous_scale=["#1E3A5F", "#00D68F"]
)

fig.update_layout(
    paper_bgcolor="#111C2E",
    plot_bgcolor="#111C2E",
    font_color="#F1F5F9",
    xaxis_title="Elo Rating",
    yaxis_title="Team",
    coloraxis_showscale=False
)

st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)

with left:
    st.subheader("Elo Rating Distribution")

    fig2 = px.histogram(
        df,
        x="rating_after",
        nbins=30,
        color_discrete_sequence=["#00D68F"]
    )

    fig2.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        xaxis_title="Elo Rating",
        yaxis_title="Frequency"
    )

    st.plotly_chart(fig2, use_container_width=True)

with right:
    st.subheader("Rating Change Distribution")

    fig3 = px.histogram(
        df,
        x="rating_change",
        nbins=30,
        color_discrete_sequence=["#3B82F6"]
    )

    fig3.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        xaxis_title="Rating Change",
        yaxis_title="Frequency"
    )

    st.plotly_chart(fig3, use_container_width=True)

st.divider()
st.subheader("Top Team Ratings")

display = top10[
    ["team", "rating_after"]
].copy()

display.columns = ["Team", "Calculated Elo Rating"]

st.dataframe(
    display.round(2),
    use_container_width=True,
    hide_index=True
)

st.info(
    "Elo ratings are recalculated from historical match results "
    "using a K-factor of 20 and a 60-point home advantage. "
    "These are descriptive ratings, not model accuracy metrics."
)

st.caption("Source: OpenLigaDB JSON files")
