import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px


# =============================================
# PAGE CONFIG
# =============================================

st.set_page_config(
    page_title="Bundesliga Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "raw"


# =============================================
# DARK THEME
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
footer, #MainMenu {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# =============================================
# LOAD JSON DATA
# =============================================

@st.cache_data
def load_matches():

    records = []

    files = sorted(DATA_DIR.glob("*.json"))

    if not files:
        raise FileNotFoundError(
            f"No JSON files found in {DATA_DIR}"
        )

    for file in files:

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
                    key=lambda x: x.get("resultOrderID", 0)
                )

            if final_result is None:
                continue

            home_goals = final_result.get("pointsTeam1")
            away_goals = final_result.get("pointsTeam2")

            if home_goals is None or away_goals is None:
                continue

            team1 = match.get("team1") or {}
            team2 = match.get("team2") or {}
            group = match.get("group") or {}

            records.append({
                "league_shortcut": match.get("leagueShortcut"),
                "season_start_year": match.get("leagueSeason"),
                "matchday": group.get("groupOrderID"),
                "home_team": team1.get("teamName", "Unknown"),
                "away_team": team2.get("teamName", "Unknown"),
                "home_team_id": team1.get("teamId"),
                "away_team_id": team2.get("teamId"),
                "home_goals_ft": int(home_goals),
                "away_goals_ft": int(away_goals),
                "kickoff_utc": match.get("matchDateTimeUTC"),
                "goals": match.get("goals") or []
            })

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError("No completed match data found.")

    df["total_goals"] = (
        df["home_goals_ft"] + df["away_goals_ft"]
    )

    df["kickoff_utc"] = pd.to_datetime(
        df["kickoff_utc"],
        errors="coerce",
        utc=True
    )

    df["season_start_year"] = pd.to_numeric(
        df["season_start_year"],
        errors="coerce"
    )

    return df


# =============================================
# TOP SCORERS
# =============================================

def calculate_scorers(df):

    scorer_list = []

    for goals in df["goals"]:

        for goal in goals:

            name = goal.get("goalGetterName")

            if not name:
                continue

            if goal.get("isOwnGoal") is True:
                continue

            scorer_list.append(name)

    if not scorer_list:
        return pd.DataFrame(columns=["scorer_name", "goals"])

    return (
        pd.Series(scorer_list)
        .value_counts()
        .head(10)
        .rename_axis("scorer_name")
        .reset_index(name="goals")
    )


# =============================================
# LOAD DATA
# =============================================

try:
    matches = load_matches()
    scorers = calculate_scorers(matches)

except Exception as error:
    st.error("Unable to load Bundesliga JSON data.")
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
    st.write("OpenLigaDB JSON Files")
    st.write("Local Data Processing")

    st.divider()

    st.markdown("### COVERAGE")
    st.write("Bundesliga — BL1")
    st.write("2. Bundesliga — BL2")
    st.write("Seasons: 2010–2025")

    st.divider()

    st.markdown("### ANALYTICS")
    st.write("Match Statistics")
    st.write("Team Performance")
    st.write("Goal Scorers")
    st.write("League Comparison")

    st.divider()
    st.caption("FOOTBALL DATA ANALYTICS")


# =============================================
# HERO
# =============================================

st.caption("⚽ FOOTBALL ANALYTICS / DATA INTELLIGENCE")

st.title("BUNDESLIGA :green[INTELLIGENCE]")

st.markdown(
    "Match insights • Team performance • Predictive analytics"
)

st.caption("🟢 JSON DATA CONNECTED | OPENLIGADB")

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
        matches["season_start_year"].dropna().unique(),
        reverse=True
    )

    season = st.selectbox(
        "SELECT SEASON",
        ["All Seasons"] + [str(int(x)) for x in seasons]
    )


df = matches.copy()

if league == "Bundesliga":
    df = df[df["league_shortcut"] == "bl1"]

elif league == "2. Bundesliga":
    df = df[df["league_shortcut"] == "bl2"]

if season != "All Seasons":
    df = df[
        df["season_start_year"] == int(season)
    ]

if df.empty:
    st.warning("No data available for selected filters.")
    st.stop()

scorers = calculate_scorers(df)


# =============================================
# KPI CALCULATIONS
# =============================================

total_matches = len(df)
total_goals = int(df["total_goals"].sum())
avg_goals = df["total_goals"].mean()

home_wins = int(
    (df["home_goals_ft"] > df["away_goals_ft"]).sum()
)

draws = int(
    (df["home_goals_ft"] == df["away_goals_ft"]).sum()
)

away_wins = int(
    (df["home_goals_ft"] < df["away_goals_ft"]).sum()
)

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
        ["total_goals"].sum()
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

league_df["League"] = league_df["league_shortcut"].map({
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
    recent["home_goals_ft"].astype(int).astype(str)
    + " - "
    + recent["away_goals_ft"].astype(int).astype(str)
)

recent["Season"] = recent["season_start_year"].astype("Int64")

recent = recent[
    [
        "Season",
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
    "BUNDESLIGA MATCH INTELLIGENCE • "
    "OPENLIGADB • PYTHON • PANDAS • STREAMLIT"
)
