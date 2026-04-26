# NBA Lineup Ranker

Fetches NBA 5-man lineup data per team, scores each lineup using a weighted min-max normalization (60% minutes, 40% plus/minus), and persists the results to Supabase. Includes a FastAPI endpoint for querying scored lineups and a Jupyter notebook for validating the model across the All-Star break.

## Features

- Pulls per-team 5-man lineup stats from `nba_api`
- Per-team min-max normalization on minutes played and plus/minus
- Weighted score: `0.6 * normalized_min + 0.4 * normalized_plus_minus`
- Persists raw stats and computed scores to Supabase
- FastAPI endpoint to query lineups by team and season
- Notebook to compare pre- vs post-All-Star rankings as a model-validation tool

## Tech stack

- Python 3.13
- `nba_api` for stats ingestion
- `pandas` for transformations
- `supabase-py` for storage
- `fastapi` + `uvicorn` for the API
- `jupyter` + `matplotlib` for analysis

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install nba_api pandas supabase python-dotenv fastapi uvicorn jupyter matplotlib
```

Create a `.env` in the project root:

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key
```

Use the **service role** key for server-side writes. The anon key will hit RLS errors on insert.

## Database schema

Run in the Supabase SQL Editor (see [src/database/schema.sql](src/database/schema.sql)):

```sql
create table if not exists lineups (
    id bigserial primary key,
    team text not null,
    season text not null,
    group_name text not null,
    gp integer not null,
    min numeric not null,
    plus_minus numeric not null,
    normalized_min numeric,
    normalized_plus_minus numeric,
    score numeric,
    constraint lineups_team_group_season_key unique (team, group_name, season)
);
```

## Usage

### Populate lineup data for all teams

```python
from src.main import addTeamstoSupabase, team_abvs
addTeamstoSupabase(team_abvs)
```

This loops over all 30 teams, fetches their top-10 lineups (by total minutes, threshold > 75), and upserts to Supabase. Takes ~30s due to a 0.6s rate-limit delay between teams.

### Compute and store scores

```python
from src.main import rankLineups
rankLineups()
```

Reads every row from `lineups`, normalizes per team, computes the weighted score, and upserts the three score columns back.

### Run the API

```bash
cd src
uvicorn api.api:app --reload
```

Open `http://localhost:8000/docs` for Swagger UI.

Endpoints:
- `GET /lineups` — all lineups, optional `?team=OKC&season=2025-26` filters

### Pre vs Post All-Star analysis

Open [allstar_analysis.ipynb](allstar_analysis.ipynb) in VSCode (Jupyter extension) or Jupyter:

```bash
jupyter notebook allstar_analysis.ipynb
```

The notebook fetches both halves of the season, scores each independently, merges on `(team, group_name)`, and produces:
- League-wide Pearson correlation between pre- and post-All-Star scores
- Per-team breakdown table (overlap count, mean scores, per-team correlation)
- Color-coded scatter plot — every team in its own color, points labeled by team abbreviation

A high correlation (~0.7+) means your ranking model is consistent across the break. A low correlation suggests rotations shifted significantly (trades, injuries) or the score formula is noisy.

## Project structure

```
.
├── src/
│   ├── main.py                 # data fetching, scoring, Supabase upserts
│   ├── api/
│   │   └── api.py              # FastAPI app
│   └── database/
│       ├── supabase_init.py    # Supabase client
│       └── schema.sql          # table definitions
├── allstar_analysis.ipynb      # pre/post All-Star validation notebook
└── README.md
```

## Tuning

`teamLineups(season, team_id, segment, min_threshold, top_n)` in [src/main.py](src/main.py):
- `min_threshold` (default `75`) — minimum total minutes a lineup must play to be included
- `top_n` (default `10`) — keep only the top N lineups by minutes; pass `None` for no cap
- `segment` — `"Pre All-Star"`, `"Post All-Star"`, or `None` for full season

Score weights are hard-coded in `scoreLineups()`. Adjust the `0.6 * ... + 0.4 * ...` line to rebalance.
