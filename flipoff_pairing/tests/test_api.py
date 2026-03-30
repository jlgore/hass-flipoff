import unittest
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from app.main import app
from app.services.session import session_store


class PairingApiTests(unittest.TestCase):
    def setUp(self) -> None:
        session_store.reset()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        session_store.reset()

    def test_start_pairing_returns_code_and_pair_url(self) -> None:
        response = self.client.post(
            "/api/pair/start",
            headers={"host": "homeassistant.local:8099"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(len(payload["code"]), 6)
        self.assertEqual(payload["expires_in"], 300)
        self.assertEqual(payload["poll_interval"], 3)
        self.assertEqual(payload["pair_url"], "http://homeassistant.local:8099/pair")

    def test_status_is_pending_for_fresh_code(self) -> None:
        start_response = self.client.post("/api/pair/start")
        code = start_response.json()["code"]

        status_response = self.client.get(f"/api/pair/status/{code}")

        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.json(), {"status": "pending"})

    def test_starting_new_session_expires_previous_code(self) -> None:
        first_code = self.client.post("/api/pair/start").json()["code"]
        second_code = self.client.post("/api/pair/start").json()["code"]

        self.assertNotEqual(first_code, second_code)

        first_status = self.client.get(f"/api/pair/status/{first_code}")
        second_status = self.client.get(f"/api/pair/status/{second_code}")

        self.assertEqual(first_status.status_code, 410)
        self.assertEqual(first_status.json(), {"status": "expired"})
        self.assertEqual(second_status.status_code, 200)
        self.assertEqual(second_status.json(), {"status": "pending"})

    def test_status_returns_not_found_for_unknown_code(self) -> None:
        response = self.client.get("/api/pair/status/ZZZZZZ")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"status": "not_found"})

    def test_complete_session_returns_token_payload(self) -> None:
        start_response = self.client.post(
            "/api/pair/start",
            headers={"host": "homeassistant.local:8099"},
        )
        code = start_response.json()["code"]
        session_store.complete_session(code=code, token="test-token")

        response = self.client.get(f"/api/pair/status/{code}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "complete",
                "token": "test-token",
                "entity_id": "sensor.flipoff_message",
                "ha_url": "http://homeassistant.local:8123",
            },
        )

    def test_root_contains_redirect_uri_link(self) -> None:
        response = self.client.get("/", headers={"host": "homeassistant.local:8099"})

        self.assertEqual(response.status_code, 200)
        self.assertIn('rel="redirect_uri"', response.text)
        self.assertIn('href="http://homeassistant.local:8099/pair/callback"', response.text)

    def test_verify_redirects_to_home_assistant_authorize(self) -> None:
        start_response = self.client.post(
            "/api/pair/start",
            headers={"host": "homeassistant.local:8099"},
        )
        code = start_response.json()["code"]
        session = session_store.get_session(code)

        response = self.client.post(
            "/pair/verify",
            data={"code": code},
            headers={"host": "homeassistant.local:8099"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 303)
        redirect_url = response.headers["location"]
        parsed = urlparse(redirect_url)
        query = parse_qs(parsed.query)

        self.assertEqual(parsed.scheme, "http")
        self.assertEqual(parsed.netloc, "homeassistant.local:8123")
        self.assertEqual(parsed.path, "/auth/authorize")
        self.assertEqual(query["client_id"], ["http://homeassistant.local:8099/"])
        self.assertEqual(query["redirect_uri"], ["http://homeassistant.local:8099/pair/callback"])
        self.assertEqual(query["response_type"], ["code"])
        self.assertEqual(query["state"], [session.state])

    @patch("app.routes.pairing.mint_long_lived_token", new_callable=AsyncMock)
    @patch("app.routes.pairing.exchange_code_for_token", new_callable=AsyncMock)
    def test_callback_completes_session(self, exchange_mock: AsyncMock, mint_mock: AsyncMock) -> None:
        exchange_mock.return_value = {
            "access_token": "access-token",
            "refresh_token": "refresh-token",
        }
        mint_mock.return_value = "long-lived-token"

        start_response = self.client.post(
            "/api/pair/start",
            headers={"host": "homeassistant.local:8099"},
        )
        code = start_response.json()["code"]
        session = session_store.get_session(code)
        assert session is not None

        response = self.client.get(
            f"/pair/callback?code=oauth-code&state={session.state}",
            headers={"host": "homeassistant.local:8099"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("PAIRED", response.text)

        status_response = self.client.get(f"/api/pair/status/{code}")
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.json()["token"], "long-lived-token")

        exchange_mock.assert_awaited_once_with(
            ha_url="http://homeassistant.local:8123",
            client_id="http://homeassistant.local:8099/",
            redirect_uri="http://homeassistant.local:8099/pair/callback",
            authorization_code="oauth-code",
        )
        mint_mock.assert_awaited_once_with(
            ha_url="http://homeassistant.local:8123",
            access_token="access-token",
            client_name="FlipOff Display",
            lifespan=365,
        )

    @patch("app.routes.pairing.mint_long_lived_token", new_callable=AsyncMock)
    @patch("app.routes.pairing.exchange_code_for_token", new_callable=AsyncMock)
    def test_callback_renders_error_when_token_setup_fails(
        self,
        exchange_mock: AsyncMock,
        mint_mock: AsyncMock,
    ) -> None:
        exchange_mock.return_value = {
            "access_token": "access-token",
            "refresh_token": "refresh-token",
        }
        mint_mock.side_effect = RuntimeError("boom")

        start_response = self.client.post("/api/pair/start")
        code = start_response.json()["code"]
        session = session_store.get_session(code)
        assert session is not None

        response = self.client.get(f"/pair/callback?code=oauth-code&state={session.state}")

        self.assertEqual(response.status_code, 502)
        self.assertIn("PAIRING FAILED", response.text)


if __name__ == "__main__":
    unittest.main()
