
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(page_title="Model Report Card", layout="wide")

st.title("📊 Model Report Card")
st.caption("Elo rating system and model performance overview")

@st.cache_data(ttl=300)
def load_elo():
    return pd.read_sql(text("""
        SELECT
            e.team_id,
            t.team_name,
            e.match_id,
            e.rating_before,
            e.rating_after,
            e.k_factor
        FROM elo_rating e
        JOIN dim_team t ON t.team_id=e.team_id
        ORDER BY e.match_id
    """), engine)

try:
    df = load_elo()

    if df.empty:
        st.warning("No Elo rating records found.")
        st.stop()

    df["rating_after"] = pd.to_numeric(
        df["rating_after"], errors="coerce"
    )
    df["rating_before"] = pd.to_numeric(
        df["rating_before"], errors="coerce"
    )

    total_records = len(df)
    unique_teams = df.team_id.nunique()
    average_rating = df.rating_after.mean()

    latest = (
        df.sort_values("match_id")
        .groupby("team_id")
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
    st.subheader("Top 10 Teams by Latest Stored Elo")

    top10 = latest.head(10).copy()

    fig = px.bar(
        top10.sort_values("rating_after"),
        x="rating_after",
        y="team_name",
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

        df["rating_change"] = (
            df.rating_after - df.rating_before
        )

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

    display = top10[[
        "team_name", "rating_after", "match_id"
    ]].copy()

    display.columns = ["Team", "Latest Stored Elo", "Match ID"]

    st.dataframe(
        display.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.info(
        "This page reports stored Elo ratings. "
        "It does not calculate predictive accuracy, Brier score, "
        "or calibration metrics. Those require out-of-sample predictions "
        "compared with actual match outcomes."
    )

except Exception as e:
    st.error(f"Model report error: {e}")
