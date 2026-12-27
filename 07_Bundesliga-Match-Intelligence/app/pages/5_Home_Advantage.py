import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Home Advantage Lab",
    page_icon="🏟️",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "raw"


@st.cache_data
def load_matches():
    records = []

    for file in sorted(DATA_DIR.glob("*.json")):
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
                "league": match.get("leagueShortcut"),
                "season": match.get("leagueSeason"),
                "home_goals": int(hg),
                "away_goals": int(ag)
            })

    return pd.DataFrame(records)


st.title("🏟️ Home Advantage Lab")
st.caption("Does playing at home really provide an advantage?")
st.divider()

df = load_matches()

if df.empty:
    st.warning("No completed match data available.")
    st.stop()

c1, c2 = st.columns(2)

with c1:
    league = st.selectbox(
        "Select League",
        ["All Leagues", "Bundesliga", "2. Bundesliga"]
    )

with c2:
    seasons = sorted(
        df["season"].dropna().astype(int).unique(),
        reverse=True
    )
    season = st.selectbox(
        "Select Season",
        ["All Seasons"] + seasons
    )

if league == "Bundesliga":
    df = df[df["league"] == "bl1"]
elif league == "2. Bundesliga":
    df = df[df["league"] == "bl2"]

if season != "All Seasons":
    df = df[df["season"].astype(int) == int(season)]

if df.empty:
    st.warning("No match data available for these filters.")
    st.stop()

df["Result"] = df.apply(
    lambda r: "Home Win" if r["home_goals"] > r["away_goals"]
    else "Away Win" if r["home_goals"] < r["away_goals"]
    else "Draw",
    axis=1
)

total = len(df)
home = int((df["Result"] == "Home Win").sum())
draws = int((df["Result"] == "Draw").sum())
away = int((df["Result"] == "Away Win").sum())

home_rate = home / total * 100
draw_rate = draws / total * 100
away_rate = away / total * 100

st.divider()
st.subheader("Home Advantage Overview")

a, b, c, d = st.columns(4)
a.metric("Total Matches", f"{total:,}")
b.metric("Home Wins", f"{home_rate:.1f}%")
c.metric("Draws", f"{draw_rate:.1f}%")
d.metric("Away Wins", f"{away_rate:.1f}%")

st.divider()
left, right = st.columns(2)

with left:
    st.subheader("Match Result Distribution")

    result_data = pd.DataFrame({
        "Result": ["Home Win", "Draw", "Away Win"],
        "Percentage": [home_rate, draw_rate, away_rate]
    })

    fig = px.pie(
        result_data,
        names="Result",
        values="Percentage",
        hole=0.6,
        color="Result",
        color_discrete_map={
            "Home Win": "#00D68F",
            "Draw": "#64748B",
            "Away Win": "#3B82F6"
        }
    )
    fig.update_layout(
        paper_bgcolor="#111C2E",
        font_color="#F1F5F9"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Average Goals Comparison")

    goal_data = pd.DataFrame({
        "Venue": ["Home", "Away"],
        "Average Goals": [
            df["home_goals"].mean(),
            df["away_goals"].mean()
        ]
    })

    fig2 = px.bar(
        goal_data,
        x="Venue",
        y="Average Goals",
        color="Venue",
        text_auto=".2f",
        color_discrete_map={
            "Home": "#00D68F",
            "Away": "#3B82F6"
        }
    )
    fig2.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        showlegend=False
    )
    st.plotly_chart(fig2, use_container_width=True)

st.divider()
st.subheader("Home Advantage by Season")

season_data = (
    df.groupby("season")
    .agg(
        Matches=("Result", "count"),
        Home_Wins=("Result", lambda x: (x == "Home Win").sum()),
        Away_Wins=("Result", lambda x: (x == "Away Win").sum()),
        Draws=("Result", lambda x: (x == "Draw").sum())
    )
    .reset_index()
)

season_data["Home Win %"] = (
    season_data["Home_Wins"] / season_data["Matches"] * 100
)
season_data["Away Win %"] = (
    season_data["Away_Wins"] / season_data["Matches"] * 100
)

fig3 = px.line(
    season_data,
    x="season",
    y=["Home Win %", "Away Win %"],
    markers=True,
    color_discrete_sequence=["#00D68F", "#3B82F6"]
)

fig3.update_layout(
    paper_bgcolor="#111C2E",
    plot_bgcolor="#111C2E",
    font_color="#F1F5F9",
    xaxis_title="Season",
    yaxis_title="Win Percentage (%)"
)

st.plotly_chart(fig3, use_container_width=True)

st.subheader("Season-wise Statistics")

st.dataframe(
    season_data.round(2),
    use_container_width=True,
    hide_index=True
)

st.success(
    f"Home teams won {home_rate:.2f}% of matches in the selected data."
)

st.info(
    "Home win percentage is a descriptive statistic. "
    "It does not by itself prove that home advantage caused the result."
)

st.caption("Source: OpenLigaDB JSON files")
