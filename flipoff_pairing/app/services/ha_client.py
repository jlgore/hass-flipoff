import json

import websockets


def _get_websocket_url(ha_url: str) -> str:
    normalized = ha_url.rstrip("/")
    if normalized.startswith("https://"):
        return f"wss://{normalized[len('https://'):]}/api/websocket"
    if normalized.startswith("http://"):
        return f"ws://{normalized[len('http://'):]}/api/websocket"
    return f"ws://{normalized}/api/websocket"


async def mint_long_lived_token(*, ha_url: str, access_token: str, client_name: str, lifespan: int) -> str:
    websocket_url = _get_websocket_url(ha_url)

    async with websockets.connect(websocket_url) as websocket:
        first_message = json.loads(await websocket.recv())
        if first_message.get("type") != "auth_required":
            raise ValueError("Unexpected Home Assistant websocket handshake")

        await websocket.send(json.dumps({"type": "auth", "access_token": access_token}))
        auth_response = json.loads(await websocket.recv())
        if auth_response.get("type") != "auth_ok":
            raise ValueError("Home Assistant websocket authentication failed")

        await websocket.send(
            json.dumps(
                {
                    "id": 1,
                    "type": "auth/long_lived_access_token",
                    "client_name": client_name,
                    "lifespan": lifespan,
                }
            )
        )
        response = json.loads(await websocket.recv())

    if not response.get("success"):
        raise ValueError("Home Assistant refused long-lived token creation")

    result = response.get("result")
    if not isinstance(result, str) or not result:
        raise ValueError("Home Assistant returned an invalid long-lived token")

    return result
