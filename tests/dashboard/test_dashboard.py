from app.dashboard.queries import summary
from conftest import login


def test_counts_tabs_and_empty_account(client, app):
    login(client)
    with app.app_context():
        counts = summary(1)
        assert counts == {"open": 2, "submitted": 3, "review": 2}
    for tab in ("reports", "submitted", "received"):
        assert client.get("/dashboard/?tab=" + tab).status_code == 200
    assert client.get("/dashboard/?tab=unknown").status_code == 400


def test_empty_account(client):
    login(client, "casey@virginia.edu")
    assert b"No reports yet" in client.get("/dashboard/").data
    assert b"No claims yet" in client.get("/dashboard/?tab=submitted").data
    assert b"No claims yet" in client.get("/dashboard/?tab=received").data
