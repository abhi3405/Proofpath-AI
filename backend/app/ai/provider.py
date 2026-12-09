"""Provider adapter. Real HTTP calls only; if no provider is configured we raise AINotConfigured (never fake output)."""
import time, json, logging, httpx
from ..core.config import settings
log = logging.getLogger("proofpath.ai")

class AIError(Exception): pass
class AINotConfigured(AIError):
    def __init__(self): super().__init__("No AI provider is configured. Set AI_PROVIDER and the matching API key in the backend .env file.")

DEFAULT_MODELS = {"openai": "gpt-4o-mini", "anthropic": "claude-sonnet-4-5", "gemini": "gemini-2.0-flash"}

def _post(url, headers, payload):
    last = None
    for attempt in range(3):
        try:
            r = httpx.post(url, headers=headers, json=payload, timeout=settings.AI_TIMEOUT)
            if r.status_code in (429, 500, 502, 503, 504): last = f"HTTP {r.status_code}"; time.sleep(1.5 * (2 ** attempt)); continue
            if r.status_code >= 400: raise AIError(f"Provider returned HTTP {r.status_code}")
            return r.json()
        except httpx.HTTPError as e:
            last = str(e); time.sleep(1.5 * (2 ** attempt))
    raise AIError(f"AI provider unavailable ({last}). Please try again later. You were not charged.")

def complete(system: str, messages: list[dict], max_tokens: int = 900) -> tuple[str, int, int]:
    """Returns (text, tokens_in, tokens_out)."""
    if not settings.ai_configured: raise AINotConfigured()
    p = settings.AI_PROVIDER; model = settings.AI_MODEL or DEFAULT_MODELS[p]
    if p == "openai":
        d = _post(settings.OPENAI_BASE_URL.rstrip("/") + "/chat/completions", {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                  {"model": model, "max_tokens": max_tokens, "messages": [{"role": "system", "content": system}] + messages})
        u = d.get("usage", {}); return d["choices"][0]["message"]["content"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    if p == "anthropic":
        d = _post("https://api.anthropic.com/v1/messages", {"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                  {"model": model, "max_tokens": max_tokens, "system": system, "messages": messages})
        u = d.get("usage", {}); return "".join(b.get("text", "") for b in d["content"]), u.get("input_tokens", 0), u.get("output_tokens", 0)
    if p == "gemini":
        d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", {"x-goog-api-key": settings.GEMINI_API_KEY},
                  {"systemInstruction": {"parts": [{"text": system}]}, "generationConfig": {"maxOutputTokens": max_tokens},
                   "contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]} for m in messages]})
        u = d.get("usageMetadata", {}); return d["candidates"][0]["content"]["parts"][0]["text"], u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0)
    raise AINotConfigured()

def complete_json(system: str, prompt: str, max_tokens=1200):
    text, a, b = complete(system + " Respond with valid JSON only, no markdown fences.", [{"role": "user", "content": prompt}], max_tokens)
    text = text.strip().strip("`")
    if text.lower().startswith("json"): text = text[4:]
    try: return json.loads(text), a, b
    except Exception: raise AIError("The AI response could not be parsed. You were not charged.")
