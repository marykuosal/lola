# lola

An AI agent that writes posts in a configured persona, moderates them, and
(after your approval) posts them to Twitter/X. Generation goes through a
hosted LLM API (Claude or OpenAI) rather than a locally hosted model.

## How it works

1. `POST /drafts` with a prompt → generates a draft in the persona defined
   in [`src/persona_config.py`](src/persona_config.py) and runs it through
   moderation.
2. You review the draft (`GET /drafts/{id}`).
3. `POST /drafts/{id}/approve` → posts it to Twitter, if it passed
   moderation.

Nothing posts automatically — every tweet needs an explicit approve call.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`:

- Leave `LLM_PROVIDER=stub` to run with no keys at all (canned output, for
  testing the pipeline end-to-end).
- Set `LLM_PROVIDER=anthropic` + `ANTHROPIC_API_KEY`, or
  `LLM_PROVIDER=openai` + `OPENAI_API_KEY`, to generate real drafts.
- Add the four `TWITTER_*` credentials from a Twitter developer app
  (OAuth 1.0a, user context, read+write access) to enable posting.

## Run

```bash
uvicorn src.serve:app --reload
```

Or via Docker:

```bash
docker build -t lola .
docker run --env-file .env -p 8000:8000 lola
```

## Example

```bash
curl -X POST localhost:8000/drafts -H 'content-type: application/json' \
  -d '{"prompt": "Say something cheerful about coding."}'
# => {"id": "...", "candidate": "...", "passed_moderation": true, "post": "...", "status": "pending"}

curl -X POST localhost:8000/drafts/<id>/approve
```

## Tests

```bash
pytest
```

Runs against the `stub` LLM provider by default, so no API keys are needed.

## Customizing the persona

Edit `PERSONA` in [`src/persona_config.py`](src/persona_config.py) — name,
tone, topics, and rules. No other code changes needed.
