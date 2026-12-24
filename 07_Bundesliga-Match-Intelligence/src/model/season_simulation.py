
import sys
from pathlib import Path

import numpy as np
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db_connection import engine

N_SIMULATIONS = 10000
LEAGUE = "bl1"
SEASON = 2025
AS_OF_MATCHDAY = 0

np.random.seed(42)

# Get teams and their current Elo ratings
team_query = text("""
    SELECT
        t.team_id,
        t.team_name,
        COALESCE(
            (
                SELECT e.rating_after
                FROM elo_rating e
                JOIN fact_match fm ON fm.match_id = e.match_id
                WHERE e.team_id = t.team_id
                  AND fm.league_shortcut = :league
                  AND fm.season_start_year = :season
                ORDER BY fm.kickoff_utc DESC, fm.match_id DESC
                LIMIT 1
            ), 1500
        ) AS elo
    FROM dim_team t
    WHERE EXISTS (
        SELECT 1
        FROM fact_match m
        WHERE m.league_shortcut = :league
          AND m.season_start_year = :season
          AND (m.home_team_id = t.team_id OR m.away_team_id = t.team_id)
    )
    ORDER BY t.team_name
""")

# Get remaining fixtures
fixture_query = text("""
    SELECT
        home_team_id,
        away_team_id
    FROM fact_match
    WHERE league_shortcut = :league
      AND season_start_year = :season
      AND (is_finished = FALSE
           OR home_goals_ft IS NULL
           OR away_goals_ft IS NULL)
    ORDER BY kickoff_utc
""")

with engine.connect() as conn:
    teams = conn.execute(
        team_query,
        {"league": LEAGUE, "season": SEASON}
    ).mappings().all()

    fixtures = conn.execute(
        fixture_query,
        {"league": LEAGUE, "season": SEASON}
    ).mappings().all()

if not teams:
    raise ValueError("No teams found for selected season.")

team_ids = [row["team_id"] for row in teams]
team_names = [row["team_name"] for row in teams]
ratings = np.array([float(row["elo"]) for row in teams])

team_index = {team_id: i for i, team_id in enumerate(team_ids)}

# Current points from completed matches
points_query = text("""
    SELECT
        team_id,
        SUM(points) AS points
    FROM (
        SELECT
            home_team_id AS team_id,
            CASE
                WHEN home_goals_ft > away_goals_ft THEN 3
                WHEN home_goals_ft = away_goals_ft THEN 1
                ELSE 0
            END AS points
        FROM fact_match
        WHERE league_shortcut = :league
          AND season_start_year = :season
          AND is_finished = TRUE
          AND home_goals_ft IS NOT NULL

        UNION ALL

        SELECT
            away_team_id AS team_id,
            CASE
                WHEN away_goals_ft > home_goals_ft THEN 3
                WHEN away_goals_ft = home_goals_ft THEN 1
                ELSE 0
            END AS points
        FROM fact_match
        WHERE league_shortcut = :league
          AND season_start_year = :season
          AND is_finished = TRUE
          AND home_goals_ft IS NOT NULL
    ) results
    GROUP BY team_id
""")

with engine.connect() as conn:
    point_rows = conn.execute(
        points_query,
        {"league": LEAGUE, "season": SEASON}
    ).mappings().all()

current_points = np.zeros(len(team_ids))

for row in point_rows:
    if row["team_id"] in team_index:
        current_points[team_index[row["team_id"]]] = row["points"]

# Prepare remaining fixtures
home_indices = []
away_indices = []

for fixture in fixtures:
    if (
        fixture["home_team_id"] in team_index
        and fixture["away_team_id"] in team_index
    ):
        home_indices.append(team_index[fixture["home_team_id"]])
        away_indices.append(team_index[fixture["away_team_id"]])

home_indices = np.array(home_indices, dtype=int)
away_indices = np.array(away_indices, dtype=int)

# Simulate remaining matches using Elo probabilities
simulation_points = np.tile(current_points, (N_SIMULATIONS, 1))

for home, away in zip(home_indices, away_indices):

    difference = ratings[home] + 60 - ratings[away]

    home_probability = 1 / (1 + 10 ** (-difference / 400))

    draw_probability = 0.25 * (
        1 - abs(home_probability - 0.5) * 2
    )

    home_win_probability = home_probability * (1 - draw_probability)
    away_win_probability = (1 - home_probability) * (1 - draw_probability)

    random_values = np.random.random(N_SIMULATIONS)

    home_wins = random_values < home_win_probability
    draws = (
        (random_values >= home_win_probability)
        & (random_values < home_win_probability + draw_probability)
    )
    away_wins = ~(home_wins | draws)

    simulation_points[:, home] += (
        3 * home_wins.astype(int) + draws.astype(int)
    )

    simulation_points[:, away] += (
        3 * away_wins.astype(int) + draws.astype(int)
    )

# Calculate final standings for each simulation
rankings = np.argsort(-simulation_points, axis=1)

title_counts = np.zeros(len(team_ids))
top4_counts = np.zeros(len(team_ids))

for simulation in rankings:
    title_counts[simulation[0]] += 1
    top4_counts[simulation[:4]] += 1

expected_points = simulation_points.mean(axis=0)
title_probability = title_counts / N_SIMULATIONS
top4_probability = top4_counts / N_SIMULATIONS

# Save results
insert_query = text("""
    INSERT INTO sim_results (
        league_shortcut,
        season_start_year,
        as_of_matchday,
        team_id,
        expected_points,
        p_title,
        p_top4,
        p_relegation,
        n_sims,
        run_at
    )
    VALUES (
        :league,
        :season,
        :matchday,
        :team_id,
        :expected_points,
        :p_title,
        :p_top4,
        :p_relegation,
        :n_sims,
        NOW()
    )
    ON CONFLICT (
        league_shortcut,
        season_start_year,
        as_of_matchday,
        team_id
    )
    DO UPDATE SET
        expected_points = EXCLUDED.expected_points,
        p_title = EXCLUDED.p_title,
        p_top4 = EXCLUDED.p_top4,
        p_relegation = EXCLUDED.p_relegation,
        n_sims = EXCLUDED.n_sims,
        run_at = NOW()
""")

with engine.begin() as conn:
    for i, team_id in enumerate(team_ids):
        conn.execute(insert_query, {
            "league": LEAGUE,
            "season": SEASON,
            "matchday": AS_OF_MATCHDAY,
            "team_id": team_id,
            "expected_points": float(expected_points[i]),
            "p_title": float(title_probability[i]),
            "p_top4": float(top4_probability[i]),
            "p_relegation": 0.0,
            "n_sims": N_SIMULATIONS
        })

print("\nMONTE CARLO SIMULATION COMPLETED")
print("League:", LEAGUE)
print("Season:", SEASON)
print("Simulations:", N_SIMULATIONS)
print("Remaining matches:", len(home_indices))

print("\nTOP 10 TITLE CONTENDERS")
for i in np.argsort(-title_probability)[:10]:
    print(
        team_names[i],
        "| Expected Points:", round(expected_points[i], 2),
        "| Title Chance:", round(title_probability[i] * 100, 2), "%",
        "| Top 4 Chance:", round(top4_probability[i] * 100, 2), "%"
    )
