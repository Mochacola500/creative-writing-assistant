"""
Creative Writing Assistant – unified entry point
================================================
Creates a **single** ``AIModelClient`` instance and injects it into every
sub-module, so the underlying SDK connection is established exactly once per
session.

Architecture
------------

    CreativeWritingAssistant
    └── AIModelClient  ← created once, shared across all sub-modules
         ├── StyleAnalyzer(model_client)
         ├── LiteraryDepthAnalyzer(model_client)
         ├── GenreEngine(model_client)
         └── PlotSuggester(model_client)

Usage
-----

    from src.writer_assistant import CreativeWritingAssistant

    assistant = CreativeWritingAssistant("gpt-3.5-turbo")

    results   = assistant.analyze_text("The old lighthouse stood on the cliffs…")
    simulated = assistant.generate_style_simulation("ernest_hemingway", text)
    guidelines= assistant.get_genre_guidelines("mystery")
    plot      = assistant.suggest_plot_development({"setting": ["lighthouse"]})
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from src.config import MODEL_CONFIG
from src.genre_engine import GenreEngine
from src.literary_depth import LiteraryDepthAnalyzer
from src.model_client import AIModelClient
from src.novel_generator import NovelGenerator
from src.plot_suggester import PlotSuggester
from src.style_analyzer import StyleAnalyzer


class CreativeWritingAssistant:
    """
    Unified creative writing assistant.

    All analysis sub-modules share a single ``AIModelClient`` so that the
    underlying SDK connection is initialised only once per session.

    Parameters
    ----------
    model_name:
        AI model identifier.  The provider is inferred automatically from
        the name prefix:

        * ``"gpt-*"``     → OpenAI  (requires ``OPENAI_API_KEY``)
        * ``"claude-*"``  → Anthropic (requires ``ANTHROPIC_API_KEY``)
        * ``"bert-*"`` / ``"distilbert-*"`` → Hugging Face (stub)

        Defaults to ``MODEL_CONFIG["default_model"]`` (``"gpt-3.5-turbo"``).

    model_params:
        Optional dict of generation parameter overrides, e.g.
        ``{"temperature": 0.9, "max_tokens": 2000}``.  Values are merged
        over the global defaults in ``src/config.py`` and forwarded to
        :class:`~src.model_client.AIModelClient`.

    Attributes
    ----------
    model_client : AIModelClient | None
        The shared AI client.  ``None`` when initialisation fails (e.g.
        missing API key); sub-modules still work in offline / heuristic mode.
    style_analyzer : StyleAnalyzer
    literary_depth_analyzer : LiteraryDepthAnalyzer
    genre_engine : GenreEngine
    plot_suggester : PlotSuggester
    """

    def __init__(
        self,
        model_name: str = MODEL_CONFIG["default_model"],
        model_params: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.model_name = model_name
        self.model_params: Dict[str, Any] = model_params or {}

        # ------------------------------------------------------------------
        # Initialise the single shared AI client
        # ------------------------------------------------------------------
        self.model_client: Optional[AIModelClient] = None
        try:
            self.model_client = AIModelClient(
                model_name, model_params=self.model_params
            )
            print(
                f"✓ AI model '{model_name}' "
                f"(provider: {self.model_client.provider}) configured successfully."
            )
        except (EnvironmentError, ImportError) as exc:
            print(f"⚠  AI model configuration failed: {exc}")
            print(
                "   Continuing in offline mode – heuristic analysis only.\n"
                "   To enable AI features, add your API key to a .env file:\n"
                "     OPENAI_API_KEY=sk-...\n"
                "   Or set ANTHROPIC_API_KEY=sk-ant-... for Anthropic models."
            )

        # ------------------------------------------------------------------
        # Inject the shared client into every sub-module
        # ------------------------------------------------------------------
        self.style_analyzer = StyleAnalyzer(self.model_client)
        self.literary_depth_analyzer = LiteraryDepthAnalyzer(self.model_client)
        self.genre_engine = GenreEngine(self.model_client)
        self.plot_suggester = PlotSuggester(self.model_client)
        self.novel_generator = NovelGenerator(self.model_client)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze_text(
        self,
        text: str,
        *,
        style_analysis: bool = True,
        depth_analysis: bool = True,
        genre_analysis: bool = True,
    ) -> Dict[str, Any]:
        """
        Run a comprehensive analysis on *text*.

        Parameters
        ----------
        text:
            The prose passage to analyse.
        style_analysis:
            Include writing-style analysis (metrics + AI description).
        depth_analysis:
            Include literary-depth evaluation (character, theme, symbolism…).
        genre_analysis:
            Include genre classification.

        Returns
        -------
        Dict[str, Any]
            A dict whose keys are the enabled analysis types:

            * ``"style_analysis"``  – result of :meth:`StyleAnalyzer.analyze_style`
            * ``"literary_depth"``  – result of :meth:`LiteraryDepthAnalyzer.analyze_depth`
            * ``"genre_analysis"``  – result of :meth:`GenreEngine.classify_genre`
        """
        if not text or not text.strip():
            return {"error": "No text provided for analysis."}

        results: Dict[str, Any] = {}

        if style_analysis:
            print("🔍 Analysing writing style…")
            results["style_analysis"] = self.style_analyzer.analyze_style(text)

        if depth_analysis:
            print("📚 Analysing literary depth…")
            results["literary_depth"] = self.literary_depth_analyzer.analyze_depth(text)

        if genre_analysis:
            print("🎭 Classifying genre…")
            results["genre_analysis"] = self.genre_engine.classify_genre(text)

        return results

    def generate_style_simulation(
        self,
        author_name: str,
        sample_text: str,
        output_length: int = 500,
        language: str = "English",
    ) -> str:
        """
        Generate a passage written in the style of *author_name*.

        Parameters
        ----------
        author_name:
            Case-insensitive key from :attr:`StyleAnalyzer.AUTHOR_PROFILES`,
            e.g. ``"ernest_hemingway"``, ``"agatha_christie"``.
        sample_text:
            A reference passage used as stylistic context.
        output_length:
            Approximate target word count of the generated passage.
        language:
            Target language for the generated text.

        Returns
        -------
        str
            The generated text, or an error / warning message.
        """
        print(f"✍️  Simulating style of {author_name.replace('_', ' ').title()}…")
        return self.style_analyzer.simulate_style(
            author_name, sample_text, output_length, language
        )

    def suggest_plot_development(
        self,
        story_elements: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Return plot development suggestions for the given story elements.

        Parameters
        ----------
        story_elements:
            A dict describing the story.  Common keys:

            * ``"characters"``  – list of character names or roles
            * ``"setting"``     – list of setting descriptors
            * ``"theme"``       – list of themes
            * ``"conflict"``    – list of conflict types or descriptions

        Returns
        -------
        Dict[str, Any]
            Contains ``"ai_suggestions"``, ``"traditional_suggestions"``,
            ``"combined_suggestions"``, ``"plot_structure_recommendations"``,
            and ``"conflict_development"``.
        """
        if not story_elements:
            return {"error": "No story elements provided."}

        print("📖 Generating plot development suggestions…")
        return self.plot_suggester.suggest_development(story_elements)

    def get_genre_guidelines(self, genre: str) -> Dict[str, Any]:
        """
        Return genre-specific writing guidelines.

        Parameters
        ----------
        genre:
            A genre name, e.g. ``"mystery"``, ``"fantasy"``,
            ``"science_fiction"``, ``"psychological_thriller"``,
            ``"literary_fiction"``, ``"romance"``.  Case-insensitive.

        Returns
        -------
        Dict[str, Any]
            Guidelines, characteristics, AI-enhanced advice, and
            recommendations for the requested genre.  Returns an error dict
            if the genre is not recognised.
        """
        if not genre or not genre.strip():
            return {"error": "No genre name provided."}

        print(f"📚 Retrieving guidelines for '{genre}'…")
        return self.genre_engine.get_guidelines(genre)

    def get_available_models(self) -> Dict[str, Any]:
        """
        Return the currently configured model and all available models
        grouped by provider.

        Returns
        -------
        Dict[str, Any]
            Keys: ``"current_model"``, ``"provider"``, ``"available_models"``.
        """
        return {
            "current_model": self.model_name,
            "provider": (self.model_client.provider if self.model_client else "none"),
            "available_models": MODEL_CONFIG["available_models"],
        }

    def get_available_authors(self) -> list:
        """
        Return the list of author names available for style simulation.

        Returns
        -------
        list of str
            Author keys from :attr:`StyleAnalyzer.AUTHOR_PROFILES`.
        """
        return list(StyleAnalyzer.AUTHOR_PROFILES.keys())

    def get_available_genres(self) -> list:
        """
        Return the list of genre names available for classification and guidelines.

        Returns
        -------
        list of str
            Genre keys from :attr:`GenreEngine.GENRES`.
        """
        return list(GenreEngine.GENRES.keys())

    def generate_novel(
        self,
        author_name: str,
        background: str,
        num_chapters: int = 5,
        chapter_length_words: int = 800,
        language: str = "English",
    ) -> Dict[str, Any]:
        """
        Generate a multi-chapter novel in the style of *author_name*.

        Parameters
        ----------
        author_name:
            Case-insensitive key from :attr:`StyleAnalyzer.AUTHOR_PROFILES`.
        background:
            User-provided premise / setting / background for the story.
        num_chapters:
            Number of chapters to generate.
        chapter_length_words:
            Approximate word count per chapter.
        language:
            Target language for the generated text.

        Returns
        -------
        Dict[str, Any]
            Contains ``"title"``, ``"author"``, ``"chapters"``, ``"full_text"``,
            and optionally ``"error"`` on failure.
        """
        print(f"  Generating novel in the style of {author_name.replace('_', ' ').title()}...")
        return self.novel_generator.generate_novel(
            author_name, background, num_chapters, chapter_length_words, language
        )

    def __repr__(self) -> str:
        provider = self.model_client.provider if self.model_client else "offline"
        params_hint = ""
        if self.model_params:
            temp = self.model_params.get("temperature")
            tokens = self.model_params.get("max_tokens")
            parts = []
            if temp is not None:
                parts.append(f"temp={temp}")
            if tokens is not None:
                parts.append(f"max_tokens={tokens}")
            if parts:
                params_hint = f", {', '.join(parts)}"
        return (
            f"CreativeWritingAssistant("
            f"model='{self.model_name}', provider='{provider}'{params_hint})"
        )


