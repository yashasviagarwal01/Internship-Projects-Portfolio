import json
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="League Table | Bundesliga",
    page_icon="🏆",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "raw"


@st.cache_data
def load_matches(shortcut):
    records = []

    files = sorted(DATA_DIR.glob(f"{shortcut}_*.json"))

    for file in files:
        with open(file, "r", encoding="utf-8") as f:
            matches = json.load(f)

        for match in matches:
            if not match.get("matchIsFinished"):
                continue

            results = match.get("matchResults") or []

            final_result = next(
                (
                    result for result in results
                    if result.get("resultTypeKind") == "After90Minutes"
                ),
                None
            )

            if final_result is None:
                continue

            home_goals = final_result.get("pointsTeam1")
            away_goals = final_result.get("pointsTeam2")

            if home_goals is None or away_goals is None:
                continue

            team1 = match.get("team1") or {}
            team2 = match.get("team2") or {}

            records.append({
                "season": match.get("leagueSeason"),
                "home_team": team1.get("teamName", "Unknown"),
                "away_team": team2.get("teamName", "Unknown"),
                "home_goals": int(home_goals),
                "away_goals": int(away_goals)
            })

    return pd.DataFrame(records)


st.title("🏆 League Table")
st.caption("Bundesliga standings and team performance")
st.divider()

league = st.selectbox(
    "Select League",
    ["Bundesliga", "2. Bundesliga"]
)

shortcut = "bl1" if league == "Bundesliga" else "bl2"

matches = load_matches(shortcut)

if matches.empty:
    st.error("No completed match data found.")
    st.stop()

seasons = sorted(
    matches["season"].dropna().astype(int).unique(),
    reverse=True
)

season = st.selectbox("Select Season", seasons)

df = matches[matches["season"] == season].copy()

if df.empty:
    st.warning("No completed matches available for this season.")
    st.stop()

standings = {}

def add_result(team, gf, ga):
    if team not in standings:
        standings[team] = {
            "Played": 0,
            "Won": 0,
            "Drawn": 0,
            "Lost": 0,
            "GF": 0,
            "GA": 0,
            "Points": 0
        }

    row = standings[team]
    row["Played"] += 1
    row["GF"] += gf
    row["GA"] += ga

    if gf > ga:
        row["Won"] += 1
        row["Points"] += 3
    elif gf == ga:
        row["Drawn"] += 1
        row["Points"] += 1
    else:
        row["Lost"] += 1


for _, match in df.iterrows():
    add_result(
        match["home_team"],
        match["home_goals"],
        match["away_goals"]
    )

    add_result(
        match["away_team"],
        match["away_goals"],
        match["home_goals"]
    )

table = pd.DataFrame.from_dict(standings, orient="index")
table.index.name = "Team"
table = table.reset_index()

table["GD"] = table["GF"] - table["GA"]

table = table.sort_values(
    ["Points", "GD", "GF"],
    ascending=False
).reset_index(drop=True)

table.insert(0, "Position", range(1, len(table) + 1))

first, second, third = st.columns(3)

first.metric("Teams", len(table))
second.metric("Matches Played", len(df))
third.metric("Total Goals", int(table["GF"].sum()))

st.divider()

st.subheader(f"{league} — {season}/{str(season + 1)[-2:]}")

st.dataframe(
    table,
    use_container_width=True,
    height=650,
    hide_index=True
)

st.caption("Source: OpenLigaDB JSON files | Standings calculated using match results.")
