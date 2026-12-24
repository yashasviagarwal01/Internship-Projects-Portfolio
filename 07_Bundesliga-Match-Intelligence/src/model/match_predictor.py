
import sys
from pathlib import Path
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from db_connection import engine

HOME_ADVANTAGE = 60

# Get latest completed match
query = text("""
    SELECT
        h.team_name AS home_team,
        a.team_name AS away_team,
        m.home_team_id,
        m.away_team_id
    FROM fact_match m
    JOIN dim_team h ON h.team_id = m.home_team_id
    JOIN dim_team a ON a.team_id = m.away_team_id
    WHERE m.is_finished = TRUE
      AND m.home_goals_ft IS NOT NULL
      AND m.away_goals_ft IS NOT NULL
    ORDER BY m.kickoff_utc DESC
    LIMIT 1
""")

# Get latest Elo rating for a team
rating_query = text("""
    SELECT rating_after
    FROM elo_rating
    WHERE team_id = :team_id
    ORDER BY match_id DESC
    LIMIT 1
""")

with engine.connect() as conn:

    match = conn.execute(query).mappings().first()

    if not match:
        raise ValueError("No completed match found in database.")

    home_rating = conn.execute(
        rating_query,
        {"team_id": match["home_team_id"]}
    ).scalar()

    away_rating = conn.execute(
        rating_query,
        {"team_id": match["away_team_id"]}
    ).scalar()

    # Convert Decimal values into float
    home_rating = float(home_rating or 1500)
    away_rating = float(away_rating or 1500)

# Calculate probabilities
difference = home_rating + HOME_ADVANTAGE - away_rating

home_expected = 1 / (1 + 10 ** (-difference / 400))

# Simplified draw probability estimate
draw_probability = 0.25 * (
    1 - abs(home_expected - 0.5) * 2
)

home_probability = home_expected * (1 - draw_probability)
away_probability = (1 - home_expected) * (1 - draw_probability)

# Display results
print("\n================================")
print(" BUNDESLIGA MATCH PREDICTOR")
print("================================")

print("\nHome Team:", match["home_team"])
print("Away Team:", match["away_team"])

print("\nElo Ratings:")
print("Home Elo:", round(home_rating, 2))
print("Away Elo:", round(away_rating, 2))

print("\nMatch Prediction:")
print("Home Win:", round(home_probability * 100, 2), "%")
print("Draw:", round(draw_probability * 100, 2), "%")
print("Away Win:", round(away_probability * 100, 2), "%")

print("\n================================")
print(" Prediction Completed Successfully")
print("================================")
