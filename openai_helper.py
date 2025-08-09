#!/usr/bin/env python3
"""OpenAI helper to return ONLY a common name (lowercase, spaces) or 'unknown'.
Reads key from env OPENAI_API_KEY or config.yaml openai.api_key.
"""
import os, base64, yaml, re

def _read_api_key_from_config():
    try:
        with open("config.yaml") as f:
            cfg = yaml.safe_load(f) or {}
            return (cfg.get("openai") or {}).get("api_key")
    except Exception:
        return None

def load_api_key() -> str:
    k = os.getenv("OPENAI_API_KEY")
    if k: return k
    k = _read_api_key_from_config()
    if k: return k
    raise RuntimeError("OpenAI API key not set. Set env OPENAI_API_KEY or config.yaml openai.api_key")

def encode_image_b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def guess_common_name(image_path: str, model: str = None) -> str:
    api_key = load_api_key()
    try:
        from openai import OpenAI
    except Exception as e:
        raise RuntimeError("Missing 'openai' package. Install with: pip install openai") from e

    model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    client = OpenAI(api_key=api_key)

    b64 = encode_image_b64(image_path)
    prompt = (
        "You are a bird ID helper for AUSTRALIA, focused on Canberra/ACT region. "
        "Consider common backyard species around Canberra and ACT. "
        "Return ONLY the bird's COMMON NAME in Australian English, all lowercase, spaces, no punctuation. "
        "If unsure or not a bird, return exactly: unknown"
    )
    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.1,
            max_tokens=10,
            messages=[
                {"role": "system", "content": "Respond with only the common name, no extra words."},
                {"role": "user", "content": [
                    {"type":"text","text": prompt},
                    {"type":"image_url","image_url":{"url": f"data:image/jpeg;base64,{b64}"}}
                ]}
            ],
        )
        text = (resp.choices[0].message.content or "").strip().lower()
        text = re.sub(r"[^a-z\s\-]", "", text).strip()
        return text if text else "unknown"
    except Exception:
        return "unknown"