"""Copyright (c) 2026 Jörg Harzmann. Administrative telephony runtime control."""

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from .auth import current_actor
from .db import get_db
from .schemas import Strict
from .services import audit
from .settings import settings

router = APIRouter(prefix="/api/v1/telephony/runtime")


class RuntimeInput(Strict):
    enabled: bool


async def controller(method, data=None):
    cfg = settings()
    if not cfg.telephony_control_url:
        raise HTTPException(503, "Telefoniesteuerung ist nicht eingerichtet")
    try:
        async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
            response = await client.request(
                method, cfg.telephony_control_url + "/runtime", json=data,
                headers={"Authorization": "Bearer " + cfg.internal_token},
            )
        if response.status_code in (409, 503):
            raise HTTPException(response.status_code, response.json()["detail"])
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(503, "Telefoniesteuerung nicht erreichbar; Status unbekannt") from None


@router.get("")
async def status(actor=Depends(current_actor)):
    actor.require("operator_admin")
    return await controller("GET")


@router.post("")
async def change(data: RuntimeInput, actor=Depends(current_actor), db: Session = Depends(get_db)):
    actor.require("operator_admin")
    result = await controller("POST", data.model_dump())
    audit(db, actor.subject, "telephony.runtime", "telephony", detail={"enabled": data.enabled, "state": result["state"]})
    db.commit()
    return result


# A separate management process can be added without restarting voice/API sessions.
management_app = FastAPI(docs_url=None, openapi_url=None)
management_app.include_router(router)
