import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Title Race",
    page_icon="🏆",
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
            result = next(
                (r for r in results
                 if r.get("resultTypeKind") == "After90Minutes"),
                None
            )

            if result is None and results:
                result = max(
                    results,
                    key=lambda r: r.get("resultOrderID", 0)
                )

            if result is None:
                continue

            hg = result.get("pointsTeam1")
            ag = result.get("pointsTeam2")

            if hg is None or ag is None:
                continue

            records.append({
                "season": match.get("leagueSeason"),
                "home_team": (match.get("team1") or {}).get(
                    "teamName", "Unknown"
                ),
                "away_team": (match.get("team2") or {}).get(
                    "teamName", "Unknown"
                ),
                "home_goals": int(hg),
                "away_goals": int(ag)
            })

    return pd.DataFrame(records)


def calculate_table(matches):
    standings = {}

    def add_result(team, gf, ga):
        if team not in standings:
            standings[team] = {
                "Played": 0, "Won": 0, "Drawn": 0,
                "Lost": 0, "GF": 0, "GA": 0, "Points": 0
            }

        row = standings[team]
        row["Played"] += 1
        row["GF"] += gf
        row["GA"] += ga

        if gf > ga:
            row["Won"] += 1
            row["Points"] += 3
        elif gf == ga:
            row["Drawn"] += 1
            row["Points"] += 1
        else:
            row["Lost"] += 1

    for _, match in matches.iterrows():
        add_result(
            match["home_team"],
            match["home_goals"],
            match["away_goals"]
        )
        add_result(
            match["away_team"],
            match["away_goals"],
            match["home_goals"]
        )

    table = pd.DataFrame.from_dict(standings, orient="index")
    table.index.name = "Team"
    table = table.reset_index()
    table["GD"] = table["GF"] - table["GA"]

    table = table.sort_values(
        ["Points", "GD", "GF"],
        ascending=False
    ).reset_index(drop=True)

    table.insert(0, "Position", range(1, len(table) + 1))
    return table


st.title("🏆 Bundesliga Title Race")
st.caption("Season standings and championship race analysis")
st.divider()

c1, c2 = st.columns(2)

with c1:
    league = st.selectbox(
        "Select League",
        ["Bundesliga", "2. Bundesliga"]
    )

shortcut = "bl1" if league == "Bundesliga" else "bl2"
matches = load_matches(shortcut)

if matches.empty:
    st.warning("No match data available.")
    st.stop()

seasons = sorted(
    matches["season"].dropna().astype(int).unique(),
    reverse=True
)

with c2:
    season = st.selectbox("Select Season", seasons)

season_matches = matches[
    matches["season"].astype(int) == int(season)
].copy()

if season_matches.empty:
    st.warning("No completed matches found for this season.")
    st.stop()

df = calculate_table(season_matches)

st.divider()

leader = df.iloc[0]
a, b, c = st.columns(3)

a.metric("Current Leader", leader["Team"])
b.metric("Leader Points", int(leader["Points"]))
c.metric("Teams", len(df))

st.caption(
    f"Based on {len(season_matches):,} completed matches "
    f"from the {season}/{str(season + 1)[-2:]} season."
)

st.divider()
st.subheader("Championship Race — Points Comparison")

fig = px.bar(
    df,
    x="Team",
    y="Points",
    color="Points",
    color_continuous_scale=["#1E3A5F", "#00D68F"],
    text="Points"
)

fig.update_layout(
    paper_bgcolor="#111C2E",
    plot_bgcolor="#111C2E",
    font_color="#F1F5F9",
    xaxis_title="Team",
    yaxis_title="Points",
    coloraxis_showscale=False
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("Top 4 Teams")

top4 = df.head(4).copy()

fig2 = px.bar(
    top4,
    x="Team",
    y="Points",
    color="Team",
    text="Points"
)

fig2.update_layout(
    paper_bgcolor="#111C2E",
    plot_bgcolor="#111C2E",
    font_color="#F1F5F9",
    xaxis_title="Team",
    yaxis_title="Points",
    showlegend=False
)

st.plotly_chart(fig2, use_container_width=True)

st.subheader("Goal Difference Comparison")

fig3 = px.bar(
    df.sort_values("GD", ascending=False),
    x="Team",
    y="GD",
    color="GD",
    color_continuous_scale=["#EF4444", "#00D68F"],
    text="GD"
)

fig3.update_layout(
    paper_bgcolor="#111C2E",
    plot_bgcolor="#111C2E",
    font_color="#F1F5F9",
    xaxis_title="Team",
    yaxis_title="Goal Difference",
    coloraxis_showscale=False
)

st.plotly_chart(fig3, use_container_width=True)

st.subheader("Complete League Standings")

st.dataframe(
    df,
    use_container_width=True,
    hide_index=True
)

st.info(
    "Standings are calculated directly from completed match results. "
    "They show actual points, wins, draws, losses and goal difference, "
    "not simulated championship probabilities."
)

st.caption("Source: OpenLigaDB JSON files")
