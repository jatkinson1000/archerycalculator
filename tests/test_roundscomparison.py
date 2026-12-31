"""Exercise round comparisons with a temporary database of real rounds."""

import re

import pytest

from archerycalculator import create_app, db


@pytest.fixture
def client(tmp_path):
    """Return a test client with a populated rounds database."""
    app = create_app({"TESTING": True, "DATABASE": tmp_path / "rounds.sqlite"})
    with app.app_context():
        db.init_db()
    return app.test_client()


def test_switch_to_handicap(client):
    """The round selector can be cleared before comparing by handicap."""
    page = client.get("/extras/roundscomparison")
    assert 'data-allow-clear="true"' in page.text
    for field in ("score", "roundname", "handicap"):
        tag = re.search(rf'<[^>]+name="{field}"[^>]*>', page.text)
        assert tag and "required" not in tag.group()


@pytest.mark.parametrize(
    ("inputs", "score"),
    [
        ({"score": "530", "roundname": "Portsmouth", "handicap": ""}, 530),
        ({"handicap": "0"}, 600),
        ({"handicap": "37", "score": "", "roundname": ""}, 562),
        ({"handicap": "37", "compound": "y"}, 545),
        ({"handicap": "150"}, 5),
    ],
)
def test_compare(client, inputs, score):
    """A handicap alone or a round and score should give comparable scores."""
    page = client.post("/extras/roundscomparison", data={"indoor": "y", **inputs})
    assert page.status_code == 200
    assert re.search(rf"<td>Portsmouth</td>\s*<td>{score}</td>", page.text)


@pytest.mark.parametrize(
    "inputs",
    [
        {"handicap": "-1"},
        {"handicap": "151"},
        {"handicap": "invalid"},
        {"handicap": "37", "score": "530", "roundname": "Portsmouth"},
        {"score": "0", "roundname": "Portsmouth"},
        {"score": "601", "roundname": "Portsmouth"},
        {"score": "530", "roundname": "Unknown round"},
        {"score": "530"},
        {"roundname": "Portsmouth"},
        {},
    ],
)
def test_invalid_input(client, inputs):
    """Reject invalid, mixed and incomplete inputs with a visible error."""
    page = client.post("/extras/roundscomparison", data={"indoor": "y", **inputs})
    assert page.status_code == 200
    assert "comparetable" not in page.text
    assert "class=errors" in page.text or 'style="color: red;"' in page.text


def test_missing_round_groups(client):
    """A handicap still requires at least one target group."""
    page = client.post("/extras/roundscomparison", data={"handicap": "37"})
    assert "Please select one or more groups" in page.text
    assert "comparetable" not in page.text
