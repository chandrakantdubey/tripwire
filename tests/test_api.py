import pytest
from fastapi.testclient import TestClient

from tests.synthetic_db import MAP, TEAM, add_cast, make_db
from tripwire.api.app import create_app


@pytest.fixture
def client(tmp_path):
    path = tmp_path / "t.duckdb"
    con = make_db(rounds=40, path=str(path))
    for rnd in range(1, 21):
        add_cast(con, rnd, 2, 8.0, x=8000, y=8000, half=20)
    for rnd in range(1, 31):
        con.execute(
            "INSERT INTO weapon_state VALUES ('g1', ?, 'p1', '10', true, 1000, 1000)", [rnd]
        )
    con.execute(
        "INSERT INTO engagements VALUES ('g1', 1, 12.0, 'kill', 'p1', 'q1', 'operator', NULL, "
        "5000, 5000, 0, 0, 1)"
    )
    con.close()
    return TestClient(create_app(path))


def assert_has_counts(body):
    for key in ("n_rounds", "n_matches", "n_events"):
        assert key in body and isinstance(body[key], int)


@pytest.mark.parametrize(
    "url",
    [
        "/api/meta",
        "/api/teams",
        f"/api/maps?team_id={TEAM}",
        f"/api/brief?team_id={TEAM}&map={MAP}&side=attacker",
        f"/api/utility?team_id={TEAM}&map={MAP}&category=placeable",
        f"/api/utility/evidence?team_id={TEAM}&map={MAP}&category=placeable&zone=2",
        f"/api/operator?team_id={TEAM}&map={MAP}",
        f"/api/operator/evidence?team_id={TEAM}&map={MAP}",
        f"/api/selfscout?team_id={TEAM}&map={MAP}",
        f"/api/outline?map={MAP}",
    ],
)
def test_every_response_carries_counts(client, url):
    response = client.get(url)
    assert response.status_code == 200, response.text
    assert_has_counts(response.json())


def test_utility_response_shape(client):
    body = client.get(f"/api/utility?team_id={TEAM}&map={MAP}&category=placeable").json()
    zone = body["zones"][0]
    assert zone["zone"] == 2 and zone["usage"]["successes"] == 20
    assert {"value", "ci_low", "ci_high", "confidence", "total"} <= set(zone["usage"])
    assert body["bounds"]["max_x"] == 10000


def test_evidence_matches_sidebar_counts(client):
    base = f"team_id={TEAM}&map={MAP}&category=placeable"
    usage = client.get(f"/api/utility?{base}").json()["zones"][0]
    evidence = client.get(f"/api/utility/evidence?{base}&zone={usage['zone']}").json()
    assert len(evidence["rounds"]) == usage["usage"]["successes"]


def test_operator_response_has_no_raw_events(client):
    body = client.get(f"/api/operator?team_id={TEAM}&map={MAP}").json()
    assert "engagements" not in body
    assert body["engagement_bins"] == [{"window": 0, "x": 4800.0, "y": 4800.0, "count": 1}]


def test_unknown_team_is_404(client):
    assert client.get("/api/maps?team_id=nope").status_code == 404


def test_invalid_parameters_are_rejected(client):
    base = f"team_id={TEAM}&map={MAP}"
    assert client.get(f"/api/utility?{base}&category=bogus").status_code == 422
    assert client.get(f"/api/brief?{base}&side=middle").status_code == 422
    assert client.get(f"/api/utility?{base}&category=placeable&t_from=-1").status_code == 422


def test_teams_flag_cloud9(client):
    teams = {t["name"]: t for t in client.get("/api/teams").json()["teams"]}
    assert teams["Alpha"]["is_cloud9"] is False
    assert teams["Alpha"]["n_rounds"] == 40
