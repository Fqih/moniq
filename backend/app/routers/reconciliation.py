from fastapi import APIRouter

from app import auth
from app.schemas import AdjustmentIn
from app.services import reconciliation

router = APIRouter()


@router.get("/accounts/{account_id}/reconciliation")
def get_reconciliation(account_id: int, conn: auth.Conn):
    return reconciliation.reconciliation(conn, account_id)


@router.post("/accounts/{account_id}/adjustments", status_code=201)
def create_adjustment(account_id: int, body: AdjustmentIn, conn: auth.Conn):
    return reconciliation.adjust(conn, account_id, snapshot_id=body.snapshot_id, reason=body.reason,
                                 expected_diff=body.expected_diff)
