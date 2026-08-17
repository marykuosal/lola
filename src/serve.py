"""FastAPI server: generate a draft, review it, then approve it to post.

    GET  /                                     -> review page (approve drafts by hand)
    GET  /drafts                               -> list all drafts
    POST /drafts            {"prompt": "..."}  -> create a draft
    GET  /drafts/{id}                          -> check a draft's status
    POST /drafts/{id}/approve                  -> post an approved draft to Twitter
    POST /mentions/check                       -> fetch new mentions, draft replies to them
"""

import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.generate_and_moderate import create_post, create_reply
from src.post_to_twitter import TwitterConfigError, get_mentions, post_tweet

app = FastAPI(title="lola")

STATIC_DIR = Path(__file__).parent / "static"

# In-memory draft store and mention cursor. Fine for a single-process
# scaffold; swap for a real DB if this needs to survive restarts or run
# across workers.
_drafts: dict = {}
_last_mention_id: Optional[str] = None


class PromptRequest(BaseModel):
    prompt: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def review_page():
    return FileResponse(STATIC_DIR / "review.html")


@app.get("/drafts")
def list_drafts():
    return list(_drafts.values())


@app.post("/drafts")
def create_draft(request: PromptRequest):
    result = create_post(request.prompt)
    draft_id = str(uuid.uuid4())
    _drafts[draft_id] = {**result, "status": "pending", "id": draft_id}
    return _drafts[draft_id]


@app.get("/drafts/{draft_id}")
def get_draft(draft_id: str):
    draft = _drafts.get(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="draft not found")
    return draft


@app.post("/drafts/{draft_id}/approve")
def approve_draft(draft_id: str):
    draft = _drafts.get(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="draft not found")
    if draft["status"] == "posted":
        raise HTTPException(status_code=400, detail="draft already posted")
    if not draft["passed_moderation"]:
        raise HTTPException(status_code=400, detail="draft did not pass moderation")

    try:
        result = post_tweet(draft["post"], reply_to_id=draft.get("reply_to"))
    except TwitterConfigError as exc:
        raise HTTPException(status_code=501, detail=str(exc))

    draft["status"] = "posted"
    draft["tweet"] = result
    return draft


@app.post("/mentions/check")
def check_mentions():
    """Fetch new mentions since the last check and draft a reply to each."""
    global _last_mention_id

    try:
        mentions = get_mentions(since_id=_last_mention_id)
    except TwitterConfigError as exc:
        raise HTTPException(status_code=501, detail=str(exc))

    new_drafts = []
    for mention in mentions:
        result = create_reply(mention["text"])
        draft_id = str(uuid.uuid4())
        draft = {
            **result,
            "status": "pending",
            "id": draft_id,
            "reply_to": mention["id"],
            "mention_text": mention["text"],
        }
        _drafts[draft_id] = draft
        new_drafts.append(draft)

    if mentions:
        _last_mention_id = mentions[0]["id"]  # Twitter returns newest first

    return {"new_drafts": new_drafts}
