import time
from nba_api.stats.endpoints import teamdashlineups
from nba_api.stats.static import teams
import pandas as pd
from database.supabase_init import supabase
# Example: Fetching 5-man lineup data 

def getAllTeams():
    teams_list = teams.get_teams()

    nba_teams_data = {
        team['abbreviation']: {
            'id': team['id'],
            'full_name': team['full_name'],
            'city': team['city'],
            'state': team['state'],
            'nickname': team['nickname']
        } 
        for team in teams_list
    }

    return nba_teams_data


def teamLineups(season: str, teamId: int, segment: str | None = None,
                min_threshold: float = 75, top_n: int | None = 10):
    lineups = teamdashlineups.TeamDashLineups(
        team_id=teamId,
        season=season,
        group_quantity='5',
        per_mode_detailed="PerGame",
        plus_minus="Y",
        season_segment_nullable=segment,
    )

    lineups_df = lineups.get_data_frames()[1]
    filtered_df = lineups_df.loc[lineups_df['MIN'] > min_threshold, ['GROUP_NAME', 'GP', 'MIN', 'PLUS_MINUS']]
    filtered_df = filtered_df.sort_values(by='MIN', ascending=False)
    if top_n is not None:
        filtered_df = filtered_df.head(top_n)
    return filtered_df


def abvtoId(abbreviation:str):
    nba_teams_data = getAllTeams()
    team_id = nba_teams_data[abbreviation]['id']
    return team_id

#print(teamLineups("2025-26", abvtoId("OKC")))

def addToSupabase(team: str, season: str):
    df = teamLineups(season, abvtoId(team))
    if df.empty:
        print(f"no qualifying lineups for {team} {season}, skipping")
        return
    df.rename(columns=str.lower, inplace=True)
    df = df.astype({"gp": int, "min": float, "plus_minus": float})
    df["team"] = team
    df["season"] = season
    rows = df.to_dict(orient="records")
    supabase.table("lineups").upsert(rows, on_conflict="team,group_name,season").execute()

team_abvs = {t['abbreviation']: t['id'] for t in teams.get_teams()}
"""total = 0
for abv in team_abvs:
    df = teamLineups("2025-26", abvtoId(abv))
    time.sleep(0.6)
    total += len(df)
print(total)"""
#print(team_abvs)
def addTeamstoSupabase(teams):
    for team in teams:
        print(f'adding {team} to the supabase')
        addToSupabase(team, "2025-26")
        time.sleep(0.6)
#addTeamstoSupabase(team_abvs)

def scoreLineups(df: pd.DataFrame) -> pd.DataFrame:
    def norm(s):
        if s.max() == s.min():
            return pd.Series(0.5, index=s.index)
        return (s - s.min()) / (s.max() - s.min())

    df = df.copy()
    df["normalized_min"] = df.groupby("team")["min"].transform(norm)
    df["normalized_plus_minus"] = df.groupby("team")["plus_minus"].transform(norm)
    df["score"] = 0.6 * df["normalized_min"] + 0.4 * df["normalized_plus_minus"]
    df[["normalized_min", "normalized_plus_minus", "score"]] = df[["normalized_min", "normalized_plus_minus", "score"]].round(2)
    return df


def rankLineups():
    res = supabase.table("lineups").select("*").execute()
    df = pd.DataFrame(res.data)
    if df.empty:
        print("no lineups in db, skipping")
        return

    df = scoreLineups(df)

    out = df[["team", "season", "group_name", "gp", "min", "plus_minus",
              "normalized_min", "normalized_plus_minus", "score"]]
    out = out.astype({"gp": int, "min": float, "plus_minus": float,
                      "normalized_min": float, "normalized_plus_minus": float, "score": float})
    rows = out.to_dict(orient="records")
    supabase.table("lineups").upsert(rows, on_conflict="team,group_name,season").execute()
#rankLineups()
