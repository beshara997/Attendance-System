import json
import os
from pathlib import Path

import requests

QUIZ_DIR = Path(__file__).resolve().parent
CONFIG_FILE = QUIZ_DIR / "backends.json"
ENV_FILE = QUIZ_DIR.parents[1] / ".env"


def read_env(name):
    if os.environ.get(name):
        return os.environ[name]
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name:
                return value.strip().strip("\"'")
    return None


def load_config():
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def get_backend(name=None):
    config = load_config()
    name = name or config["active"]
    if name not in config["backends"]:
        raise KeyError(f"backend '{name}' is not in backends.json")
    return {"name": name, **config["backends"][name]}


def chat(messages, schema, backend=None, timeout=120):
    backend = backend or get_backend()

    headers = {}
    if backend.get("key_env"):
        key = read_env(backend["key_env"])
        if not key:
            raise RuntimeError(f"{backend['key_env']} is missing from .env")
        headers["Authorization"] = f"Bearer {key}"

    body = {
        "model": backend["model"],
        "temperature": 0,
        "messages": messages,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "reply", "strict": True, "schema": schema},
        },
        **backend.get("extra", {}),
    }
    response = requests.post(
        f"{backend['url']}/chat/completions", headers=headers, json=body, timeout=timeout
    )
    if not response.ok:
        raise RuntimeError(f"{backend['name']} {response.status_code}: {response.text[:300]}")
    return json.loads(response.json()["choices"][0]["message"]["content"])


if __name__ == "__main__":
    backend = get_backend()
    schema = {
        "type": "object",
        "properties": {"reply": {"type": "string"}},
        "required": ["reply"],
        "additionalProperties": False,
    }
    messages = [{"role": "user", "content": "Say hello in one word. Answer as JSON."}]
    print(backend["name"], "->", chat(messages, schema, backend))