from unittest.mock import patch

from fastapi.testclient import TestClient

from src.serve import app

client = TestClient(app)


def test_draft_then_approve_posts_to_twitter():
    draft_response = client.post(
        "/drafts", json={"prompt": "Say something cheerful about coding."}
    )
    assert draft_response.status_code == 200
    draft = draft_response.json()
    assert draft["status"] == "pending"
    assert draft["passed_moderation"] is True
    assert draft["candidate"]

    fake_tweet = {"id": "42", "url": "https://twitter.com/i/web/status/42"}
    with patch("src.serve.post_tweet", return_value=fake_tweet) as fake_post:
        approve_response = client.post(f"/drafts/{draft['id']}/approve")

    fake_post.assert_called_once_with(draft["post"], reply_to_id=None)
    assert approve_response.status_code == 200
    posted = approve_response.json()
    assert posted["status"] == "posted"
    assert posted["tweet"] == fake_tweet


def test_approve_without_twitter_credentials_returns_501(monkeypatch):
    for key in [
        "TWITTER_API_KEY",
        "TWITTER_API_SECRET",
        "TWITTER_ACCESS_TOKEN",
        "TWITTER_ACCESS_SECRET",
    ]:
        monkeypatch.delenv(key, raising=False)

    draft = client.post("/drafts", json={"prompt": "Hello"}).json()
    response = client.post(f"/drafts/{draft['id']}/approve")

    assert response.status_code == 501
    assert "Missing Twitter credentials" in response.json()["detail"]


def test_unknown_draft_returns_404():
    response = client.post("/drafts/does-not-exist/approve")
    assert response.status_code == 404
