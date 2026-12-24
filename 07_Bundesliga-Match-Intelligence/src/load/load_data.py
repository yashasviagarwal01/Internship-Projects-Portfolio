
import json
import sys
from pathlib import Path
from sqlalchemy import text

# Add src folder to Python path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db_connection import engine

RAW_DIR = Path("data/raw")

# 1. League table
league_sql = text("""
INSERT INTO dim_league (league_shortcut, league_name, tier)
VALUES (:shortcut, :name, :tier)
ON CONFLICT (league_shortcut) DO NOTHING
""")

# 2. Team table
team_sql = text("""
INSERT INTO dim_team (team_id, team_name, short_name, icon_url)
VALUES (:id, :name, :short, :icon)
ON CONFLICT (team_id) DO UPDATE SET
team_name = EXCLUDED.team_name,
short_name = EXCLUDED.short_name,
icon_url = EXCLUDED.icon_url
""")

# 3. Venue table
venue_sql = text("""
INSERT INTO dim_venue (venue_id, city, stadium)
VALUES (:id, :city, :stadium)
ON CONFLICT (venue_id) DO NOTHING
""")

# 4. Match table
match_sql = text("""
INSERT INTO fact_match (
    match_id, league_shortcut, season_start_year, matchday,
    kickoff_utc, home_team_id, away_team_id,
    home_goals_ht, away_goals_ht,
    home_goals_ft, away_goals_ft,
    is_finished, attendance, venue_id, last_update_utc
)
VALUES (
    :match_id, :league, :season, :matchday,
    :kickoff, :home_id, :away_id,
    :ht_home, :ht_away, :ft_home, :ft_away,
    :finished, :attendance, :venue_id, :updated
)
ON CONFLICT (match_id) DO UPDATE SET
    home_goals_ht = EXCLUDED.home_goals_ht,
    away_goals_ht = EXCLUDED.away_goals_ht,
    home_goals_ft = EXCLUDED.home_goals_ft,
    away_goals_ft = EXCLUDED.away_goals_ft,
    is_finished = EXCLUDED.is_finished
""")

# 5. Goal table
goal_sql = text("""
INSERT INTO fact_goal (
    goal_id, match_id, minute, scorer_id, scorer_name,
    score_home_after, score_away_after,
    is_penalty, is_own_goal, is_overtime
)
VALUES (
    :goal_id, :match_id, :minute, :scorer_id, :scorer_name,
    :home_score, :away_score,
    :penalty, :own_goal, :overtime
)
ON CONFLICT (goal_id) DO NOTHING
""")

total_matches = 0
total_goals = 0
skipped_goals = 0

# Start database transaction
with engine.begin() as conn:

    # Read all 32 JSON files
    for file in sorted(RAW_DIR.glob("*.json")):

        league = file.name.split("_")[0]
        season = int(file.stem.split("_")[1])
        tier = 1 if league == "bl1" else 2

        with open(file, "r", encoding="utf-8") as f:
            matches = json.load(f)

        for match in matches:

            # League
            league_name = match.get("leagueName") or (
                "1. Bundesliga" if tier == 1 else "2. Bundesliga"
            )

            conn.execute(league_sql, {
                "shortcut": league,
                "name": league_name,
                "tier": tier
            })

            # Teams
            home = match.get("team1") or {}
            away = match.get("team2") or {}

            for team in [home, away]:

                if team.get("teamId") is not None:

                    conn.execute(team_sql, {
                        "id": team["teamId"],
                        "name": team.get("teamName") or "Unknown",
                        "short": team.get("shortName"),
                        "icon": team.get("teamIconUrl")
                    })

            # Venue
            location = match.get("location") or {}
            venue_id = location.get("locationID")

            if venue_id is not None:

                conn.execute(venue_sql, {
                    "id": venue_id,
                    "city": location.get("locationCity"),
                    "stadium": location.get("locationStadium")
                })

            # Half-time and full-time scores
            halftime = next(
                (
                    r for r in match.get("matchResults", [])
                    if r.get("resultTypeID") == 1
                ),
                None
            )

            fulltime = next(
                (
                    r for r in match.get("matchResults", [])
                    if r.get("resultTypeID") == 2
                ),
                None
            )

            # Match record
            conn.execute(match_sql, {
                "match_id": match["matchID"],
                "league": league,
                "season": season,
                "matchday": (match.get("group") or {}).get("groupOrderID"),
                "kickoff": (
                    match.get("matchDateTimeUTC")
                    or match.get("matchDateTime")
                ),
                "home_id": home.get("teamId"),
                "away_id": away.get("teamId"),
                "ht_home": (
                    halftime.get("pointsTeam1") if halftime else None
                ),
                "ht_away": (
                    halftime.get("pointsTeam2") if halftime else None
                ),
                "ft_home": (
                    fulltime.get("pointsTeam1") if fulltime else None
                ),
                "ft_away": (
                    fulltime.get("pointsTeam2") if fulltime else None
                ),
                "finished": match.get("matchIsFinished", False),
                "attendance": match.get("numberOfViewers"),
                "venue_id": venue_id,
                "updated": match.get("lastUpdateDateTime")
            })

            total_matches += 1

            # Goal records
            for goal in match.get("goals", []):

                if goal.get("goalID") is None:
                    skipped_goals += 1
                    continue

                # Skip records with missing score values
                if (
                    goal.get("scoreTeam1") is None
                    or goal.get("scoreTeam2") is None
                ):
                    skipped_goals += 1
                    continue

                conn.execute(goal_sql, {
                    "goal_id": goal["goalID"],
                    "match_id": match["matchID"],
                    "minute": goal.get("matchMinute"),
                    "scorer_id": goal.get("goalGetterID"),
                    "scorer_name": goal.get("goalGetterName") or None,
                    "home_score": goal["scoreTeam1"],
                    "away_score": goal["scoreTeam2"],
                    "penalty": goal.get("isPenalty", False),
                    "own_goal": goal.get("isOwnGoal", False),
                    "overtime": goal.get("isOvertime", False)
                })

                total_goals += 1

        print(f"Processed: {file.name} | Matches: {len(matches)}")

# Final report
print("\n" + "=" * 40)
print("DATA LOADING COMPLETED!")
print("=" * 40)
print("Matches processed:", total_matches)
print("Goals processed:", total_goals)
print("Incomplete goals skipped:", skipped_goals)
print("=" * 40)
