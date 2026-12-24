
import sys
from pathlib import Path
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db_connection import engine

# Elo model settings
INITIAL_RATING = 1500
HOME_ADVANTAGE = 60
K_FACTOR = 20

# Fetch completed matches
query = text("""
    SELECT
        match_id,
        league_shortcut,
        season_start_year,
        kickoff_utc,
        home_team_id,
        away_team_id,
        home_goals_ft,
        away_goals_ft
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL
    ORDER BY kickoff_utc, match_id
""")

# Save ratings
insert_sql = text("""
    INSERT INTO elo_rating
    (team_id, match_id, rating_before, rating_after, k_factor)
    VALUES
    (:team_id, :match_id, :before, :after, :k)
    ON CONFLICT (team_id, match_id)
    DO UPDATE SET
        rating_before = EXCLUDED.rating_before,
        rating_after = EXCLUDED.rating_after,
        k_factor = EXCLUDED.k_factor
""")

ratings = {}
total_matches = 0

with engine.begin() as conn:

    matches = conn.execute(query).mappings().all()

    for match in matches:

        home_id = match["home_team_id"]
        away_id = match["away_team_id"]

        home_rating = ratings.get(home_id, INITIAL_RATING)
        away_rating = ratings.get(away_id, INITIAL_RATING)

        home_goals = match["home_goals_ft"]
        away_goals = match["away_goals_ft"]

        # Expected result
        expected_home = 1 / (
            1 + 10 ** (
                (away_rating - home_rating - HOME_ADVANTAGE) / 400
            )
        )

        expected_away = 1 - expected_home

        # Actual result
        if home_goals > away_goals:
            actual_home = 1
            actual_away = 0
        elif home_goals < away_goals:
            actual_home = 0
            actual_away = 1
        else:
            actual_home = 0.5
            actual_away = 0.5

        # Goal difference multiplier
        goal_difference = abs(home_goals - away_goals)

        if goal_difference <= 1:
            multiplier = 1
        else:
            multiplier = 1 + 0.5 * (goal_difference - 1)

        k = K_FACTOR * multiplier

        # Updated ratings
        new_home_rating = (
            home_rating + k * (actual_home - expected_home)
        )

        new_away_rating = (
            away_rating + k * (actual_away - expected_away)
        )

        # Store home team rating
        conn.execute(insert_sql, {
            "team_id": home_id,
            "match_id": match["match_id"],
            "before": home_rating,
            "after": new_home_rating,
            "k": k
        })

        # Store away team rating
        conn.execute(insert_sql, {
            "team_id": away_id,
            "match_id": match["match_id"],
            "before": away_rating,
            "after": new_away_rating,
            "k": k
        })

        ratings[home_id] = new_home_rating
        ratings[away_id] = new_away_rating

        total_matches += 1

print("ELO MODEL COMPLETED!")
print("Matches processed:", total_matches)
print("Teams rated:", len(ratings))
print("Initial rating:", INITIAL_RATING)
print("Home advantage:", HOME_ADVANTAGE)
print("K factor:", K_FACTOR)