# ---------------------------------------------------------------------------
# Quick demo when the module is run directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("   Creative Writing Assistant – Quick Demo")
    print("=" * 60)

    assistant = CreativeWritingAssistant("gpt-3.5-turbo")
    print(f"\n{assistant}\n")

    SAMPLE = (
        "The old lighthouse stood on the cliffs, its beacon cutting through "
        "the fog like a sword pointing toward the sea. Behind its weathered "
        "walls, secrets waited in the darkness. The waves crashed against "
        "the rocks below, creating a rhythm that echoed the keeper's heartbeat."
    )

    # --- 1. Full text analysis ---
    print("=" * 60)
    print("1. COMPREHENSIVE TEXT ANALYSIS")
    print("=" * 60)
    results = assistant.analyze_text(SAMPLE)
    print(f"   Sections returned: {list(results.keys())}")

    # --- 2. Style simulation ---
    print("\n" + "=" * 60)
    print("2. STYLE SIMULATION – Ernest Hemingway")
    print("=" * 60)
    sim = assistant.generate_style_simulation("ernest_hemingway", SAMPLE, 200)
    preview = sim[:300] + ("…" if len(sim) > 300 else "")
    print(preview)

    # --- 3. Genre guidelines ---
    print("\n" + "=" * 60)
    print("3. GENRE GUIDELINES – Mystery")
    print("=" * 60)
    guidelines = assistant.get_genre_guidelines("mystery")
    print(f"   Keys: {list(guidelines.keys())}")

    # --- 4. Plot development ---
    print("\n" + "=" * 60)
    print("4. PLOT DEVELOPMENT SUGGESTIONS")
    print("=" * 60)
    story = {
        "characters": ["lighthouse keeper", "investigator", "mysterious stranger"],
        "setting": ["lighthouse", "cliff", "stormy night"],
        "theme": ["isolation", "hidden truth", "redemption"],
        "conflict": ["mystery to solve", "external threat", "internal guilt"],
    }
    suggestions = assistant.suggest_plot_development(story)
    print(f"   Sections returned: {list(suggestions.keys())}")

    # --- 5. Utility helpers ---
    print("\n" + "=" * 60)
    print("5. AVAILABLE AUTHORS & GENRES")
    print("=" * 60)
    print(f"   Authors : {assistant.get_available_authors()}")
    print(f"   Genres  : {assistant.get_available_genres()}")
    print(f"   Models  : {assistant.get_available_models()}")

    print("\n" + "=" * 60)
    print("   Demo complete.")
    print("=" * 60)
