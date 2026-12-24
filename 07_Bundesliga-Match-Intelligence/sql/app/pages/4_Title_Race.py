
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(page_title="Title Race", layout="wide")

st.title("🏆 Bundesliga Title Race")
st.caption("Monte Carlo season simulation and championship probabilities")

@st.cache_data(ttl=300)
def get_available_seasons():
    return pd.read_sql(text("""
        SELECT DISTINCT league_shortcut, season_start_year
        FROM sim_results
        ORDER BY season_start_year DESC
    """), engine)

@st.cache_data(ttl=300)
def get_simulation(league, season):
    return pd.read_sql(text("""
        SELECT
            t.team_name AS team,
            s.as_of_matchday,
            s.expected_points,
            s.p_title,
            s.p_top4,
            s.p_relegation,
            s.n_sims,
            s.run_at
        FROM sim_results s
        JOIN dim_team t ON t.team_id = s.team_id
        WHERE s.league_shortcut = :league
          AND s.season_start_year = :season
          AND s.run_at = (
              SELECT MAX(run_at)
              FROM sim_results
              WHERE league_shortcut = :league
                AND season_start_year = :season
          )
        ORDER BY s.p_title DESC
    """), engine, params={"league": league, "season": int(season)})

try:
    available = get_available_seasons()

    if available.empty:
        st.warning("No season simulation results found. Run the season simulation first.")
        st.stop()

    c1, c2 = st.columns(2)

    with c1:
        league = st.selectbox(
            "Select League",
            available.league_shortcut.unique().tolist(),
            format_func=lambda x: "Bundesliga" if x == "bl1" else "2. Bundesliga"
        )

    seasons = available[
        available.league_shortcut == league
    ].season_start_year.tolist()

    with c2:
        season = st.selectbox("Select Season", seasons)

    df = get_simulation(league, season)

    if df.empty:
        st.warning("No simulation results available.")
        st.stop()

    df["p_title"] = pd.to_numeric(df["p_title"], errors="coerce")
    df["p_top4"] = pd.to_numeric(df["p_top4"], errors="coerce")
    df["expected_points"] = pd.to_numeric(
        df["expected_points"], errors="coerce"
    )

    # Convert probability to percentage if stored between 0 and 1
    for col in ["p_title", "p_top4"]:
        if df[col].max() <= 1:
            df[col] = df[col] * 100

    df = df.sort_values("p_title", ascending=False).reset_index(drop=True)

    st.divider()

    leader = df.iloc[0]
    a, b, c = st.columns(3)

    a.metric("Title Favourite", leader["team"])
    b.metric("Title Probability", f'{leader["p_title"]:.1f}%')
    c.metric("Simulation Runs", f'{int(leader["n_sims"].max()):,}')

    st.divider()

    st.subheader("Championship Probability")

    fig = px.bar(
        df,
        x="team",
        y="p_title",
        color="p_title",
        color_continuous_scale=["#1E3A5F", "#00D68F"],
        text_auto=".1f"
    )
    fig.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        xaxis_title="Team",
        yaxis_title="Title Probability (%)",
        coloraxis_showscale=False
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top 4 Qualification Chances")

    top4 = df.sort_values("p_top4", ascending=False)

    fig2 = px.bar(
        top4,
        x="team",
        y="p_top4",
        color="p_top4",
        color_continuous_scale=["#1E3A5F", "#3B82F6"],
        text_auto=".1f"
    )
    fig2.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        xaxis_title="Team",
        yaxis_title="Top 4 Probability (%)",
        coloraxis_showscale=False
    )
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Expected Points Comparison")

    fig3 = px.bar(
        df.sort_values("expected_points", ascending=False),
        x="team",
        y="expected_points",
        color_discrete_sequence=["#00D68F"]
    )
    fig3.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        xaxis_title="Team",
        yaxis_title="Expected Points"
    )
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Complete Simulation Results")

    display = df[[
        "team",
        "expected_points",
        "p_title",
        "p_top4",
        "p_relegation",
        "n_sims",
        "as_of_matchday"
    ]].copy()

    display.columns = [
        "Team", "Expected Points", "Title %",
        "Top 4 %", "Relegation %", "Simulations",
        "Current Matchday"
    ]

    st.dataframe(
        display.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "Simulation probabilities are based on the stored Monte Carlo results. "
        "The current project simulation uses a simplified model; "
        "relegation probability is currently not implemented."
    )

except Exception as e:
    st.error(f"Title Race page error: {e}")
