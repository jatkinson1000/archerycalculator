"""Check the Archery GB range warning on the calculator page."""

import pytest

from archerycalculator import create_app, db
from archerycalculator.calculator import _handicap_warning


def test_table_boundaries():
    """Both endpoints are valid, including when a decimal result is requested."""
    assert _handicap_warning("AGB", {"handicap": 0}) is None
    assert _handicap_warning("AGB", {"handicap": 150}) is None
    assert _handicap_warning("AGB", {"handicap": -1})
    assert _handicap_warning("AGB", {"handicap": 150, "decimal_handicap": 150.1})


@pytest.fixture
def client(tmp_path):
    """Build the form choices from a temporary database."""
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite")})
    with app.app_context():
        db.init_db()
    return app.test_client()


@pytest.mark.parametrize("route", ["/", "/old-calculator"])
@pytest.mark.parametrize(
    ("inputs", "warn"),
    [
        ({"scheme": "AGB", "score": 1}, True),
        ({"scheme": "AGB", "score": 1, "decimalHC": "y"}, True),
        ({"scheme": "AGB", "score": 560, "decimalHC": "y"}, False),
        ({"scheme": "AA", "score": 1, "decimalHC": "y"}, False),
    ],
)
def test_handicap_range(client, route, inputs, warn):
    """Warn only for out-of-range results under the current Archery GB scheme."""
    response = client.post(
        route,
        data={
            "bowstyle": "Recurve",
            "gender": "Open",
            "age": "Adult",
            "roundname": "Portsmouth",
            "diameter": 0,
            **inputs,
        },
    )
    page = response.get_data(as_text=True)
    assert "The <b>handicap</b>" in page
    assert ("The <b>decimal handicap</b>" in page) == ("decimalHC" in inputs)
    assert ("outside the Archery GB handicap range" in page) is warn
