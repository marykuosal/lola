"""Posts approved text to Twitter/X.

Requires a Twitter developer app with OAuth 1.0a user-context credentials:
TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET.
"""

import os
from typing import Optional

import tweepy


class TwitterConfigError(RuntimeError):
    pass


def _get_client() -> tweepy.Client:
    required = [
        "TWITTER_API_KEY",
        "TWITTER_API_SECRET",
        "TWITTER_ACCESS_TOKEN",
        "TWITTER_ACCESS_SECRET",
    ]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise TwitterConfigError(
            f"Missing Twitter credentials: {', '.join(missing)}. "
            "Set them in .env to enable posting."
        )

    return tweepy.Client(
        consumer_key=os.environ["TWITTER_API_KEY"],
        consumer_secret=os.environ["TWITTER_API_SECRET"],
        access_token=os.environ["TWITTER_ACCESS_TOKEN"],
        access_token_secret=os.environ["TWITTER_ACCESS_SECRET"],
    )


def post_tweet(text: str, reply_to_id: Optional[str] = None) -> dict:
    client = _get_client()
    kwargs = {"text": text}
    if reply_to_id:
        kwargs["in_reply_to_tweet_id"] = reply_to_id
    response = client.create_tweet(**kwargs)
    tweet_id = response.data["id"]
    return {"id": tweet_id, "url": f"https://twitter.com/i/web/status/{tweet_id}"}


def get_mentions(since_id: Optional[str] = None, max_results: int = 5) -> list:
    """Fetch recent tweets mentioning this account, newest first."""
    client = _get_client()
    me = client.get_me().data
    response = client.get_users_mentions(
        id=me.id, since_id=since_id, max_results=max_results
    )
    if not response.data:
        return []
    return [
        {"id": str(tweet.id), "text": tweet.text, "author_id": str(tweet.author_id)}
        for tweet in response.data
    ]
