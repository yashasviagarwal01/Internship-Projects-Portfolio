
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from src.db_connection import engine


# =============================================
# PAGE CONFIG
# =============================================

st.set_page_config(
    page_title="Bundesliga Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =============================================
# PROFESSIONAL DARK THEME
# =============================================

st.markdown("""
<style>
.stApp {
    background-color: #080F1D;
    color: #F1F5F9;
}
.block-container {
    max-width: 1500px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
[data-testid="stSidebar"] {
    background-color: #111C2E;
    border-right: 1px solid #263B55;
}
[data-testid="stSidebar"] .block-container {
    padding-top: 2rem;
}
[data-testid="stSidebar"] h2 {
    white-space: nowrap;
    font-size: 22px;
}
h1, h2, h3 {
    color: #F8FAFC !important;
}
.section-title {
    font-size: 19px;
    font-weight: 750;
    border-left: 4px solid #00D68F;
    padding-left: 12px;
    margin: 28px 0 18px 0;
}
.metric-card {
    background: #142238;
    border: 1px solid #29415C;
    border-radius: 12px;
    padding: 18px;
    min-height: 125px;
}
.metric-label {
    color: #9BAFC5;
    font-size: 12px;
    font-weight: 700;
}
.metric-value {
    color: #FFFFFF;
    font-size: 29px;
    font-weight: 800;
    margin-top: 12px;
}
.metric-note {
    color: #00D68F;
    font-size: 12px;
    margin-top: 5px;
}
div[data-testid="stPlotlyChart"] {
    background: #111C2E;
    border: 1px solid #263B55;
    border-radius: 12px;
    padding: 8px;
}
hr {
    border-color: #263B55;
}
footer {
    visibility: hidden;
}
#MainMenu {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# =============================================
# DATABASE
# =============================================

@st.cache_data(ttl=300)
def get_matches():

    query = text("""
        SELECT
            league_shortcut,
            season_start_year,
            matchday,
            home_team_id,
            away_team_id,
            home_goals_ft,
            away_goals_ft,
            kickoff_utc
        FROM fact_match
        WHERE is_finished = TRUE
          AND home_goals_ft IS NOT NULL
          AND away_goals_ft IS NOT NULL
    """)

    return pd.read_sql(query, engine)


@st.cache_data(ttl=300)
def get_teams():

    return pd.read_sql(
        text("SELECT team_id, team_name FROM dim_team"),
        engine
    )


@st.cache_data(ttl=300)
def get_scorers():

    query = text("""
        SELECT scorer_name, COUNT(*) AS goals
        FROM fact_goal
        WHERE scorer_name IS NOT NULL
          AND TRIM(scorer_name) <> ''
          AND (is_own_goal = FALSE OR is_own_goal IS NULL)
        GROUP BY scorer_name
        ORDER BY goals DESC
        LIMIT 10
    """)

    return pd.read_sql(query, engine)


try:
    matches = get_matches()
    teams = get_teams()
    scorers = get_scorers()

    if matches.empty:
        st.error("No completed matches available.")
        st.stop()

    team_map = dict(zip(teams.team_id, teams.team_name))

    matches["home_team"] = matches.home_team_id.map(team_map)
    matches["away_team"] = matches.away_team_id.map(team_map)

    matches["total_goals"] = (
        matches.home_goals_ft + matches.away_goals_ft
    )

except Exception as error:
    st.error("Database connection failed.")
    st.exception(error)
    st.stop()


# =============================================
# SIDEBAR
# =============================================

with st.sidebar:

    st.markdown("## ⚽ BUNDESLIGA")
    st.caption("MATCH INTELLIGENCE PLATFORM")
    st.divider()

    st.markdown("### DATA SOURCE")
    st.write("OpenLigaDB API")
    st.write("PostgreSQL Database")

    st.divider()

    st.markdown("### COVERAGE")
    st.write("Bundesliga — BL1")
    st.write("2. Bundesliga — BL2")
    st.write("Seasons: 2010–2025")

    st.divider()

    st.markdown("### ANALYTICS")
    st.write("Match Statistics")
    st.write("Team Performance")
    st.write("Elo Rating")
    st.write("Season Simulation")

    st.divider()
    st.caption("FOOTBALL DATA ANALYTICS")


# =============================================
# HERO SECTION - NATIVE STREAMLIT ONLY
# =============================================

st.caption("⚽ FOOTBALL ANALYTICS  /  DATA INTELLIGENCE")

st.title("BUNDESLIGA :green[INTELLIGENCE]")

st.markdown(
    "Match insights  •  Team performance  •  Predictive analytics"
)

st.caption("🟢 LIVE DATABASE  |  POSTGRESQL CONNECTED")

st.divider()


# =============================================
# FILTERS
# =============================================

st.markdown(
    '<div class="section-title">MATCH OVERVIEW</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:
    league = st.selectbox(
        "SELECT LEAGUE",
        ["All Leagues", "Bundesliga", "2. Bundesliga"]
    )

with col2:
    seasons = sorted(
        matches.season_start_year.dropna().unique(),
        reverse=True
    )

    season = st.selectbox(
        "SELECT SEASON",
        ["All Seasons"] + [str(int(x)) for x in seasons]
    )


df = matches.copy()

if league == "Bundesliga":
    df = df[df.league_shortcut == "bl1"]

elif league == "2. Bundesliga":
    df = df[df.league_shortcut == "bl2"]

if season != "All Seasons":
    df = df[df.season_start_year == int(season)]

if df.empty:
    st.warning("No data available for selected filters.")
    st.stop()


# =============================================
# KPI CALCULATIONS
# =============================================

total_matches = len(df)
total_goals = int(df.total_goals.sum())
avg_goals = df.total_goals.mean()

home_wins = int((df.home_goals_ft > df.away_goals_ft).sum())
draws = int((df.home_goals_ft == df.away_goals_ft).sum())
away_wins = int((df.home_goals_ft < df.away_goals_ft).sum())

home_rate = home_wins / total_matches * 100


# =============================================
# KPI CARDS
# =============================================

st.markdown(
    '<div class="section-title">KEY PERFORMANCE INDICATORS</div>',
    unsafe_allow_html=True
)

cards = [
    ("TOTAL MATCHES", f"{total_matches:,}", "Completed matches"),
    ("TOTAL GOALS", f"{total_goals:,}", "Goals scored"),
    ("AVG GOALS / MATCH", f"{avg_goals:.2f}", "Scoring average"),
    ("HOME WIN RATE", f"{home_rate:.1f}%", "Home victories")
]

columns = st.columns(4)

for col, item in zip(columns, cards):

    with col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">{item[0]}</div>
                <div class="metric-value">{item[1]}</div>
                <div class="metric-note">{item[2]}</div>
            </div>
            """,
            unsafe_allow_html=True
        )


# =============================================
# PERFORMANCE ANALYTICS
# =============================================

st.markdown(
    '<div class="section-title">PERFORMANCE ANALYTICS</div>',
    unsafe_allow_html=True
)

left, right = st.columns(2)

with left:

    st.subheader("Goals by Season")

    season_goals = (
        df.groupby("season_start_year", as_index=False)
        .total_goals.sum()
        .sort_values("season_start_year")
    )

    fig = px.area(
        season_goals,
        x="season_start_year",
        y="total_goals",
        markers=True,
        color_discrete_sequence=["#00D68F"]
    )

    fig.update_layout(
        height=330,
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#DCE6F1",
        xaxis_title="Season",
        yaxis_title="Goals",
        margin=dict(l=20, r=20, t=25, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)


with right:

    st.subheader("Match Result Distribution")

    result_df = pd.DataFrame({
        "Result": ["Home Win", "Draw", "Away Win"],
        "Matches": [home_wins, draws, away_wins]
    })

    fig = px.pie(
        result_df,
        names="Result",
        values="Matches",
        hole=0.62,
        color="Result",
        color_discrete_map={
            "Home Win": "#00D68F",
            "Draw": "#64748B",
            "Away Win": "#3B82F6"
        }
    )

    fig.update_layout(
        height=330,
        paper_bgcolor="#111C2E",
        font_color="#DCE6F1",
        margin=dict(l=20, r=20, t=25, b=20),
        legend_title_text=""
    )

    st.plotly_chart(fig, use_container_width=True)


# =============================================
# LEAGUE COMPARISON
# =============================================

st.markdown(
    '<div class="section-title">LEAGUE COMPARISON</div>',
    unsafe_allow_html=True
)

league_df = (
    df.groupby("league_shortcut")
    .agg(
        Matches=("total_goals", "count"),
        Goals=("total_goals", "sum"),
        Average_Goals=("total_goals", "mean")
    )
    .reset_index()
)

league_df["League"] = league_df.league_shortcut.map({
    "bl1": "Bundesliga",
    "bl2": "2. Bundesliga"
})

c1, c2 = st.columns(2)

with c1:

    st.dataframe(
        league_df[
            ["League", "Matches", "Goals", "Average_Goals"]
        ].round(2),
        use_container_width=True,
        hide_index=True
    )

with c2:

    fig = px.bar(
        league_df,
        x="League",
        y="Average_Goals",
        color="League",
        text_auto=".2f",
        color_discrete_map={
            "Bundesliga": "#00D68F",
            "2. Bundesliga": "#3B82F6"
        }
    )

    fig.update_layout(
        height=300,
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font_color="#DCE6F1",
        showlegend=False,
        xaxis_title="League",
        yaxis_title="Average Goals"
    )

    st.plotly_chart(fig, use_container_width=True)


# =============================================
# TOP SCORERS
# =============================================

st.markdown(
    '<div class="section-title">TOP 10 GOAL SCORERS</div>',
    unsafe_allow_html=True
)

if not scorers.empty:

    s1, s2 = st.columns([1, 1.5])

    with s1:

        display = scorers.copy()
        display.columns = ["Player", "Goals"]

        st.dataframe(
            display,
            use_container_width=True,
            hide_index=True
        )

    with s2:

        fig = px.bar(
            scorers.sort_values("goals"),
            x="goals",
            y="scorer_name",
            orientation="h",
            text="goals",
            color_discrete_sequence=["#00D68F"]
        )

        fig.update_layout(
            height=360,
            paper_bgcolor="#111C2E",
            plot_bgcolor="#111C2E",
            font_color="#DCE6F1",
            xaxis_title="Goals",
            yaxis_title="Player",
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

else:
    st.info("Scorer data is not available.")


# =============================================
# RECENT MATCHES
# =============================================

st.markdown(
    '<div class="section-title">RECENT MATCH RESULTS</div>',
    unsafe_allow_html=True
)

recent = df.sort_values(
    "kickoff_utc",
    ascending=False
).head(10).copy()

recent["Score"] = (
    recent.home_goals_ft.astype(int).astype(str)
    + " - "
    + recent.away_goals_ft.astype(int).astype(str)
)

recent = recent[
    [
        "season_start_year",
        "matchday",
        "home_team",
        "Score",
        "away_team"
    ]
]

recent.columns = [
    "Season",
    "Matchday",
    "Home Team",
    "Score",
    "Away Team"
]

st.dataframe(
    recent,
    use_container_width=True,
    hide_index=True
)


# =============================================
# FOOTER
# =============================================

st.divider()

st.caption(
    "BUNDESLIGA MATCH INTELLIGENCE  •  "
    "OPENLIGADB  •  PYTHON  •  POSTGRESQL  •  STREAMLIT"
)
