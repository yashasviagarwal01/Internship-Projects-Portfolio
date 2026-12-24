
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(page_title="Data Health", layout="wide")

st.title("🩺 Data Health Centre")
st.caption("Database monitoring, completeness and quality overview")

@st.cache_data(ttl=300)
def get_counts():
    tables = [
        "dim_league",
        "dim_team",
        "dim_venue",
        "fact_match",
        "fact_goal",
        "elo_rating",
        "sim_results"
    ]

    result = []

    with engine.connect() as conn:
        for table in tables:
            count = conn.execute(
                text(f"SELECT COUNT(*) FROM {table}")
            ).scalar()

            result.append({
                "Table": table,
                "Records": count
            })

    return pd.DataFrame(result)


@st.cache_data(ttl=300)
def get_match_quality():
    return pd.read_sql(text("""
        SELECT
            COUNT(*) AS total_matches,
            COUNT(*) FILTER (
                WHERE is_finished=TRUE
            ) AS finished_matches,
            COUNT(*) FILTER (
                WHERE home_goals_ft IS NULL
                   OR away_goals_ft IS NULL
            ) AS missing_scores,
            COUNT(*) FILTER (
                WHERE attendance IS NULL OR attendance=0
            ) AS missing_attendance
        FROM fact_match
    """), engine)


@st.cache_data(ttl=300)
def get_league_quality():
    return pd.read_sql(text("""
        SELECT
            league_shortcut AS league,
            COUNT(*) AS total_matches,
            COUNT(*) FILTER (
                WHERE home_goals_ft IS NOT NULL
                  AND away_goals_ft IS NOT NULL
            ) AS matches_with_scores,
            COUNT(*) FILTER (
                WHERE home_goals_ft IS NULL
                   OR away_goals_ft IS NULL
            ) AS missing_scores
        FROM fact_match
        GROUP BY league_shortcut
        ORDER BY league_shortcut
    """), engine)


@st.cache_data(ttl=300)
def get_goal_quality():
    return pd.read_sql(text("""
        SELECT
            COUNT(*) AS total_goals,
            COUNT(*) FILTER (
                WHERE minute IS NULL
            ) AS missing_minutes,
            COUNT(*) FILTER (
                WHERE scorer_name IS NULL
            ) AS missing_scorers
        FROM fact_goal
    """), engine)


try:
    table_data = get_counts()
    quality = get_match_quality()
    league_data = get_league_quality()
    goal_data = get_goal_quality()

    total = int(quality.iloc[0]["total_matches"])
    finished = int(quality.iloc[0]["finished_matches"])
    missing_scores = int(quality.iloc[0]["missing_scores"])
    missing_attendance = int(quality.iloc[0]["missing_attendance"])

    st.divider()
    st.subheader("Database Summary")

    a, b, c, d = st.columns(4)

    a.metric("Total Matches", f"{total:,}")
    b.metric("Finished Matches", f"{finished:,}")
    c.metric("Missing Scores", f"{missing_scores:,}")
    d.metric("Missing Attendance", f"{missing_attendance:,}")

    st.divider()
    st.subheader("Database Table Records")

    left, right = st.columns([1.2, 1])

    with left:
        st.dataframe(
            table_data,
            use_container_width=True,
            hide_index=True
        )

    with right:
        fig = px.bar(
            table_data,
            x="Table",
            y="Records",
            color="Records",
            color_continuous_scale=["#1E3A5F", "#00D68F"]
        )
        fig.update_layout(
            paper_bgcolor="#111C2E",
            plot_bgcolor="#111C2E",
            font_color="#F1F5F9",
            xaxis_title="Database Table",
            yaxis_title="Number of Records",
            coloraxis_showscale=False
        )
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("League-wise Data Quality")

    st.dataframe(
        league_data,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Goal Data Quality")

    st.dataframe(
        goal_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("Data Quality Status")

    checks = [
        {
            "Check": "Match records available",
            "Status": "PASS" if total > 0 else "FAIL"
        },
        {
            "Check": "Finished matches available",
            "Status": "PASS" if finished > 0 else "FAIL"
        },
        {
            "Check": "Match scores complete",
            "Status": "PASS" if missing_scores == 0 else "WARNING"
        },
        {
            "Check": "Attendance data complete",
            "Status": "PASS" if missing_attendance == 0 else "WARNING"
        }
    ]

    checks_df = pd.DataFrame(checks)

    st.dataframe(
        checks_df,
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "Missing attendance and missing scores are reported separately. "
        "A missing value is not automatically treated as zero."
    )

    if missing_scores > 0:
        st.warning(
            f"{missing_scores:,} matches have incomplete full-time scores."
        )
    else:
        st.success("All match scores are available.")

except Exception as e:
    st.error(f"Data Health error: {e}")
