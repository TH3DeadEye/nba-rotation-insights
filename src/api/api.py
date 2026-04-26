from fastapi import FastAPI, HTTPException
from database.supabase_init import supabase
app = FastAPI()

@app.get("/lineups")
def list_lineups(team: str | None = None, season: str | None = None):
    query = supabase.table("lineups").select("*").order('score', desc=True)
    if team: query = query.eq("team", team)
    if season: query = query.eq("season", season)

    return query.execute().data


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)