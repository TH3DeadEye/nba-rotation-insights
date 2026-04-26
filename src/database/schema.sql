update table lineups (
    id bigserial primary key,
    team text not null,
    season text not null,
    group_name text not null,
    normalized_min numeric not null,
    normalized_plus_minus numeric not null,
    score numeric not null,
    constraint score_team_group_season_key unique (team, group_name, season)
);
