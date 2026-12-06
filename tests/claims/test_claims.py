from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from app.claims.services import decide
from app.db import all_rows, one
from conftest import login, post
from werkzeug.exceptions import HTTPException


def test_submit_validation_and_duplicate(client, app):
    login(client, "casey@virginia.edu")
    assert post(client, "/claims/items/1", {"message": "  "}).status_code == 400
    assert post(client, "/claims/items/1", {"message": "x" * 1001}).status_code == 400
    assert (
        post(
            client, "/claims/items/1", {"message": "I can identify the serial number."}
        ).status_code
        == 302
    )
    assert post(client, "/claims/items/1", {"message": "Again"}).status_code == 409
    assert (
        post(client, "/claims/items/2", {"message": "This is mine"}).status_code == 409
    )
    post(client, "/auth/logout")
    login(client)
    assert (
        post(client, "/claims/items/1", {"message": "This is mine"}).status_code == 403
    )


def test_private_review_and_decision_permissions(client):
    login(client, "maya@virginia.edu")
    assert client.get("/claims/items/1").status_code == 403
    assert (
        post(client, "/claims/1/decision", {"decision": "ACCEPTED"}).status_code == 403
    )
    detail = client.get("/items/1").data
    assert b"I can identify the laptop serial number." in detail
    assert b"There is a small sticker underneath" not in detail
    post(client, "/auth/logout")
    assert (
        b"I can identify the laptop serial number." not in client.get("/items/1").data
    )


def test_acceptance_and_final_decisions(client, app):
    login(client)
    assert (
        post(client, "/claims/1/decision", {"decision": "INVALID"}).status_code == 400
    )
    assert (
        post(client, "/claims/1/decision", {"decision": "ACCEPTED"}).status_code == 302
    )
    with app.app_context():
        claims = all_rows(
            "SELECT claimID,claimStatus FROM claim WHERE itemID=1 ORDER BY claimID"
        )
        assert [c["claimStatus"] for c in claims] == [
            "ACCEPTED",
            "REJECTED",
            "REJECTED",
        ]
    assert b"Matched with an owner" in client.get("/items/1").data
    assert (
        post(client, "/claims/2/decision", {"decision": "ACCEPTED"}).status_code == 409
    )
    assert (
        post(client, "/claims/1/decision", {"decision": "REJECTED"}).status_code == 409
    )


def test_reject_withdraw_and_resubmit(client, app):
    login(client)
    assert (
        post(client, "/claims/1/decision", {"decision": "REJECTED"}).status_code == 302
    )
    assert post(client, "/claims/2/withdraw").status_code == 403
    post(client, "/auth/logout")
    login(client, "jordan@virginia.edu")
    assert post(client, "/claims/2/withdraw").status_code == 302
    assert (
        post(
            client, "/claims/items/1", {"message": "My replacement identifying detail"}
        ).status_code
        == 302
    )
    post(client, "/auth/logout")
    login(client, "maya@virginia.edu")
    assert post(client, "/claims/1/withdraw").status_code == 409
    assert post(client, "/claims/items/1", {"message": "Try again"}).status_code == 409


def test_two_connections_accept_exactly_one_claim(app):
    gate = Barrier(2)

    def accept(claim_id):
        with app.app_context():
            gate.wait(timeout=5)
            try:
                decide(claim_id, 1, "ACCEPTED")
                return 200
            except HTTPException as exc:
                return exc.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(accept, [1, 2]))
    assert sorted(results) == [200, 409]
    with app.app_context():
        assert (
            one(
                "SELECT COUNT(*) AS n FROM claim WHERE itemID=1 AND claimStatus='ACCEPTED'"
            )["n"]
            == 1
        )
        assert (
            one(
                "SELECT COUNT(*) AS n FROM claim WHERE itemID=1 AND claimStatus='PENDING'"
            )["n"]
            == 0
        )
