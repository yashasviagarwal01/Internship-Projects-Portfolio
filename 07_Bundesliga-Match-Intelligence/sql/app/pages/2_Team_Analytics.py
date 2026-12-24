
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(
    page_title="Team Analytics",
    page_icon="📊",
    layout="wide"
)

# HEADER
st.title("📊 Team Analytics")
st.caption("Detailed team performance and match statistics")
st.divider()

# FILTERS
c1, c2 = st.columns(2)

with c1:
    league = st.selectbox(
        "Select League",
        ["Bundesliga", "2. Bundesliga"]
    )

with c2:
    season = st.selectbox(
        "Select Season",
        list(range(2025, 2009, -1))
    )

shortcut = "bl1" if league == "Bundesliga" else "bl2"

# LOAD TEAMS
try:
    teams = pd.read_sql(
        text("SELECT team_id, team_name FROM dim_team ORDER BY team_name"),
        engine
    )

    matches = pd.read_sql(
        text("""
            SELECT
                home_team_id,
                away_team_id,
                home_goals_ft,
                away_goals_ft,
                kickoff_utc
            FROM fact_match
            WHERE league_shortcut = :league
              AND season_start_year = :season
              AND is_finished = TRUE
              AND home_goals_ft IS NOT NULL
              AND away_goals_ft IS NOT NULL
        """),
        engine,
        params={"league": shortcut, "season": season}
    )

except Exception as e:
    st.error("Database error")
    st.exception(e)
    st.stop()

if matches.empty:
    st.warning("No completed match data available for this season.")
    st.stop()

team_map = dict(zip(teams.team_id, teams.team_name))

matches["home_team"] = matches.home_team_id.map(team_map)
matches["away_team"] = matches.away_team_id.map(team_map)

team_names = sorted(
    set(matches.home_team.dropna()) |
    set(matches.away_team.dropna())
)

selected_team = st.selectbox("Choose Team", team_names)

# TEAM MATCHES
team_matches = matches[
    (matches.home_team == selected_team) |
    (matches.away_team == selected_team)
].copy()

team_matches["is_home"] = (
    team_matches.home_team == selected_team
)

team_matches["team_goals"] = team_matches.apply(
    lambda r: r.home_goals_ft if r.is_home
    else r.away_goals_ft,
    axis=1
)

team_matches["opponent_goals"] = team_matches.apply(
    lambda r: r.away_goals_ft if r.is_home
    else r.home_goals_ft,
    axis=1
)

team_matches["result"] = team_matches.apply(
    lambda r: "Win" if r.team_goals > r.opponent_goals
    else ("Draw" if r.team_goals == r.opponent_goals else "Loss"),
    axis=1
)

# KPI CALCULATIONS
played = len(team_matches)
wins = int((team_matches.result == "Win").sum())
draws = int((team_matches.result == "Draw").sum())
losses = int((team_matches.result == "Loss").sum())

goals_for = int(team_matches.team_goals.sum())
goals_against = int(team_matches.opponent_goals.sum())
goal_difference = goals_for - goals_against
points = wins * 3 + draws

# TEAM SUMMARY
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

# PERFORMANCE CHARTS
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

# HOME VS AWAY
st.divider()
st.subheader("Home vs Away Performance")

home = team_matches[team_matches.is_home]
away = team_matches[~team_matches.is_home]

comparison = pd.DataFrame({
    "Venue": ["Home", "Away"],
    "Goals Scored": [
        int(home.team_goals.sum()),
        int(away.team_goals.sum())
    ],
    "Goals Conceded": [
        int(home.opponent_goals.sum()),
        int(away.opponent_goals.sum())
    ],
    "Wins": [
        int((home.result == "Win").sum()),
        int((away.result == "Win").sum())
    ]
})

st.dataframe(
    comparison,
    use_container_width=True,
    hide_index=True
)

# MATCH HISTORY
st.divider()
st.subheader("Team Match History")

history = team_matches.copy()

history["Opponent"] = history.apply(
    lambda r: r.away_team if r.is_home else r.home_team,
    axis=1
)

history["Score"] = (
    history.team_goals.astype(int).astype(str)
    + " - "
    + history.opponent_goals.astype(int).astype(str)
)

history["Venue"] = history.is_home.map({
    True: "Home",
    False: "Away"
})

history["Date"] = pd.to_datetime(
    history.kickoff_utc,
    errors="coerce"
)

history = history.sort_values("Date", ascending=False)

st.dataframe(
    history[
        ["Date", "Venue", "Opponent", "Score", "result"]
    ].rename(columns={"result": "Result"}),
    use_container_width=True,
    hide_index=True
)
