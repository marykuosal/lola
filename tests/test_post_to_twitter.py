from unittest.mock import MagicMock, patch

import pytest

from src.post_to_twitter import TwitterConfigError, get_mentions, post_tweet

CREDS = {
    "TWITTER_API_KEY": "key",
    "TWITTER_API_SECRET": "secret",
    "TWITTER_ACCESS_TOKEN": "token",
    "TWITTER_ACCESS_SECRET": "token-secret",
}


def test_post_tweet_requires_credentials(monkeypatch):
    for key in CREDS:
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(TwitterConfigError):
        post_tweet("hello")


def test_post_tweet_calls_tweepy(monkeypatch):
    for key, value in CREDS.items():
        monkeypatch.setenv(key, value)

    fake_client = MagicMock()
    fake_client.create_tweet.return_value.data = {"id": "1234567890"}

    with patch("src.post_to_twitter.tweepy.Client", return_value=fake_client) as fake_ctor:
        result = post_tweet("Hello, world!")

    fake_ctor.assert_called_once_with(
        consumer_key="key",
        consumer_secret="secret",
        access_token="token",
        access_token_secret="token-secret",
    )
    fake_client.create_tweet.assert_called_once_with(text="Hello, world!")
    assert result == {
        "id": "1234567890",
        "url": "https://twitter.com/i/web/status/1234567890",
    }


def test_post_tweet_reply_passes_in_reply_to_id(monkeypatch):
    for key, value in CREDS.items():
        monkeypatch.setenv(key, value)

    fake_client = MagicMock()
    fake_client.create_tweet.return_value.data = {"id": "2"}

    with patch("src.post_to_twitter.tweepy.Client", return_value=fake_client):
        post_tweet("Thanks for the mention!", reply_to_id="999")

    fake_client.create_tweet.assert_called_once_with(
        text="Thanks for the mention!", in_reply_to_tweet_id="999"
    )


def test_get_mentions_calls_tweepy(monkeypatch):
    for key, value in CREDS.items():
        monkeypatch.setenv(key, value)

    fake_client = MagicMock()
    fake_client.get_me.return_value.data.id = "555"
    fake_mention = MagicMock(id=999, text="Hey Lola!", author_id=111)
    fake_client.get_users_mentions.return_value.data = [fake_mention]

    with patch("src.post_to_twitter.tweepy.Client", return_value=fake_client):
        mentions = get_mentions()

    fake_client.get_users_mentions.assert_called_once_with(
        id="555", since_id=None, max_results=5
    )
    assert mentions == [{"id": "999", "text": "Hey Lola!", "author_id": "111"}]


def test_get_mentions_returns_empty_list_when_none(monkeypatch):
    for key, value in CREDS.items():
        monkeypatch.setenv(key, value)

    fake_client = MagicMock()
    fake_client.get_me.return_value.data.id = "555"
    fake_client.get_users_mentions.return_value.data = None

    with patch("src.post_to_twitter.tweepy.Client", return_value=fake_client):
        mentions = get_mentions()

    assert mentions == []
