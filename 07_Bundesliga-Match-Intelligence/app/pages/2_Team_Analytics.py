import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Team Analytics",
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
            data = json.load(f)

        for match in data:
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
                "away_goals": int(away_goals),
                "date": match.get("matchDateTimeUTC")
            })

    return pd.DataFrame(records)


st.title("📊 Team Analytics")
st.caption("Detailed team performance and match statistics")
st.divider()

c1, c2 = st.columns(2)

with c1:
    league = st.selectbox(
        "Select League",
        ["Bundesliga", "2. Bundesliga"]
    )

with c2:
    shortcut = "bl1" if league == "Bundesliga" else "bl2"
    matches = load_matches(shortcut)

    if matches.empty:
        st.warning("No completed match data available.")
        st.stop()

    seasons = sorted(
        matches["season"].dropna().astype(int).unique(),
        reverse=True
    )

    season = st.selectbox("Select Season", seasons)

matches = matches[
    matches["season"].astype(int) == int(season)
].copy()

if matches.empty:
    st.warning("No completed matches available for this season.")
    st.stop()

team_names = sorted(
    set(matches["home_team"]) | set(matches["away_team"])
)

selected_team = st.selectbox("Choose Team", team_names)

team_matches = matches[
    (matches["home_team"] == selected_team) |
    (matches["away_team"] == selected_team)
].copy()

team_matches["is_home"] = (
    team_matches["home_team"] == selected_team
)

team_matches["team_goals"] = team_matches.apply(
    lambda r: r["home_goals"] if r["is_home"]
    else r["away_goals"],
    axis=1
)

team_matches["opponent_goals"] = team_matches.apply(
    lambda r: r["away_goals"] if r["is_home"]
    else r["home_goals"],
    axis=1
)

team_matches["result"] = team_matches.apply(
    lambda r: "Win" if r["team_goals"] > r["opponent_goals"]
    else ("Draw" if r["team_goals"] == r["opponent_goals"] else "Loss"),
    axis=1
)

played = len(team_matches)
wins = int((team_matches["result"] == "Win").sum())
draws = int((team_matches["result"] == "Draw").sum())
losses = int((team_matches["result"] == "Loss").sum())

goals_for = int(team_matches["team_goals"].sum())
goals_against = int(team_matches["opponent_goals"].sum())
goal_difference = goals_for - goals_against
points = wins * 3 + draws

st.divider()
st.subheader(f"⚽ {selected_team}")

a, b, c, d = st.columns(4)
a.metric("Matches Played", played)
b.metric("Wins", wins)
c.metric("Points", points)
d.metric("Goal Difference", f"{goal_difference:+}")

a, b, c = st.columns(3)
a.metric("Goals Scored", goals_for)
b.metric("Goals Conceded", goals_against)
c.metric("Win Rate", f"{wins / played * 100:.1f}%" if played else "0%")

st.divider()
st.subheader("Performance Analysis")

left, right = st.columns(2)

with left:
    st.markdown("### Match Results")

    result_df = pd.DataFrame({
        "Result": ["Wins", "Draws", "Losses"],
        "Matches": [wins, draws, losses]
    })

    fig = px.pie(
        result_df,
        names="Result",
        values="Matches",
        hole=0.6,
        color="Result",
        color_discrete_map={
            "Wins": "#00D68F",
            "Draws": "#64748B",
            "Losses": "#EF4444"
        }
    )

    fig.update_layout(
        height=330,
        paper_bgcolor="#111C2E",
        font_color="#E2E8F0",
        margin=dict(t=25, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)

with right:
    st.markdown("### Goals Comparison")

    goal_df = pd.DataFrame({
        "Category": ["Goals Scored", "Goals Conceded"],
        "Goals": [goals_for, goals_against]
    })

    fig = px.bar(
        goal_df,
        x="Category",
        y="Goals",
        color="Category",
        text="Goals",
        color_discrete_map={
            "Goals Scored": "#00D68F",
            "Goals Conceded": "#EF4444"
        }
    )

    fig.update_layout(
        height=330,
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#E2E8F0",
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Home vs Away Performance")

home = team_matches[team_matches["is_home"]]
away = team_matches[~team_matches["is_home"]]

comparison = pd.DataFrame({
    "Venue": ["Home", "Away"],
    "Goals Scored": [
        int(home["team_goals"].sum()),
        int(away["team_goals"].sum())
    ],
    "Goals Conceded": [
        int(home["opponent_goals"].sum()),
        int(away["opponent_goals"].sum())
    ],
    "Wins": [
        int((home["result"] == "Win").sum()),
        int((away["result"] == "Win").sum())
    ]
})

st.dataframe(
    comparison,
    use_container_width=True,
    hide_index=True
)

st.divider()
st.subheader("Team Match History")

history = team_matches.copy()

history["Opponent"] = history.apply(
    lambda r: r["away_team"] if r["is_home"] else r["home_team"],
    axis=1
)

history["Score"] = (
    history["team_goals"].astype(int).astype(str)
    + " - "
    + history["opponent_goals"].astype(int).astype(str)
)

history["Venue"] = history["is_home"].map({
    True: "Home",
    False: "Away"
})

history["Date"] = pd.to_datetime(
    history["date"],
    errors="coerce",
    utc=True
)

history = history.sort_values("Date", ascending=False)

st.dataframe(
    history[
        ["Date", "Venue", "Opponent", "Score", "result"]
    ].rename(columns={"result": "Result"}),
    use_container_width=True,
    hide_index=True
)

st.caption("Source: OpenLigaDB JSON files")
