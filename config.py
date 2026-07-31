# ══════════════════════════════════════════════════════════════
# Configuration — Groq Cloud API
# ══════════════════════════════════════════════════════════════

import os
import json

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

# Default settings
DEFAULTS = {
    "groq_api_key": "",
    "groq_model": "llama-3.3-70b-versatile",
    "temperature": 0.1,
    "max_tokens": 512,
    "timeout": 60,
}

GROQ_MODELS = [
    ("llama-3.3-70b-versatile", "Llama 3.3 70B (Smart)"),
    ("meta-llama/llama-4-scout-17b-16e-instruct", "Llama 4 Scout 17B (New)"),
    ("llama-3.1-8b-instant", "Llama 3.1 8B (Fast)"),
]

# Models that don't support response_format json_object
NO_JSON_MODE_MODELS = {
    "meta-llama/llama-4-scout-17b-16e-instruct",
}


def load_config():
    """Load config from JSON file, or create with defaults."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                saved = json.load(f)
            # Merge with defaults (in case new keys were added)
            config = {**DEFAULTS, **saved}
            return config
        except Exception:
            pass
    return dict(DEFAULTS)


def save_config(config):
    """Save config to JSON file."""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def get_api_key():
    """Get API key from config or environment."""
    config = load_config()
    return config.get("groq_api_key") or os.environ.get("GROQ_API_KEY", "")
