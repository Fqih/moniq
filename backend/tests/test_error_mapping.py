from fastapi import APIRouter, Depends
from sqlalchemy import text

from app import auth


def test_commit_time_trigger_error_maps_to_409(authed):
    r = APIRouter(prefix="/api/v1", dependencies=[Depends(auth.require_session)])

    @r.post("/_bad")
    def bad(conn: auth.Conn):
        # confirmed tanpa posting: ditolak constraint trigger saat commit
        conn.execute(text(
            """insert into transactions(occurred_at, kind, amount, account_id, status, origin, finalized_at)
               values (now(), 'expense', 5, 1, 'confirmed', 'manual', now())"""))
        return {"ok": True}

    authed.app_ref.include_router(r)
    resp = authed.post("/api/v1/_bad")
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "unbalanced_transaction"
    assert "5" not in resp.json()["error"]["message"]
