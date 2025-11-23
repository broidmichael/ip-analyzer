import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

# IPv4 Tests
def test_valid_ipv4():
    response = client.post("/api/analyze-ip", json={"ip": "8.8.8.8"})
    assert response.status_code == 200

def test_valid_ipv4_localhost():
    response = client.post("/api/analyze-ip", json={"ip": "127.0.0.1"})
    assert response.status_code == 200

def test_valid_ipv4_private():
    response = client.post("/api/analyze-ip", json={"ip": "192.168.1.1"})
    assert response.status_code == 200

# IPv6 Tests
def test_valid_ipv6():
    response = client.post("/api/analyze-ip", json={"ip": "2001:db8::1"})
    assert response.status_code == 200

def test_valid_ipv6_localhost():
    response = client.post("/api/analyze-ip", json={"ip": "::1"})
    assert response.status_code == 200

def test_valid_ipv6_full():
    response = client.post("/api/analyze-ip", json={"ip": "2001:0db8:85a3:0000:0000:8a2e:0370:7334"})
    assert response.status_code == 200

# Failure Tests
def test_invalid_ip_string():
    response = client.post("/api/analyze-ip", json={"ip": "not-an-ip"})
    assert response.status_code == 422

def test_invalid_ip_out_of_range():
    response = client.post("/api/analyze-ip", json={"ip": "999.999.999.999"})
    assert response.status_code == 422

def test_invalid_ip_incomplete():
    response = client.post("/api/analyze-ip", json={"ip": "192.168.1"})
    assert response.status_code == 422

def test_invalid_ip_empty():
    response = client.post("/api/analyze-ip", json={"ip": ""})
    assert response.status_code == 422

def test_missing_ip_field():
    response = client.post("/api/analyze-ip", json={})
    assert response.status_code == 422
