"""
Configuration module for AI models in Creative Writing Assistant
"""

import os

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# AI Model Configuration
MODEL_CONFIG = {
    "default_model": "gpt-3.5-turbo",
    "available_models": {
        "openai": [
            "gpt-3.5-turbo",
            "gpt-4",
            "gpt-4-turbo",
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4.1",
            "gpt-4.1-mini",
            "gpt-4.1-nano",
        ],
        "anthropic": [
            "claude-2",
            "claude-3-sonnet-20240229",
            "claude-3-5-sonnet-20241022",
            "claude-3-7-sonnet-20250219",
        ],
        "openrouter": [
            # ── Tier 1: 최고 품질 (구조화 출력 완벽 지원) ──────────────────────
            "anthropic/claude-sonnet-4.6",  # $3/$15  · 1M ctx  · ★ 1순위
            "google/gemini-2.5-pro",  # $1.25/$10 · 1M ctx · ★ 2순위
            "openai/gpt-4.1",  # $2/$8   · 1M ctx  · ★ 3순위
            "anthropic/claude-opus-4.6",  # $5/$25  · 1M ctx  · 최고 품질
            # ── Tier 2: 밸런스 (가성비 + 품질) ────────────────────────────────
            "google/gemini-2.5-flash",  # $0.30/$2.50 · 1M ctx · 최고 가성비
            "mistralai/mistral-medium-3.1",  # $0.40/$2.00 · lechmazur V3 5위
            "deepseek/deepseek-v3.2",  # $0.26/$0.42 · 초저비용
            "mistralai/mistral-large-2512",  # $0.50/$1.50 · 오픈소스
            "moonshotai/kimi-k2",  # $0.57/$2.30 · lechmazur V3 4위
            # ── Tier 3: 창작 전문화 (Style Simulation 특화) ────────────────────
            "aion-labs/aion-2.0",  # $0.80/$1.60 · 롤플레이·스타일 특화
            "thedrummer/cydonia-24b-v4.1",  # $0.30/$0.50 · 창작·프롬프트 준수
            "sao10k/l3.3-euryale-70b",  # $0.65/$0.75 · 창작 롤플레이
        ],
        "huggingface": [
            "bert-base-uncased",
            "distilbert-base-uncased",
        ],
    },
    # Prefix / pattern map used by AIModelClient to detect the provider
    # from a model name.
    #   • openrouter  – model name contains a slash  (e.g. "google/gemini-2.5-flash")
    #   • openai      – starts with "gpt"
    #   • anthropic   – starts with "claude"
    #   • huggingface – starts with "bert" or "distilbert"
    "provider_prefixes": {
        "openrouter": ["/"],  # sentinel: contains a slash
        "openai": ["gpt"],
        "anthropic": ["claude"],
        "huggingface": ["bert", "distilbert"],
    },
    # Human-readable labels shown in the settings UI
    "provider_labels": {
        "openai": "OpenAI",
        "anthropic": "Anthropic",
        "openrouter": "OpenRouter (400+ models)",
        "huggingface": "Hugging Face",
    },
    # Tier descriptions used in the help / settings menu
    "openrouter_tiers": {
        "tier1_best_quality": [
            "anthropic/claude-sonnet-4.6",
            "google/gemini-2.5-pro",
            "openai/gpt-4.1",
            "anthropic/claude-opus-4.6",
        ],
        "tier2_balanced": [
            "google/gemini-2.5-flash",
            "mistralai/mistral-medium-3.1",
            "deepseek/deepseek-v3.2",
            "mistralai/mistral-large-2512",
            "moonshotai/kimi-k2",
        ],
        "tier3_creative": [
            "aion-labs/aion-2.0",
            "thedrummer/cydonia-24b-v4.1",
            "sao10k/l3.3-euryale-70b",
        ],
    },
}

# API Keys – loaded from environment variables (never hard-code these)
API_KEYS = {
    "openai": os.getenv("OPENAI_API_KEY", ""),
    "anthropic": os.getenv("ANTHROPIC_API_KEY", ""),
    "openrouter": os.getenv("OPENROUTER_API_KEY", ""),
    "huggingface": os.getenv("HUGGINGFACE_API_KEY", ""),
}

# Default generation parameters shared across all providers
MODEL_PARAMS = {
    "max_tokens": 1000,
    "temperature": 0.7,
    "top_p": 1.0,
    "frequency_penalty": 0.0,
    "presence_penalty": 0.0,
}

# OpenRouter base URL (OpenAI-compatible)
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Optional HTTP headers sent with every OpenRouter request.
# Set OPENROUTER_SITE_URL / OPENROUTER_APP_NAME in your .env to identify
# your app in the OpenRouter dashboard (recommended but not required).
OPENROUTER_HEADERS = {
    "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", ""),
    "X-Title": os.getenv("OPENROUTER_APP_NAME", "Creative Writing Assistant"),
}
