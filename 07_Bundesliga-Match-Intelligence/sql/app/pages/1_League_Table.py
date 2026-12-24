
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(
    page_title="League Table | Bundesliga",
    page_icon="🏆",
    layout="wide"
)

st.title("🏆 League Table")
st.caption("Bundesliga standings and team performance")
st.divider()

league = st.selectbox(
    "Select League",
    ["Bundesliga", "2. Bundesliga"]
)

season = st.selectbox(
    "Select Season",
    list(range(2025, 2009, -1))
)

shortcut = "bl1" if league == "Bundesliga" else "bl2"

query = text("""
WITH results AS (
    SELECT
        home_team_id AS team_id,
        home_goals_ft AS gf,
        away_goals_ft AS ga,
        CASE WHEN home_goals_ft > away_goals_ft THEN 3
             WHEN home_goals_ft = away_goals_ft THEN 1
             ELSE 0 END AS points,
        CASE WHEN home_goals_ft > away_goals_ft THEN 1 ELSE 0 END AS won,
        CASE WHEN home_goals_ft = away_goals_ft THEN 1 ELSE 0 END AS drawn,
        CASE WHEN home_goals_ft < away_goals_ft THEN 1 ELSE 0 END AS lost
    FROM fact_match
    WHERE league_shortcut = :league
      AND season_start_year = :season
      AND is_finished = TRUE
      AND home_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        away_team_id AS team_id,
        away_goals_ft AS gf,
        home_goals_ft AS ga,
        CASE WHEN away_goals_ft > home_goals_ft THEN 3
             WHEN away_goals_ft = home_goals_ft THEN 1
             ELSE 0 END AS points,
        CASE WHEN away_goals_ft > home_goals_ft THEN 1 ELSE 0 END AS won,
        CASE WHEN away_goals_ft = home_goals_ft THEN 1 ELSE 0 END AS drawn,
        CASE WHEN away_goals_ft < home_goals_ft THEN 1 ELSE 0 END AS lost
    FROM fact_match
    WHERE league_shortcut = :league
      AND season_start_year = :season
      AND is_finished = TRUE
      AND away_goals_ft IS NOT NULL
)
SELECT
    t.team_name AS "Team",
    COUNT(*) AS "Played",
    SUM(r.won) AS "Won",
    SUM(r.drawn) AS "Drawn",
    SUM(r.lost) AS "Lost",
    SUM(r.gf) AS "GF",
    SUM(r.ga) AS "GA",
    SUM(r.gf-r.ga) AS "GD",
    SUM(r.points) AS "Points"
FROM results r
JOIN dim_team t ON t.team_id = r.team_id
GROUP BY t.team_name
ORDER BY "Points" DESC, "GD" DESC, "GF" DESC
""")

try:
    df = pd.read_sql(
        query,
        engine,
        params={"league": shortcut, "season": season}
    )

    if df.empty:
        st.warning("No completed match data available.")
    else:
        first, second, third = st.columns(3)

        first.metric("Teams", len(df))
        second.metric("Matches Played", int(df["Played"].sum() / 2))
        third.metric("Total Goals", int(df["GF"].sum()))

        df.index = range(1, len(df) + 1)
        df.index.name = "Position"

        st.subheader(f"{league} — {season}/{str(season+1)[-2:]}")
        st.dataframe(
            df,
            use_container_width=True,
            height=650
        )

except Exception as e:
    st.error("Unable to load league table.")
    st.exception(e)
