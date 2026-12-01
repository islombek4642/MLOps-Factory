from backend.tests.conftest import register_and_login


def test_telegram_link_flow_and_unlinked_rejection(client):
    eng_headers = register_and_login(client, "bot_eng", role="ml_engineer")
    viewer_headers = register_and_login(client, "bot_viewer", role="viewer")

    # Unlinked chat rejected
    unlinked = client.get("/api/v1/bot/by-chat/999999/datasets")
    assert unlinked.status_code == 404

    # Generate one-time link code
    code_resp = client.post("/api/v1/bot/link-code", headers=eng_headers)
    assert code_resp.status_code == 201
    code = code_resp.json()["code"]
    assert len(code) == 8

    # Verify link
    verify = client.post(
        "/api/v1/bot/verify-link",
        json={"code": code, "telegram_chat_id": "123456", "telegram_username": "eng_tg"},
    )
    assert verify.status_code == 200
    assert verify.json()["username"] == "bot_eng"

    # Reusing the same code fails
    reuse = client.post(
        "/api/v1/bot/verify-link",
        json={"code": code, "telegram_chat_id": "654321", "telegram_username": "other"},
    )
    assert reuse.status_code == 400

    # Create dataset & check /datasets, /run, /status, /history, /alerts, /report via chat_id
    ds = client.post(
        "/api/v1/datasets",
        json={"dataset_id": "telco_churn", "version": "1.0.0", "n_samples": 300, "random_state": 42},
        headers=eng_headers,
    ).json()

    ds_list = client.get("/api/v1/bot/by-chat/123456/datasets")
    assert ds_list.status_code == 200 and len(ds_list.json()) == 1

    # Viewer linked cannot run training
    v_code = client.post("/api/v1/bot/link-code", headers=viewer_headers).json()["code"]
    client.post(
        "/api/v1/bot/verify-link",
        json={"code": v_code, "telegram_chat_id": "777777", "telegram_username": "viewer_tg"},
    )
    v_run = client.post(
        "/api/v1/bot/by-chat/777777/run",
        json={"dataset_record_id": ds["id"], "model_type": "baseline"},
    )
    assert v_run.status_code == 403

    # Engineer linked can run training
    run_resp = client.post(
        "/api/v1/bot/by-chat/123456/run",
        json={"dataset_record_id": ds["id"], "model_type": "baseline"},
    )
    assert run_resp.status_code == 201
    job_id = run_resp.json()["id"]

    status_resp = client.get(f"/api/v1/bot/by-chat/123456/status/{job_id}")
    assert status_resp.status_code == 200 and status_resp.json()["status"] == "succeeded"

    history_resp = client.get("/api/v1/bot/by-chat/123456/history")
    assert history_resp.status_code == 200 and len(history_resp.json()) == 1

    report_resp = client.get("/api/v1/bot/by-chat/123456/report")
    assert report_resp.status_code == 200 and "datasets_count" in report_resp.json()

    alerts_resp = client.get("/api/v1/bot/by-chat/123456/alerts")
    assert alerts_resp.status_code == 200
