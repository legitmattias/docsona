import json

import litellm


def generate_documentation(
    prompt: str,
    *,
    model: str,
    api_key: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 4096,
) -> tuple[str, str, str]:
    """Generate documentation from a prompt via litellm.

    Pass api_key to use a specific key (BYOK); leave it None and litellm picks
    the key up from the environment. Model and limits are arguments, not globals,
    so this module has no app dependencies.

    Returns (documentation_text, model_used, generation_params_json).
    """
    kwargs = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if api_key:
        kwargs["api_key"] = api_key

    try:
        response = litellm.completion(**kwargs)
    except Exception as e:
        raise RuntimeError(f"LLM call failed: {e}") from e

    text = response.choices[0].message.content

    params = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    return text, model, json.dumps(params)
