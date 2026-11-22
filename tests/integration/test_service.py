"""Integrationstester: pratar HTTP med den riktiga tjänsten (app + MariaDB i compose)."""

import os
import uuid

import httpx

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")


def test_health_ok():
    r = httpx.get(f"{BASE_URL}/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_version_matches_expected_sha():
    expected = os.environ.get("EXPECTED_SHA")
    r = httpx.get(f"{BASE_URL}/version")
    assert r.status_code == 200
    if expected:
        assert r.json() == {"sha": expected}


def test_item_roundtrip_through_database():
    # Unikt namn så att testet går att köra flera gånger mot samma databas
    name = f"item-{uuid.uuid4()}"
    created = httpx.post(f"{BASE_URL}/items", json={"name": name})
    assert created.status_code == 201

    listed = httpx.get(f"{BASE_URL}/items")
    assert listed.status_code == 200
    assert name in [item["name"] for item in listed.json()]
