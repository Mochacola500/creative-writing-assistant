"""
AI Model Client – Creative Writing Assistant
============================================
Unified interface for OpenAI, Anthropic, and Hugging Face models.

Design principles
-----------------
* **Single entry-point**: `complete(prompt)` is the one place where an AI
  call is made.  All feature-specific helpers delegate to it.
* **One client per session**: `AIModelClient` is instantiated once inside
  `CreativeWritingAssistant` and injected into every sub-module, so the
  underlying SDK connection is set up only once.
* **Modern SDKs**: uses openai>=1.0 and anthropic>=0.20 APIs.
* **Graceful errors**: API failures raise `RuntimeError` with a clear
  message; wrapper methods catch it and return a dict with an ``"error"``
  key so callers can decide how to handle degraded output.

Import note
-----------
``OpenAI`` and ``anthropic`` are imported at module level (with try/except)
so that ``unittest.mock.patch("src.model_client.OpenAI")`` and
``patch("src.model_client.anthropic")`` work correctly in tests.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.config import (
    API_KEYS,
    MODEL_CONFIG,
    MODEL_PARAMS,
    OPENROUTER_BASE_URL,
    OPENROUTER_HEADERS,
)

# ---------------------------------------------------------------------------
# Optional provider SDKs – imported at module level so they are patchable
# in tests via ``patch("src.model_client.OpenAI")`` etc.
# ---------------------------------------------------------------------------

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None  # type: ignore[assignment,misc]

try:
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None  # type: ignore[assignment]


class AIModelClient:
    """
    Centralised AI model client that wraps OpenAI, Anthropic, and (stub)
    Hugging Face providers behind a single interface.

    Parameters
    ----------
    model_name:
        The model identifier, e.g. ``"gpt-3.5-turbo"``, ``"gpt-4"``,
        ``"claude-3-sonnet-20240229"``.  The provider is inferred
        automatically from the name prefix.

    Example
    -------
    >>> client = AIModelClient("gpt-3.5-turbo")
    >>> reply = client.complete("Write a haiku about the sea.")
    >>> print(reply)
    """

    def __init__(
        self,
        model_name: str = "gpt-3.5-turbo",
        model_params: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.model_name = model_name
        self.provider: str = self._detect_provider(model_name)
        self._client: Any = None
        # Instance-level params: start from global defaults, then apply overrides
        self._params: Dict[str, Any] = {**MODEL_PARAMS, **(model_params or {})}
        self._setup_client()

    # ------------------------------------------------------------------
    # Initialisation helpers
    # ------------------------------------------------------------------

    def _detect_provider(self, model_name: str) -> str:
        """Infer the provider from the model-name prefix or structure.

        Detection rules (in priority order):
        1. ``openrouter`` – model name contains a slash (e.g. ``"google/gemini-2.5-flash"``)
        2. ``openai``     – starts with ``"gpt"``
        3. ``anthropic``  – starts with ``"claude"``
        4. ``huggingface``– starts with ``"bert"`` / ``"distilbert"``
        5. Fallback to ``"openai"`` for unrecognised names.
        """
        # OpenRouter models always contain a slash (provider/model-name)
        if "/" in model_name:
            return "openrouter"

        for provider, prefixes in MODEL_CONFIG["provider_prefixes"].items():
            if provider == "openrouter":
                continue  # handled above via slash detection
            if any(model_name.startswith(prefix) for prefix in prefixes):
                return provider
        return "openai"

    def _setup_client(self) -> None:
        """Initialise the provider-specific SDK client exactly once."""
        if self.provider == "openai":
            if OpenAI is None:
                raise ImportError(
                    "The 'openai' package (>=1.0) is required. "
                    "Install it with:  pip install openai"
                )
            api_key = API_KEYS["openai"]
            if not api_key:
                raise EnvironmentError(
                    "OPENAI_API_KEY is not set. "
                    "Add it to a .env file in the project root:\n"
                    "  OPENAI_API_KEY=sk-..."
                )
            self._client = OpenAI(api_key=api_key)

        elif self.provider == "openrouter":
            if OpenAI is None:
                raise ImportError(
                    "The 'openai' package (>=1.0) is required for OpenRouter. "
                    "Install it with:  pip install openai"
                )
            api_key = API_KEYS["openrouter"]
            if not api_key:
                raise EnvironmentError(
                    "OPENROUTER_API_KEY is not set. "
                    "Add it to a .env file in the project root:\n"
                    "  OPENROUTER_API_KEY=sk-or-...\n"
                    "Get your key at https://openrouter.ai/keys"
                )
            # OpenRouter exposes an OpenAI-compatible endpoint; pass optional
            # HTTP headers that identify the app in the OpenRouter dashboard.
            extra_headers = {k: v for k, v in OPENROUTER_HEADERS.items() if v}
            self._client = OpenAI(
                api_key=api_key,
                base_url=OPENROUTER_BASE_URL,
                default_headers=extra_headers if extra_headers else None,
            )

        elif self.provider == "anthropic":
            if anthropic is None:
                raise ImportError(
                    "The 'anthropic' package is required. "
                    "Install it with:  pip install anthropic"
                )
            api_key = API_KEYS["anthropic"]
            if not api_key:
                raise EnvironmentError(
                    "ANTHROPIC_API_KEY is not set. "
                    "Add it to a .env file in the project root:\n"
                    "  ANTHROPIC_API_KEY=sk-ant-..."
                )
            self._client = anthropic.Anthropic(api_key=api_key)

        elif self.provider == "huggingface":
            # Full local-model support can be added here when needed.
            # For now, the Inference API or a local pipeline would go here.
            pass

    # ------------------------------------------------------------------
    # Core interface – single AI call entry-point
    # ------------------------------------------------------------------

    def complete(self, prompt: str, max_tokens: Optional[int] = None) -> str:
        """Send *prompt* to the configured model and return the response text.

        This is **the only place** in the codebase where a live AI API call
        is made.  All feature-specific wrapper methods delegate here.

        Parameters
        ----------
        prompt:
            The full user prompt to send to the model.
        max_tokens:
            Override the default token limit from ``MODEL_PARAMS``.

        Returns
        -------
        str
            The model's response as a plain string.

        Raises
        ------
        RuntimeError
            If the underlying API call fails for any reason (network error,
            invalid key, quota exceeded, etc.).
        """
        tokens = max_tokens or self._params["max_tokens"]

        try:
            if self.provider in ("openai", "openrouter"):
                # OpenRouter uses the same OpenAI-compatible client;
                # pass the full model identifier (e.g. "google/gemini-2.5-flash").
                kwargs: dict = {
                    "model": self.model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": tokens,
                }
                # Not every OpenRouter model accepts all sampling parameters.
                # Only include them when they differ from the neutral defaults
                # so we don't cause validation errors on strict models (e.g. o-series).
                temp = self._params.get("temperature", 0.7)
                if temp is not None:
                    kwargs["temperature"] = temp
                top_p = self._params.get("top_p", 1.0)
                if top_p != 1.0:
                    kwargs["top_p"] = top_p
                freq = self._params.get("frequency_penalty", 0.0)
                if freq != 0.0:
                    kwargs["frequency_penalty"] = freq
                pres = self._params.get("presence_penalty", 0.0)
                if pres != 0.0:
                    kwargs["presence_penalty"] = pres

                response = self._client.chat.completions.create(**kwargs)
                return response.choices[0].message.content or ""

            elif self.provider == "anthropic":
                response = self._client.messages.create(
                    model=self.model_name,
                    max_tokens=tokens,
                    temperature=self._params.get("temperature", 0.7),
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text

            else:
                # Stub for providers without a full implementation yet
                return (
                    f"[Provider '{self.provider}' is not fully supported yet. "
                    f"Model: {self.model_name}]"
                )

        except Exception as exc:
            raise RuntimeError(
                f"AI call failed "
                f"(provider={self.provider}, model={self.model_name}): {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # Feature-specific wrappers
    # ------------------------------------------------------------------
    # Each method builds a focused prompt and delegates to `complete()`.
    # They return a dict so callers can inspect both the payload and
    # metadata (provider name, or an error message on failure).

    def analyze_style(self, text: str, additional_context: str = "") -> Dict[str, Any]:
        """Analyse writing style and return a result dict.

        Parameters
        ----------
        text:
            The passage to analyse.
        additional_context:
            Optional extra instructions appended to the prompt.
        """
        prompt = f"""Analyse the writing style of the following text and comment on:
