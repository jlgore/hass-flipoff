from urllib.parse import urlencode

import httpx


def build_authorize_url(*, ha_url: str, client_id: str, redirect_uri: str, state: str) -> str:
    query = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "state": state,
        }
    )
    return f"{ha_url.rstrip('/')}/auth/authorize?{query}"


async def exchange_code_for_token(
    *,
    ha_url: str,
    client_id: str,
    redirect_uri: str,
    authorization_code: str,
) -> dict[str, str]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            f"{ha_url.rstrip('/')}/auth/token",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "grant_type": "authorization_code",
                "code": authorization_code,
                "client_id": client_id,
                "redirect_uri": redirect_uri,
            },
        )
        response.raise_for_status()
        payload = response.json()

    access_token = payload.get("access_token")
    refresh_token = payload.get("refresh_token")

    if not access_token or not refresh_token:
        raise ValueError("HA token exchange response missing tokens")

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
    }
