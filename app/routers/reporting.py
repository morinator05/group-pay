# app/routers/reporting.py
# Reporting endpoints. This file intentionally mixes finished and unfinished work:
# the itemized balance report is left for the students to complete in the AI lab.


import os
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import Response
from pydantic import ValidationError

from app.db import query
from app.schemas import ReportIn
from app.security import current_user

router = APIRouter()

MAX_REPORT = 1024 * 1024  # 1 MB


async def read_report(request: Request) -> bytes:
    content = b""
    async for chunk in request.stream():
        content += chunk
        # size check, 413
        if len(content) > MAX_REPORT:
            raise HTTPException(status_code=413, detail="report is larger than 1 MB")
    return content


@router.post("/reports/import")
async def import_report(request: Request, authorization: str = Header(default=None)):
    """Import a JSON expense report produced by the desktop export tool."""
    current_user(authorization)
    content = await read_report(request)
    try:
        report = ReportIn.model_validate_json(content)
    except ValidationError:
        raise HTTPException(status_code=422, detail="invalid report")
    return {"imported_rows": len(report.expenses)}


@router.get("/receipts/{name}")
def get_receipt(name: str):
    """Serve a stored receipt."""
    path = os.path.join("uploads", name)
    with open(path, "rb") as f:
        content = f.read()
    ctype = "image/png" if name.endswith(".png") else "text/html"
    return Response(content, media_type=ctype)


@router.get("/groups/{group_id}/report")
def group_report(group_id: int):
    """
    TODO
    """
    raise NotImplementedError("implemented in Lecture 12 lab")
