"""Talks to the LLMs. Every provider uses the same OpenAI-compatible API."""

import os
import re
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)

# Where each provider lives and which .env key it needs 
PROVIDERS = {
    "ollama": {"url": "http://localhost:11434/v1", "key_env": None},
    "groq": {"url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY"},
    "openrouter": {"url": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY"},
}

# Model name -> provider that serves it
MODELS = {
    "qwen2.5-coder": "ollama",
    "deepseek-coder-v2": "ollama",
    "llama3.3": "ollama",
    "openai/gpt-oss-120b": "groq",
    "qwen/qwen3-coder-30b-a3b-instruct": "openrouter",
}
MODEL_NAMES = list(MODELS)

_clients = {}  # clients are created only when first needed


def get_client(model):
    """Create (once) and return the client for the model's provider."""
    provider = MODELS[model]
    if provider not in _clients:
        cfg = PROVIDERS[provider]
        key = os.getenv(cfg["key_env"]) if cfg["key_env"] else "ollama"
        if not key:
            raise RuntimeError(f"{cfg['key_env']} is not set in your .env file")
        _clients[provider] = OpenAI(api_key=key, base_url=cfg["url"])
    return _clients[provider]


def ask(model, messages):
    """Send the chat messages to the model and return its text reply."""
    client = get_client(model)
    response = client.chat.completions.create(
        model=model, messages=messages, temperature=0
    )
    return response.choices[0].message.content or ""


def extract_code(reply):
    """Pull the C++ code out of the reply (removes markdown fences and <think> text)."""
    reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.DOTALL)
    blocks = re.findall(r"```(?:cpp|c\+\+|cc)?\s*\n(.*?)```", reply, re.DOTALL)
    if blocks:
        return max(blocks, key=len).strip()
    return reply.strip()
