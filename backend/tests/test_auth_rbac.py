def test_register_login_and_refresh_tokens(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "Password123!",
            "role": "ml_engineer",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["role"] == "ml_engineer"

    login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "Password123!"},
    )
    assert login.status_code == 200
    tokens = login.json()
    assert "access_token" in tokens and "refresh_token" in tokens

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()


def test_health_and_unauthenticated_access(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 401
