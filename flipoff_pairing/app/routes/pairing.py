from html import escape

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.config import load_config
from app.services.ha_client import mint_long_lived_token
from app.services.oauth import build_authorize_url, exchange_code_for_token
from app.services.render import render_page
from app.services.session import session_store
from app.services.urls import get_addon_base_url

router = APIRouter()


@router.get("/pair", response_class=HTMLResponse)
async def pair_page(request: Request, code: str = Query(default="")):
    safe_code = escape(code.upper()[:6])
    body = f"""
<p>Enter the code shown on your TV.</p>
<form action="/pair/verify" method="post">
  <input name="code" value="{safe_code}" maxlength="6" autocomplete="off" />
  <button type="submit">CONNECT</button>
</form>
<p class="muted">You'll be redirected to Home Assistant to authorize the display.</p>
"""
    return render_page(title="FlipOff Pairing", heading="FLIPOFF PAIRING", body=body)


@router.post("/pair/verify")
async def verify_pairing(request: Request, code: str = Form(...)):
    session = session_store.get_session(code)
    if session is None:
        return _render_error_page(
            title="Invalid Code",
            heading="INVALID CODE",
            message="That code does not match an active pairing session. Check your TV and try again.",
            status_code=404,
        )

    if session.status == "expired":
        return _render_error_page(
            title="Expired Code",
            heading="CODE EXPIRED",
            message="This pairing code has expired. A new code should appear on your TV shortly.",
            status_code=410,
        )

    addon_base_url = get_addon_base_url(request)
    redirect_uri = f"{addon_base_url}/pair/callback"
    authorize_url = build_authorize_url(
        ha_url=session.ha_url,
        client_id=f"{addon_base_url}/",
        redirect_uri=redirect_uri,
        state=session.state,
    )
    return RedirectResponse(url=authorize_url, status_code=303)


@router.get("/pair/callback", response_class=HTMLResponse)
async def pair_callback(
    request: Request,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    if error:
        return _render_error_page(
            title="Login Failed",
            heading="LOGIN FAILED",
            message="Home Assistant reported an authorization error. Please restart pairing from your TV.",
            status_code=400,
        )

    if not code or not state:
        return _render_error_page(
            title="Invalid Callback",
            heading="INVALID CALLBACK",
            message="Home Assistant did not return the fields required to complete pairing.",
            status_code=400,
        )

    session = session_store.authorize_session(state=state)
    if session is None:
        return _render_error_page(
            title="Session Missing",
            heading="SESSION EXPIRED",
            message="This pairing session is no longer active. Check your TV for a fresh code and try again.",
            status_code=410,
        )

    addon_base_url = get_addon_base_url(request)
    redirect_uri = f"{addon_base_url}/pair/callback"
    client_id = f"{addon_base_url}/"
    config = load_config()

    try:
        oauth_tokens = await exchange_code_for_token(
            ha_url=session.ha_url,
            client_id=client_id,
            redirect_uri=redirect_uri,
            authorization_code=code,
        )
        long_lived_token = await mint_long_lived_token(
            ha_url=session.ha_url,
            access_token=oauth_tokens["access_token"],
            client_name=config.token_name,
            lifespan=config.token_lifespan_days,
        )
        completed_session = session_store.complete_session(code=session.code, token=long_lived_token)
    except Exception:
        return _render_error_page(
            title="Pairing Failed",
            heading="PAIRING FAILED",
            message="Connected to Home Assistant but could not finish token setup. Check add-on logs and try again.",
            status_code=502,
        )

    if completed_session is None:
        return _render_error_page(
            title="Session Missing",
            heading="SESSION EXPIRED",
            message="The pairing session expired before setup could complete. Start again from your TV.",
            status_code=410,
        )

    body = "<p>Your TV should update in a few seconds.</p><p>You can close this tab.</p>"
    return render_page(title="Paired", heading="PAIRED", body=body)


def _render_error_page(*, title: str, heading: str, message: str, status_code: int) -> HTMLResponse:
    body = f"<p>{escape(message)}</p><p><a href=\"/pair\">Try again</a></p>"
    return HTMLResponse(
        content=render_page(title=title, heading=heading, body=body),
        status_code=status_code,
    )
