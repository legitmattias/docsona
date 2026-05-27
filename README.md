# Docsona

Personalised code documentation. Docsona reads a public GitHub repository and generates documentation adapted to the reader — a beginner, someone new to the language, a visual learner — instead of one generic version for everyone.

## How it works

1. Enter a public GitHub repository URL.
2. Choose one or more reader profiles.
3. Docsona fetches the source, prompts an LLM (Claude) with the code and the chosen reader, and returns the documentation as collapsible sections, plus the raw Markdown to copy or download.

## Run it

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```
cd backend
uv sync
cp .env.example .env        # add your key (see Configuration)
uv run uvicorn main:app --host 127.0.0.1 --port 8001
```

Open http://localhost:8001.

## Configuration

Settings are read from `backend/.env` (copy `backend/.env.example`):

- `ANTHROPIC_API_KEY` — the key Docsona generates with by default.
- `ACCESS_TOKEN` — optional shared secret. If set, callers send it as the `X-Access-Token` header. If empty, the server key is never used and only bring-your-own-key requests are accepted.
- `GITHUB_TOKEN` — optional; raises GitHub's fetch rate limit.
- `ALLOWED_ORIGINS` — comma-separated browser origins allowed to call the API.
- `RATE_LIMIT_PER_MINUTE` — per-IP limit on `/api/generate` (0 disables).
- `LLM_MODEL` — defaults to the latest Claude Sonnet.

### Bring your own key

Instead of the server key, a request can carry its own Anthropic key in an `Authorization: Bearer <key>` header; Docsona generates with that key.

## API

`POST /api/generate` with `{"repo_url": "...", "criteria": ["beginner", ...]}`. Returns the repository name, the documentation as Markdown and rendered HTML, the model used, and the resolved target reader.

## Tests

```
cd backend
uv run pytest
```

## About

Docsona began as the artefact for a bachelor's thesis at Linnaeus University on audience-adapted, AI-generated code documentation (Mattias Ubbesen and Saskia Heinemann, 2026). The thesis studied one axis of adaptation, reader experience; Docsona generalises the idea into a small, usable tool.

## License

MIT — see [LICENSE](LICENSE).
