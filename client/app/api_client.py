"""Thin HTTP wrapper used by the client to call the REST API server-side."""

import logging

import requests

logger = logging.getLogger("leave_client.api")


class ApiClient:
    """Sends requests to the REST API and always returns ``(data, status)``."""

    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def request(self, method, path, token=None, json=None, params=None):
        """Call the API; network failures become a safe 503 response."""
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        try:
            response = requests.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                json=json,
                params=params,
                timeout=self.timeout,
            )
        except requests.RequestException as error:
            logger.error("API unreachable | %s %s | %s", method, path, error)
            return {"error": "The leave service is currently unavailable."}, 503

        try:
            data = response.json()
        except ValueError:
            data = {"error": "Unexpected response from the leave service."}

        # Surface the cache header so the demo can show HIT / MISS if needed.
        if "X-Cache" in response.headers and isinstance(data, dict):
            data["_cache"] = response.headers["X-Cache"]
        return data, response.status_code
