import json
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Data Health", page_icon="🩺", layout="wide")

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "raw"

st.title("🩺 Data Health Centre")
st.caption("JSON data monitoring, completeness and quality overview")


@st.cache_data(ttl=300)
def load_data():
    files = sorted(DATA_DIR.glob("*.json"))
    file_summary = []
    all_matches = []
    errors = []

    for file in files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                records = json.load(f)

            if not isinstance(records, list):
                raise ValueError("JSON data is not a list")

            finished = 0
            missing_scores = 0
            missing_teams = 0

            for match in records:
                if not isinstance(match, dict):
                    continue

                all_matches.append(match)

                if not match.get("team1", {}).get("teamName") or not match.get("team2", {}).get("teamName"):
                    missing_teams += 1

                if match.get("matchIsFinished"):
                    finished += 1
                    results = match.get("matchResults", [])
                    final_result = next(
                        (r for r in results if r.get("resultTypeKind") == "After90Minutes"),
                        None
                    )

                    if final_result is None:
                        missing_scores += 1

            file_summary.append({
                "File": file.name,
                "League": file.name.split("_")[0].upper(),
                "Season": file.stem.split("_")[-1],
                "Records": len(records),
                "Finished Matches": finished,
                "Missing Scores": missing_scores,
                "Missing Teams": missing_teams,
                "Status": "PASS" if missing_scores == 0 and missing_teams == 0 else "WARNING"
            })

        except Exception as e:
            errors.append({
                "File": file.name,
                "Error": str(e)
            })

    return pd.DataFrame(file_summary), all_matches, errors


try:
    file_data, matches, errors = load_data()

    if not DATA_DIR.exists() or file_data.empty:
        st.error("No JSON data files found in data/raw.")
        st.stop()

    total = len(matches)
    finished = sum(1 for m in matches if m.get("matchIsFinished"))

    missing_scores = sum(
        row["Missing Scores"] for _, row in file_data.iterrows()
    )
    missing_teams = sum(
        row["Missing Teams"] for _, row in file_data.iterrows()
    )

    st.divider()
    st.subheader("Data Summary")

    a, b, c, d = st.columns(4)
    a.metric("JSON Files", len(file_data))
    b.metric("Total Matches", f"{total:,}")
    c.metric("Finished Matches", f"{finished:,}")
    d.metric("Data Errors", len(errors))

    st.divider()
    st.subheader("JSON File Records")

    left, right = st.columns([1.2, 1])

    with left:
        st.dataframe(
            file_data,
            use_container_width=True,
            hide_index=True
        )

    with right:
        fig = px.bar(
            file_data,
            x="File",
            y="Records",
            color="League",
            title="Matches Available Per File"
        )
        fig.update_layout(
            xaxis_title="JSON File",
            yaxis_title="Number of Matches",
            xaxis_tickangle=-45
        )
        st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.subheader("League-wise Data Quality")

    league_data = file_data.groupby("League", as_index=False).agg({
        "Records": "sum",
        "Finished Matches": "sum",
        "Missing Scores": "sum",
        "Missing Teams": "sum"
    })

    st.dataframe(
        league_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()
    st.subheader("Data Quality Checks")

    checks = pd.DataFrame([
        {
            "Check": "JSON files available",
            "Status": "PASS" if len(file_data) > 0 else "FAIL"
        },
        {
            "Check": "Match records available",
            "Status": "PASS" if total > 0 else "FAIL"
        },
        {
            "Check": "Finished matches available",
            "Status": "PASS" if finished > 0 else "FAIL"
        },
        {
            "Check": "Finished match scores complete",
            "Status": "PASS" if missing_scores == 0 else "WARNING"
        },
        {
            "Check": "Team names complete",
            "Status": "PASS" if missing_teams == 0 else "WARNING"
        },
        {
            "Check": "JSON files readable",
            "Status": "PASS" if len(errors) == 0 else "FAIL"
        }
    ])

    st.dataframe(checks, use_container_width=True, hide_index=True)

    if missing_scores:
        st.warning(f"{missing_scores:,} finished matches have missing full-time scores.")
    else:
        st.success("All finished matches have full-time scores.")

    if missing_teams:
        st.warning(f"{missing_teams:,} matches have missing team names.")

    if errors:
        st.error("Some JSON files could not be read.")
        st.dataframe(pd.DataFrame(errors), use_container_width=True)

    st.info(
        "Data Health checks are performed directly on the JSON files. "
        "No PostgreSQL or external database connection is required."
    )

except Exception as e:
    st.error(f"Data Health error: {e}")
