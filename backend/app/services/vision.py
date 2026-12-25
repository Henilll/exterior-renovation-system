"""Optional vision analysis using Gemini or Groq free-tier accounts."""
import base64
import io
import json
import re
import httpx
from fastapi import HTTPException
from .. import config


def analyze(image, prompt):
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "JPEG", quality=85)
    encoded = base64.b64encode(buf.getvalue()).decode()
    provider = config.VISION_PROVIDER
    if not config.VISION_KEY or provider not in ("gemini", "groq"):
        raise HTTPException(503, "Configure a Gemini or Groq vision key in .env.")
    try:
        with httpx.Client(timeout=90) as client:
            if provider == "gemini":
                model = config.VISION_MODEL or "gemini-3.5-flash-lite"
                if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
                    raise HTTPException(503, "Invalid Gemini vision model name.")
                response = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": config.VISION_KEY},
                    json={"contents": [{"parts": [{"text": prompt}, {"inlineData": {
                        "mimeType": "image/jpeg", "data": encoded}}]}],
                        "generationConfig": {"responseMimeType": "application/json"}},
                )
            else:
                model = config.VISION_MODEL or "qwen/qwen3.8-27b"
                response = client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {config.VISION_KEY}"},
                    json={"model": model, "messages": [{"role": "user", "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + encoded}}
                    ]}], "max_completion_tokens": 3000},
                )
            if not response.is_success:
                messages = {401: "Vision API key was rejected.", 403: "Vision model access was denied.",
                            404: f"{provider.title()} model '{model}' was not found. Check VISION_MODEL in .env, or leave it blank to use the current default, then restart the backend.",
                            429: "Free-tier vision quota reached. Retry later or use local editing."}
                raise HTTPException(502, messages.get(response.status_code,
                    f"Vision provider returned HTTP {response.status_code}. Check the model and free-tier availability."))
            data = response.json()
            if provider == "gemini":
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
            else:
                text = data["choices"][0]["message"]["content"]
        text = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip(), flags=re.I)
        return json.loads(text)
    except httpx.TimeoutException:
        raise HTTPException(504, "Vision provider timed out. Retry or use the manual editor.")
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        raise HTTPException(502, "Vision provider returned an invalid response. Retry or draw regions manually.")