- Tone and atmosphere
- Sentence structure and complexity
- Vocabulary and word choice
- Narrative techniques
- Authorial characteristics

Text:
{text}""".strip()

        if additional_context:
            prompt = f"{prompt}\n\n{additional_context}"

        try:
            return {"analysis": self.complete(prompt), "provider": self.provider}
        except RuntimeError as exc:
            return {"error": str(exc), "provider": self.provider}

    def analyze_literary_depth(
        self,
        text: str,
        focus_areas: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Analyse literary depth, optionally constrained to *focus_areas*.

        Parameters
        ----------
        text:
            The passage to evaluate.
        focus_areas:
            Specific dimensions to focus on.  Defaults to the standard five.
        """
        if focus_areas is None:
            focus_areas = [
                "character development",
                "theme",
                "symbolism",
                "narrative structure",
                "emotional depth",
            ]

        areas_str = ", ".join(focus_areas)
        prompt = f"""Analyse the literary depth of the following text.
Focus areas: {areas_str}

Provide a structured evaluation covering:
1. Character development
2. Thematic depth and exploration
3. Symbolic elements and their meanings
4. Narrative structure
5. Emotional impact and reader engagement

Text:
{text}""".strip()

        try:
            return {"analysis": self.complete(prompt), "provider": self.provider}
        except RuntimeError as exc:
            return {"error": str(exc), "provider": self.provider}

    def classify_genre(self, text: str) -> Dict[str, Any]:
        """Classify the genre(s) of *text*.

        Parameters
        ----------
        text:
            The passage (or genre description) to classify.
        """
        prompt = f"""Classify the genre(s) of the following text, considering:
- Narrative elements and conventions
- Setting and atmosphere
- Character archetypes
- Plot structure
- Thematic content

Provide the most likely genre(s) with a confidence score for each.

Text:
{text}""".strip()

        try:
            return {
                "classification": self.complete(prompt),
                "provider": self.provider,
            }
        except RuntimeError as exc:
            return {"error": str(exc), "provider": self.provider}

    def suggest_plot_development(
        self,
        story_elements: Dict[str, Any],
        genre: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate plot development suggestions from *story_elements*.

        Parameters
        ----------
        story_elements:
            Keys such as ``characters``, ``setting``, ``theme``, ``conflict``.
        genre:
            Optional genre context to shape suggestions.
        """
        lines: List[str] = [
            "Based on the following story elements, suggest 5-10 specific "
            "plot development ideas:"
        ]

        if genre:
            lines.append(f"Genre context: {genre}")

        for key, val in story_elements.items():
            formatted = ", ".join(val) if isinstance(val, list) else str(val)
            lines.append(f"- {key}: {formatted}")

        lines.append(
            "\nFor each suggestion include considerations for character growth, "
            "conflict escalation, tension, and resolution."
        )

        prompt = "\n".join(lines)

        try:
            return {
                "suggestions": self.complete(prompt),
                "provider": self.provider,
            }
        except RuntimeError as exc:
            return {"error": str(exc), "provider": self.provider}
