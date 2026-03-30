from fastapi import Request


def get_addon_base_url(request: Request) -> str:
    host = request.url.hostname or "homeassistant.local"
    scheme = request.url.scheme or "http"
    port = request.url.port or 8099
    return f"{scheme}://{host}:{port}"


def get_home_assistant_base_url(request: Request) -> str:
    host = request.url.hostname or "homeassistant.local"
    scheme = request.url.scheme or "http"
    forwarded_proto = request.headers.get("x-forwarded-proto")
    if forwarded_proto:
        scheme = forwarded_proto.split(",")[0].strip()

    return f"{scheme}://{host}:8123"
