
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(page_title="Home Advantage Lab", layout="wide")

st.title("🏟️ Home Advantage Lab")
st.caption("Does playing at home really provide an advantage?")

@st.cache_data(ttl=300)
def load_matches():
    return pd.read_sql(text("""
        SELECT league_shortcut, season_start_year,
               home_goals_ft, away_goals_ft
        FROM fact_match
        WHERE is_finished = TRUE
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
    """), engine)

try:
    df = load_matches()

    c1, c2 = st.columns(2)

    with c1:
        league = st.selectbox(
            "Select League",
            ["All Leagues", "bl1", "bl2"],
            format_func=lambda x: {
                "All Leagues": "All Leagues",
                "bl1": "Bundesliga",
                "bl2": "2. Bundesliga"
            }[x]
        )

    with c2:
        season = st.selectbox(
            "Select Season",
            ["All Seasons"] + sorted(
                df.season_start_year.unique().tolist(),
                reverse=True
            )
        )

    if league != "All Leagues":
        df = df[df.league_shortcut == league]

    if season != "All Seasons":
        df = df[df.season_start_year == int(season)]

    if df.empty:
        st.warning("No match data available.")
        st.stop()

    df["Result"] = df.apply(
        lambda r: "Home Win" if r.home_goals_ft > r.away_goals_ft
        else "Away Win" if r.home_goals_ft < r.away_goals_ft
        else "Draw",
        axis=1
    )

    total = len(df)
    home = int((df.Result == "Home Win").sum())
    draws = int((df.Result == "Draw").sum())
    away = int((df.Result == "Away Win").sum())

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
                df.home_goals_ft.mean(),
                df.away_goals_ft.mean()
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
        df.groupby("season_start_year")
        .agg(
            Matches=("Result", "count"),
            Home_Wins=("Result", lambda x: (x == "Home Win").sum()),
            Away_Wins=("Result", lambda x: (x == "Away Win").sum()),
            Draws=("Result", lambda x: (x == "Draw").sum())
        )
        .reset_index()
    )

    season_data["Home Win %"] = (
        season_data.Home_Wins / season_data.Matches * 100
    )
    season_data["Away Win %"] = (
        season_data.Away_Wins / season_data.Matches * 100
    )

    fig3 = px.line(
        season_data,
        x="season_start_year",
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
        f"Home teams won {home_rate:.2f}% of the matches in the selected data."
    )

    st.info(
        "Home win percentage is a descriptive statistic. "
        "It does not by itself prove that home advantage caused the result."
    )

except Exception as e:
    st.error(f"Home Advantage page error: {e}")
