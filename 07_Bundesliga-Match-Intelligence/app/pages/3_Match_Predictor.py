
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
import pandas as pd
import plotly.express as px
import math
from sqlalchemy import text
from src.db_connection import engine

st.set_page_config(page_title="Match Predictor", layout="wide")

st.title("⚽ Match Predictor")
st.caption("Elo-based football match prediction and probability analysis")

@st.cache_data(ttl=300)
def get_teams():
    return pd.read_sql(text("""
        SELECT team_id, team_name
        FROM dim_team
        ORDER BY team_name
    """), engine)

@st.cache_data(ttl=300)
def get_ratings():
    return pd.read_sql(text("""
        SELECT DISTINCT ON (e.team_id)
            e.team_id,
            e.rating_after
        FROM elo_rating e
        ORDER BY e.team_id, e.match_id DESC
    """), engine)

try:
    teams = get_teams()
    ratings = get_ratings()

    team_rating = dict(zip(
        ratings.team_id,
        ratings.rating_after.astype(float)
    ))

    st.markdown("### Select Match")

    c1, c2 = st.columns(2)

    with c1:
        home_team = st.selectbox(
            "Home Team",
            teams.team_name.tolist(),
            index=0
        )

    with c2:
        away_options = [
            t for t in teams.team_name.tolist()
            if t != home_team
        ]
        away_team = st.selectbox(
            "Away Team",
            away_options,
            index=0
        )

    home_id = int(
        teams.loc[teams.team_name == home_team, "team_id"].iloc[0]
    )
    away_id = int(
        teams.loc[teams.team_name == away_team, "team_id"].iloc[0]
    )

    home_rating = team_rating.get(home_id, 1500.0)
    away_rating = team_rating.get(away_id, 1500.0)

    st.divider()

    st.markdown("### Elo Rating Comparison")

    a, b = st.columns(2)

    a.metric(home_team, f"{home_rating:.1f}")
    b.metric(away_team, f"{away_rating:.1f}")

    # Elo expected score with 60-point home advantage
    home_expected = 1 / (
        1 + 10 ** ((away_rating - (home_rating + 60)) / 400)
    )

    away_expected = 1 - home_expected

    # Approximate draw probability based on Elo balance
    draw_probability = max(
        0.15,
        0.28 - abs(home_expected - 0.5) * 0.25
    )

    home_probability = (1 - draw_probability) * home_expected
    away_probability = (1 - draw_probability) * away_expected

    total = (
        home_probability +
        draw_probability +
        away_probability
    )

    home_probability = home_probability / total * 100
    draw_probability = draw_probability / total * 100
    away_probability = away_probability / total * 100

    st.divider()
    st.markdown("### Match Outcome Prediction")

    x, y, z = st.columns(3)

    x.metric("Home Win", f"{home_probability:.1f}%")
    y.metric("Draw", f"{draw_probability:.1f}%")
    z.metric("Away Win", f"{away_probability:.1f}%")

    prediction_data = pd.DataFrame({
        "Outcome": ["Home Win", "Draw", "Away Win"],
        "Probability": [
            home_probability,
            draw_probability,
            away_probability
        ]
    })

    fig = px.bar(
        prediction_data,
        x="Outcome",
        y="Probability",
        color="Outcome",
        text_auto=".1f",
        color_discrete_map={
            "Home Win": "#00D68F",
            "Draw": "#64748B",
            "Away Win": "#3B82F6"
        }
    )

    fig.update_layout(
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#F1F5F9",
        yaxis_title="Probability (%)",
        xaxis_title="Match Result",
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True)

    winner = prediction_data.loc[
        prediction_data.Probability.idxmax(), "Outcome"
    ]

    st.success(f"Highest predicted outcome: {winner}")

    st.info(
        "Note: These are approximate Elo-based probabilities, "
        "not calibrated probabilities from a trained prediction model. "
        "The latest stored Elo ratings are used."
    )

except Exception as e:
    st.error(f"Prediction page error: {e}")
