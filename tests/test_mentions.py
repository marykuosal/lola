from unittest.mock import patch

from fastapi.testclient import TestClient

import src.serve as serve

client = TestClient(serve.app)


def test_full_cycle_from_mention_to_posted_reply():
    serve._last_mention_id = None  # isolate from other tests' cursor state

    fake_mention = {
        "id": "999",
        "text": "Hey Lola, got any advice for someone scared to travel alone?",
        "author_id": "111",
    }

    with patch("src.serve.get_mentions", return_value=[fake_mention]) as fake_get:
        check_response = client.post("/mentions/check")

    fake_get.assert_called_once_with(since_id=None)
    assert check_response.status_code == 200
    drafts = check_response.json()["new_drafts"]
    assert len(drafts) == 1

    draft = drafts[0]
    assert draft["status"] == "pending"
    assert draft["reply_to"] == "999"
    assert draft["mention_text"] == fake_mention["text"]
    assert draft["passed_moderation"] is True
    assert draft["candidate"]
    assert serve._last_mention_id == "999"

    fake_tweet = {"id": "1000", "url": "https://twitter.com/i/web/status/1000"}
    with patch("src.serve.post_tweet", return_value=fake_tweet) as fake_post:
        approve_response = client.post(f"/drafts/{draft['id']}/approve")

    fake_post.assert_called_once_with(draft["post"], reply_to_id="999")
    assert approve_response.status_code == 200
    posted = approve_response.json()
    assert posted["status"] == "posted"
    assert posted["tweet"] == fake_tweet


def test_check_mentions_with_no_new_mentions_returns_empty():
    serve._last_mention_id = None

    with patch("src.serve.get_mentions", return_value=[]):
        response = client.post("/mentions/check")

    assert response.status_code == 200
    assert response.json() == {"new_drafts": []}


def test_check_mentions_without_twitter_credentials_returns_501():
    from src.post_to_twitter import TwitterConfigError

    with patch("src.serve.get_mentions", side_effect=TwitterConfigError("no keys")):
        response = client.post("/mentions/check")

    assert response.status_code == 501
