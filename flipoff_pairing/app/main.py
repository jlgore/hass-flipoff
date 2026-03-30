from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.routes.api import router as api_router
from app.routes.pairing import router as pairing_router
from app.services.render import render_page
from app.services.urls import get_addon_base_url


APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title="FlipOff Pairing", version="0.1.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(api_router)
app.include_router(pairing_router)


@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    addon_base_url = get_addon_base_url(request)
    redirect_uri = f"{addon_base_url}/pair/callback"
    body = (
        "<p>FlipOff device pairing for Home Assistant.</p>"
        f"<p><a href=\"/pair\">Open pairing page</a></p>"
    )
    return render_page(
        title="FlipOff Pairing",
        heading="FLIPOFF PAIRING",
        body=body,
        extra_head=f'<link rel="redirect_uri" href="{redirect_uri}" />',
    )
