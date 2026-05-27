from pydantic import BaseModel


class GenerateRequest(BaseModel):
    repo_url: str
    # Personalisation options selected in the UI; at least one is required.
    criteria: list[str] = []


class GenerateResponse(BaseModel):
    repository_name: str
    documentation_markdown: str
    documentation_html: str
    model_used: str
    target_audience: str | None = None
