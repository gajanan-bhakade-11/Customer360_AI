import httpx
from app.core.config import get_settings


def generate_recommendations(aggregate: dict) -> dict[str, str]:
    settings = get_settings()
    prompt = (
        "You are a customer-retention analyst. Use only the aggregate dataset metrics below. "
        "Return three prioritized, practical business recommendations. Tie each recommendation "
        "to a metric, avoid claiming causation, and do not invent customer-level facts.\n\n"
        f"Aggregate metrics: {aggregate}"
    )
    try:
        response = httpx.post(
            f"{settings.ollama_base_url.rstrip('/')}/api/chat",
            json={
                "model": settings.ollama_model,
                "stream": False,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=settings.ollama_timeout_seconds,
        )
    except httpx.RequestError as exc:
        raise RuntimeError(
            "Could not connect to local Ollama. Start Ollama and make the configured model available."
        ) from exc

    if response.is_error:
        raise RuntimeError(
            f"Local Ollama returned HTTP {response.status_code}. Check that it is running and "
            f"the configured model '{settings.ollama_model}' is installed."
        )

    try:
        content = response.json()["message"]["content"]
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError("Local Ollama returned an unexpected response.") from exc
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Local Ollama returned an empty recommendation.")

    return {
        "recommendations": content.strip(),
        "provider": "Local Ollama",
        "source": "Generated from aggregate dataset metrics only; no customer-level records were sent.",
    }
