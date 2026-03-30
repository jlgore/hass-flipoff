from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from app.config import load_config
from app.services.session import DEFAULT_TTL_SECONDS, session_store
from app.services.urls import get_addon_base_url, get_home_assistant_base_url

router = APIRouter(prefix="/api")


@router.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@router.post("/pair/start")
async def start_pairing(request: Request):
    config = load_config()
    session = session_store.create_session(
        ha_url=get_home_assistant_base_url(request),
        entity_id=config.entity_id,
    )
    addon_base_url = get_addon_base_url(request)

    return {
        "code": session.code,
        "expires_in": DEFAULT_TTL_SECONDS,
        "poll_interval": 3,
        "pair_url": f"{addon_base_url}/pair",
    }


@router.get("/pair/status/{code}")
async def pairing_status(code: str):
    session = session_store.get_session(code)

    if session is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"status": "not_found"},
        )

    if session.status == "expired":
        return JSONResponse(
            status_code=status.HTTP_410_GONE,
            content={"status": "expired"},
        )

    if session.status == "complete" and session.token is not None:
        return {
            "status": "complete",
            "token": session.token,
            "entity_id": session.entity_id,
            "ha_url": session.ha_url,
        }

    return {"status": "pending"}
