def test_provider_keys_are_masked_and_never_returned(client):
    updated = client.put(
        "/api/providers/openai",
        json={"api_key": "sk-test-secret-value-1234", "default_model": "gpt-4o-mini"},
    )
    assert updated.status_code == 200
    data = updated.json()
    assert data["configured"] is True
    assert data["api_key_masked"].endswith("1234")
    assert "sk-test-secret-value-1234" not in str(data)

    listed = client.get("/api/providers").json()
    blob = str(listed)
    assert "sk-test-secret-value-1234" not in blob
    openai = next(item for item in listed if item["provider"] == "openai")
    assert openai["api_key_masked"].endswith("1234")


def test_upload_accepts_text_and_rejects_unsafe_files(client):
    ok = client.post(
        "/api/files",
        files={"file": ("notes.md", b"# hello", "text/markdown")},
    )
    assert ok.status_code == 200
    assert ok.json()["original_name"] == "notes.md"

    bad_type = client.post(
        "/api/files",
        files={"file": ("payload.exe", b"MZ fake", "application/octet-stream")},
    )
    assert bad_type.status_code == 400

    traversal = client.post(
        "/api/files",
        files={"file": ("../../etc/passwd.txt", b"root:x", "text/plain")},
    )
    assert traversal.status_code == 200
    assert ".." not in traversal.json()["original_name"]
    assert "/" not in traversal.json()["original_name"]

    mismatch = client.post(
        "/api/files",
        files={"file": ("photo.png", b"not-a-png", "image/png")},
    )
    assert mismatch.status_code == 400


def test_empty_message_rejected(client):
    response = client.post("/api/chat/stream", json={"message": "   "})
    assert response.status_code == 422
