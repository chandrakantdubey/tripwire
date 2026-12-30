CREATE TABLE IF NOT EXISTS series (
    series_id VARCHAR PRIMARY KEY,
    event VARCHAR NOT NULL,
    stage VARCHAR NOT NULL,
    scheduled_start TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS teams (
    team_id VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS games (
    game_id VARCHAR PRIMARY KEY,
    series_id VARCHAR NOT NULL,
    game_number INTEGER NOT NULL,
    map VARCHAR NOT NULL,
    patch VARCHAR,
    min_x DOUBLE,
    min_y DOUBLE,
    max_x DOUBLE,
    max_y DOUBLE,
    team1_id VARCHAR NOT NULL,
    team2_id VARCHAR NOT NULL,
    team1_score INTEGER NOT NULL,
    team2_score INTEGER NOT NULL,
    winner_team_id VARCHAR,
    low_rate BOOLEAN
);

CREATE TABLE IF NOT EXISTS rounds (
    game_id VARCHAR NOT NULL,
    round_no INTEGER NOT NULL,
    series_id VARCHAR NOT NULL,
    freeze_start TIMESTAMP,
    live_start TIMESTAMP NOT NULL,
    round_end TIMESTAMP,
    winner_team_id VARCHAR,
    plant_time_s DOUBLE,
    PRIMARY KEY (game_id, round_no)
);

CREATE TABLE IF NOT EXISTS round_teams (
    game_id VARCHAR NOT NULL,
    round_no INTEGER NOT NULL,
    team_id VARCHAR NOT NULL,
    side VARCHAR NOT NULL,
    loadout_value INTEGER,
    round_type VARCHAR NOT NULL,
    won BOOLEAN NOT NULL,
    PRIMARY KEY (game_id, round_no, team_id)
);

CREATE TABLE IF NOT EXISTS players (
    game_id VARCHAR NOT NULL,
    player_id VARCHAR NOT NULL,
    name VARCHAR NOT NULL,
    team_id VARCHAR NOT NULL,
    agent VARCHAR NOT NULL,
    PRIMARY KEY (game_id, player_id)
);

CREATE TABLE IF NOT EXISTS weapon_state (
    game_id VARCHAR NOT NULL,
    round_no INTEGER NOT NULL,
    player_id VARCHAR NOT NULL,
    team_id VARCHAR NOT NULL,
    has_operator BOOLEAN NOT NULL,
    start_x DOUBLE,
    start_y DOUBLE,
    PRIMARY KEY (game_id, round_no, player_id)
);

CREATE TABLE IF NOT EXISTS casts (
    game_id VARCHAR NOT NULL,
    round_no INTEGER NOT NULL,
    player_id VARCHAR NOT NULL,
    team_id VARCHAR NOT NULL,
    side VARCHAR NOT NULL,
    agent VARCHAR NOT NULL,
    ability VARCHAR NOT NULL,
    category VARCHAR,
    x DOUBLE NOT NULL,
    y DOUBLE NOT NULL,
    t_s DOUBLE NOT NULL,
    quality VARCHAR NOT NULL,
    zone INTEGER
);

CREATE TABLE IF NOT EXISTS engagements (
    game_id VARCHAR NOT NULL,
    round_no INTEGER NOT NULL,
    t_s DOUBLE NOT NULL,
    kind VARCHAR NOT NULL,
    attacker_id VARCHAR NOT NULL,
    victim_id VARCHAR NOT NULL,
    weapon VARCHAR,
    damage INTEGER,
    attacker_x DOUBLE,
    attacker_y DOUBLE,
    victim_x DOUBLE,
    victim_y DOUBLE,
    attacker_zone INTEGER
);

CREATE TABLE IF NOT EXISTS zones (
    map VARCHAR NOT NULL,
    zone INTEGER NOT NULL,
    cx DOUBLE NOT NULL,
    cy DOUBLE NOT NULL,
    weight INTEGER NOT NULL,
    label VARCHAR NOT NULL,
    PRIMARY KEY (map, zone)
);

CREATE TABLE IF NOT EXISTS spawns (
    map VARCHAR NOT NULL,
    side VARCHAR NOT NULL,
    x DOUBLE NOT NULL,
    y DOUBLE NOT NULL,
    PRIMARY KEY (map, side)
);
