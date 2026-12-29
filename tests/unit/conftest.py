"""Unit tests never touch the network: every request gets the same small answer here.

These tests check the request the SDK builds (address, method, headers, body). Tests that need
the real API are in tests/api and tests/integration.
"""
import json

import pytest
import requests


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def answer(self, request, **kwargs):
        response = requests.Response()
        response.status_code = 200
        response.url = request.url
        response.request = request
        response.headers["Content-Type"] = "application/json"
        response._content = json.dumps({"user": {"authtoken": "unit-test"}}).encode()
        return response

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", answer)
