import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from audience import compose_audience
from config import settings
from generation.llm_service import generate_documentation
from generation.prompt_service import build_prompt
from generation.render import render_accordion_html
from generation.repo_fetcher import fetch_github_repo, parse_repo_url
from ratelimit import rate_limit
from schemas import GenerateRequest, GenerateResponse

router = APIRouter(prefix="/api", tags=["generation"])

# Optional bearer token carries a user-supplied key (BYOK).
_bearer = HTTPBearer(auto_error=False)


def authorize(
    x_access_token: str | None = Header(default=None),
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    """Check the request and return the key to generate with.

    A user's own key (Authorization: Bearer) wins and is used as-is. Otherwise a
    valid X-Access-Token unlocks the server key. Anything else gets a 401. If no
    token is configured the server key can't be reached at all, so a half-set-up
    deployment won't hand it out.
    """
    if settings.ALLOW_BYOK and creds and creds.credentials:
        return creds.credentials

    token = settings.ACCESS_TOKEN
    if token and x_access_token and secrets.compare_digest(x_access_token, token):
        if not settings.ANTHROPIC_API_KEY:
            raise HTTPException(
                status_code=503,
                detail="Server is not configured to generate documentation.",
            )
        return settings.ANTHROPIC_API_KEY

    raise HTTPException(
        status_code=401,
        detail="Invalid or missing access token.",
    )


@router.post("/generate", response_model=GenerateResponse)
def generate(
    request: GenerateRequest,
    _rl: None = Depends(rate_limit),
    api_key: str = Depends(authorize),
):
    target_audience = compose_audience(request.criteria)
    if not target_audience:
        raise HTTPException(
            status_code=400,
            detail="Select at least one personalisation option.",
        )

    try:
        repo_info = parse_repo_url(request.repo_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        contents = fetch_github_repo(
            repo_info,
            token=settings.GITHUB_TOKEN or None,
            max_file_size=settings.MAX_FILE_SIZE_BYTES,
            max_files=settings.MAX_FILES,
            max_total_bytes=settings.MAX_TOTAL_BYTES,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    prompt = build_prompt(contents, target_audience)

    try:
        doc_md, model_used, _params = generate_documentation(
            prompt,
            model=settings.LLM_MODEL,
            api_key=api_key,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
        )
    except RuntimeError:
        # Avoid echoing upstream/client internals to the caller.
        raise HTTPException(
            status_code=502,
            detail="Documentation generation failed. Please try again.",
        )

    return GenerateResponse(
        repository_name=contents.name,
        documentation_markdown=doc_md,
        documentation_html=render_accordion_html(doc_md),
        model_used=model_used,
        target_audience=target_audience,
    )
