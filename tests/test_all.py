"""
Tests for the Creative Writing Assistant
=========================================
All tests use ``unittest.mock`` to patch the AI layer, so the suite runs
fully offline without requiring real API keys.

Test structure
--------------
* ``TestAIModelClient``        – unit tests for the shared AI client
* ``TestStyleAnalyzer``        – unit tests for writing-style analysis
* ``TestLiteraryDepthAnalyzer``– unit tests for literary-depth evaluation
* ``TestGenreEngine``          – unit tests for genre classification & guidelines
* ``TestPlotSuggester``        – unit tests for plot-development suggestions
* ``TestCreativeWritingAssistant`` – integration tests for the unified entry-point
"""

from __future__ import annotations

import os
import sys
from typing import Any
from unittest.mock import MagicMock, PropertyMock, patch

import pytest

# Make sure the project root is on the path when running with pytest from
# the repo root or from the tests/ directory.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config import MODEL_CONFIG, MODEL_PARAMS
from src.genre_engine import GenreEngine
from src.literary_depth import LiteraryDepthAnalyzer
from src.model_client import AIModelClient
from src.plot_suggester import PlotSuggester
from src.style_analyzer import StyleAnalyzer
from src.writer_assistant import CreativeWritingAssistant

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_TEXT = (
    "The old lighthouse stood on the cliffs, its beacon cutting through the fog "
    "like a sword pointing toward the sea. Behind its weathered walls, secrets "
    "waited in the darkness. The waves crashed against the rocks below, creating "
    "a constant rhythm that seemed to echo the beating of the old keeper's heart."
)

STORY_ELEMENTS = {
    "characters": ["lighthouse keeper", "investigator", "mysterious stranger"],
    "setting": ["lighthouse", "cliff", "stormy night"],
    "theme": ["isolation", "hidden truth", "redemption"],
    "conflict": ["mystery to solve", "external threat", "internal guilt"],
}


def make_mock_client(
    complete_return: str = "Mock AI response.",
) -> MagicMock:
    """
    Return a ``MagicMock`` that behaves like an ``AIModelClient``.

    The ``complete`` method returns *complete_return*.
    All wrapper methods (``analyze_style``, etc.) delegate to ``complete``
    via the real implementation, but here we shortcut them individually so
    tests don't have to wire the full call chain.
    """
    client = MagicMock(spec=AIModelClient)
    client.provider = "openai"
    client.model_name = "gpt-3.5-turbo"
    client.complete.return_value = complete_return

    # Wrapper-method return shapes expected by sub-modules
    client.analyze_style.return_value = {
        "analysis": complete_return,
        "provider": "openai",
    }
    client.analyze_literary_depth.return_value = {
        "analysis": complete_return,
        "provider": "openai",
    }
    client.classify_genre.return_value = {
        "classification": complete_return,
        "provider": "openai",
    }
    client.suggest_plot_development.return_value = {
        "suggestions": complete_return,
        "provider": "openai",
    }
    return client


# ---------------------------------------------------------------------------
# TestAIModelClient
# ---------------------------------------------------------------------------


class TestAIModelClient:
    """Unit tests for AIModelClient (provider detection & interface shape)."""

    def test_detect_openai_provider(self):
        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", MagicMock()):
                client = AIModelClient("gpt-3.5-turbo")
        assert client.provider == "openai"

    def test_detect_anthropic_provider(self):
        with patch(
            "src.model_client.API_KEYS",
            {"openai": "", "anthropic": "sk-ant-test", "huggingface": ""},
        ):
            with patch("src.model_client.anthropic") as mock_anthropic:
                mock_anthropic.Anthropic.return_value = MagicMock()
                client = AIModelClient("claude-3-sonnet-20240229")
        assert client.provider == "anthropic"

    def test_detect_huggingface_provider(self):
        """HuggingFace provider is detected but no client is set up (stub)."""
        with patch(
            "src.model_client.API_KEYS",
            {"openai": "", "anthropic": "", "huggingface": "hf-test"},
        ):
            # HF path doesn't import anything, so no patching needed
            client = AIModelClient.__new__(AIModelClient)
            client.model_name = "bert-base-uncased"
            client.provider = client._detect_provider("bert-base-uncased")
        assert client.provider == "huggingface"

    def test_unknown_model_defaults_to_openai(self):
        client = AIModelClient.__new__(AIModelClient)
        assert client._detect_provider("some-unknown-model") == "openai"

    def test_missing_openai_key_raises(self):
        with patch(
            "src.model_client.API_KEYS",
            {"openai": "", "anthropic": "", "huggingface": ""},
        ):
            with pytest.raises(EnvironmentError, match="OPENAI_API_KEY"):
                AIModelClient("gpt-3.5-turbo")

    def test_missing_anthropic_key_raises(self):
        with patch(
            "src.model_client.API_KEYS",
            {"openai": "", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.anthropic"):
                with pytest.raises(EnvironmentError, match="ANTHROPIC_API_KEY"):
                    AIModelClient("claude-2")

    def test_complete_openai_success(self):
        mock_openai_client = MagicMock()
        mock_openai_client.chat.completions.create.return_value.choices[
            0
        ].message.content = "Hello from OpenAI"

        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", return_value=mock_openai_client):
                client = AIModelClient("gpt-3.5-turbo")

        result = client.complete("Say hello")
        assert result == "Hello from OpenAI"

    def test_complete_raises_runtime_error_on_failure(self):
        mock_openai_client = MagicMock()
        mock_openai_client.chat.completions.create.side_effect = Exception(
            "quota exceeded"
        )

        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", return_value=mock_openai_client):
                client = AIModelClient("gpt-3.5-turbo")

        with pytest.raises(RuntimeError, match="AI call failed"):
            client.complete("This will fail")

    def test_analyze_style_returns_dict_with_analysis_key(self):
        mock_openai_client = MagicMock()
        mock_openai_client.chat.completions.create.return_value.choices[
            0
        ].message.content = "Style analysis result"

        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", return_value=mock_openai_client):
                client = AIModelClient("gpt-3.5-turbo")

        result = client.analyze_style("Some text")
        assert "analysis" in result
        assert result["analysis"] == "Style analysis result"
        assert result["provider"] == "openai"

    def test_analyze_style_returns_error_key_on_failure(self):
        mock_openai_client = MagicMock()
        mock_openai_client.chat.completions.create.side_effect = Exception(
            "bad request"
        )

        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", return_value=mock_openai_client):
                client = AIModelClient("gpt-3.5-turbo")

        result = client.analyze_style("Some text")
        assert "error" in result

    def test_classify_genre_returns_classification_key(self):
        mock_openai_client = MagicMock()
        mock_openai_client.chat.completions.create.return_value.choices[
            0
        ].message.content = "Mystery genre"

        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", return_value=mock_openai_client):
                client = AIModelClient("gpt-3.5-turbo")

        result = client.classify_genre("Detective investigated")
        assert "classification" in result

    def test_suggest_plot_development_returns_suggestions_key(self):
        mock_openai_client = MagicMock()
        mock_openai_client.chat.completions.create.return_value.choices[
            0
        ].message.content = "Plot idea 1. Plot idea 2."

        with patch(
            "src.model_client.API_KEYS",
            {"openai": "sk-test", "anthropic": "", "huggingface": ""},
        ):
            with patch("src.model_client.OpenAI", return_value=mock_openai_client):
                client = AIModelClient("gpt-3.5-turbo")

        result = client.suggest_plot_development({"characters": ["hero"]})
        assert "suggestions" in result


# ---------------------------------------------------------------------------
# TestStyleAnalyzer
# ---------------------------------------------------------------------------


class TestStyleAnalyzer:
    """Unit tests for StyleAnalyzer using an injected mock client."""

    @pytest.fixture
    def analyzer(self):
        return StyleAnalyzer(make_mock_client())

    def test_analyze_style_returns_expected_keys(self, analyzer):
        result = analyzer.analyze_style(SAMPLE_TEXT)
        assert "traditional_analysis" in result
        assert "ai_analysis" in result
        assert "combined_analysis" in result
        assert "author_similarities" in result

    def test_traditional_analysis_text_length(self, analyzer):
        result = analyzer.analyze_style(SAMPLE_TEXT)
        trad = result["traditional_analysis"]
        assert trad["text_length"]["words"] > 0
        assert trad["text_length"]["sentences"] > 0

    def test_traditional_analysis_vocabulary(self, analyzer):
        result = analyzer.analyze_style(SAMPLE_TEXT)
        vocab = result["traditional_analysis"]["vocabulary_analysis"]
        assert "lexical_diversity" in vocab
        assert 0.0 <= vocab["lexical_diversity"] <= 1.0
        assert vocab["unique_word_count"] > 0

    def test_traditional_analysis_complexity_label(self, analyzer):
        short_text = "He ran."
        result = analyzer.analyze_style(short_text)
        assert result["traditional_analysis"]["style_indicators"]["complexity"] in (
            "low",
            "medium",
            "high",
        )

    def test_simulate_style_unknown_author(self, analyzer):
        result = analyzer.simulate_style("tolkien", "Once upon a time…")
        assert "not recognised" in result.lower()

    def test_simulate_style_known_author(self, analyzer):
        analyzer.model_client.complete.return_value = "It was a dry, bright day."
        result = analyzer.simulate_style("ernest_hemingway", "The sun rose.", 100)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_simulate_style_without_client(self):
        analyzer_no_client = StyleAnalyzer(None)
        result = analyzer_no_client.simulate_style("ernest_hemingway", "Text")
        assert "unavailable" in result.lower()

    def test_all_author_profiles_are_accessible(self, analyzer):
        assert "ernest_hemingway" in StyleAnalyzer.AUTHOR_PROFILES
        assert "agatha_christie" in StyleAnalyzer.AUTHOR_PROFILES
        assert "stephen_king" in StyleAnalyzer.AUTHOR_PROFILES
        assert "isaac_asimov" in StyleAnalyzer.AUTHOR_PROFILES

    def test_ai_error_is_propagated_in_combined_analysis(self):
        client = make_mock_client()
        client.analyze_style.return_value = {
            "error": "quota exceeded",
            "provider": "openai",
        }
        analyzer = StyleAnalyzer(client)
        result = analyzer.analyze_style(SAMPLE_TEXT)
        assert result["combined_analysis"]["error"] == "quota exceeded"


# ---------------------------------------------------------------------------
# TestLiteraryDepthAnalyzer
# ---------------------------------------------------------------------------


class TestLiteraryDepthAnalyzer:
    """Unit tests for LiteraryDepthAnalyzer using an injected mock client."""

    @pytest.fixture
    def analyzer(self):
        return LiteraryDepthAnalyzer(make_mock_client())

    def test_analyze_depth_returns_expected_keys(self, analyzer):
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        assert "ai_analysis" in result
        assert "traditional_analysis" in result
        assert "combined_analysis" in result
        assert "strengths" in result
        assert "weaknesses" in result
        assert "recommendations" in result

    def test_traditional_analysis_word_count(self, analyzer):
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        trad = result["traditional_analysis"]
        assert trad["word_count"] == len(SAMPLE_TEXT.split())

    def test_traditional_analysis_complexity_band(self, analyzer):
        long_text = " ".join(["word"] * 400)
        result = analyzer.analyze_depth(long_text)
        assert result["traditional_analysis"]["text_complexity"] == "high"

    def test_traditional_analysis_keyword_hits_structure(self, analyzer):
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        hits = result["traditional_analysis"]["element_keyword_hits"]
        for element in LiteraryDepthAnalyzer.LITERARY_ELEMENTS:
            assert element in hits

    def test_strengths_are_list(self, analyzer):
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        assert isinstance(result["strengths"], list)
        assert len(result["strengths"]) > 0

    def test_weaknesses_are_list(self, analyzer):
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        assert isinstance(result["weaknesses"], list)
        assert len(result["weaknesses"]) > 0

    def test_recommendations_are_list(self, analyzer):
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        assert isinstance(result["recommendations"], list)
        assert len(result["recommendations"]) > 0

    def test_fallback_messages_when_ai_unavailable(self):
        # analyze_depth now calls model_client.complete() directly (not
        # analyze_literary_depth), so simulate an API failure via complete().
        client = make_mock_client()
        client.complete.side_effect = RuntimeError("quota exceeded")
        analyzer = LiteraryDepthAnalyzer(client)
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        # When complete() raises, _fallback_* methods detect the error dict
        # and return "unavailable" messages.
        assert "unavailable" in result["strengths"][0].lower()
        assert "unavailable" in result["weaknesses"][0].lower()
        assert "unavailable" in result["recommendations"][0].lower()

    def test_fallback_messages_when_client_is_none(self):
        # Passing None as model_client should also produce "unavailable" messages.
        analyzer = LiteraryDepthAnalyzer(None)
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        assert "unavailable" in result["strengths"][0].lower()
        assert "unavailable" in result["weaknesses"][0].lower()
        assert "unavailable" in result["recommendations"][0].lower()

    def test_structured_response_parsed_when_ai_returns_sections(self):
        # Verify that when the AI returns a well-formatted structured response,
        # the parser extracts real content into strengths/weaknesses/recommendations.
        client = make_mock_client()
        client.complete.return_value = (
            "## ANALYSIS\n"
            "The text demonstrates strong atmospheric writing.\n\n"
            "## STRENGTHS\n"
            "- Vivid imagery throughout\n"
            "- Strong sense of place\n\n"
            "## WEAKNESSES\n"
            "- Character motivation unclear\n\n"
            "## RECOMMENDATIONS\n"
            "- Develop backstory for the protagonist\n"
            "- Add dialogue to reveal character\n"
        )
        analyzer = LiteraryDepthAnalyzer(client)
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        assert result["strengths"] == [
            "Vivid imagery throughout",
            "Strong sense of place",
        ]
        assert result["weaknesses"] == ["Character motivation unclear"]
        assert "Develop backstory for the protagonist" in result["recommendations"]
        assert "Add dialogue to reveal character" in result["recommendations"]

    def test_traditional_depth_analysis_includes_sentence_count(self):
        analyzer = LiteraryDepthAnalyzer(make_mock_client())
        result = analyzer.analyze_depth(SAMPLE_TEXT)
        trad = result["traditional_analysis"]
        assert "sentence_count" in trad
        assert trad["sentence_count"] > 0
        assert "avg_sentence_length" in trad


# ---------------------------------------------------------------------------
# TestGenreEngine
# ---------------------------------------------------------------------------


class TestGenreEngine:
    """Unit tests for GenreEngine using an injected mock client."""

    @pytest.fixture
    def engine(self):
        return GenreEngine(make_mock_client())

    def test_classify_genre_returns_expected_keys(self, engine):
        result = engine.classify_genre(SAMPLE_TEXT)
        assert "ai_classification" in result
        assert "traditional_elements" in result
        assert "recommended_genres" in result
        assert "confidence" in result
        assert "genre_details" in result

    def test_traditional_elements_covers_all_genres(self, engine):
        result = engine.classify_genre(SAMPLE_TEXT)
        for genre in GenreEngine.GENRES:
            assert genre in result["traditional_elements"]

    def test_keyword_matching_mystery(self, engine):
        mystery_text = "The detective discovered a clue near the murder scene."
        result = engine.classify_genre(mystery_text)
        hits = result["traditional_elements"]["mystery"]
        assert len(hits) > 0

    def test_keyword_matching_fantasy(self, engine):
        fantasy_text = "The wizard cast a spell on the enchanted dragon."
        result = engine.classify_genre(fantasy_text)
        hits = result["traditional_elements"]["fantasy"]
        assert len(hits) > 0

    def test_recommended_genres_is_list(self, engine):
        result = engine.classify_genre(SAMPLE_TEXT)
        assert isinstance(result["recommended_genres"], list)

    def test_recommended_genres_max_three(self, engine):
        result = engine.classify_genre(SAMPLE_TEXT)
        assert len(result["recommended_genres"]) <= 3

    def test_confidence_is_float_in_range(self, engine):
        result = engine.classify_genre(SAMPLE_TEXT)
        assert isinstance(result["confidence"], float)
        assert 0.0 <= result["confidence"] <= 1.0

    def test_get_guidelines_known_genre(self, engine):
        result = engine.get_guidelines("mystery")
        assert result.get("genre") == "mystery"
        assert "description" in result
        assert "characteristics" in result
        assert "key_elements" in result
        assert "writing_tips" in result
        assert "ai_guidelines" in result
        assert "recommendations" in result

    def test_get_guidelines_unknown_genre(self, engine):
        result = engine.get_guidelines("cooking")
        assert "error" in result
        assert "not recognised" in result["error"].lower()

    def test_get_guidelines_case_insensitive(self, engine):
        result = engine.get_guidelines("MYSTERY")
        assert "error" not in result

    def test_all_defined_genres_return_guidelines(self, engine):
        for genre in GenreEngine.GENRES:
            result = engine.get_guidelines(genre)
            assert "error" not in result, f"Genre '{genre}' returned an error"

    def test_ai_match_detected_from_classification_text(self):
        client = make_mock_client()
        client.classify_genre.return_value = {
            "classification": "This text is clearly science fiction.",
            "provider": "openai",
        }
        engine = GenreEngine(client)
        result = engine.classify_genre("Robots on Mars")
        genres = [m["genre"] for m in result["recommended_genres"]]
        assert "science_fiction" in genres


# ---------------------------------------------------------------------------
# TestPlotSuggester
# ---------------------------------------------------------------------------


class TestPlotSuggester:
    """Unit tests for PlotSuggester using an injected mock client."""

    @pytest.fixture
    def suggester(self):
        return PlotSuggester(make_mock_client())

    def test_suggest_development_returns_expected_keys(self, suggester):
        result = suggester.suggest_development(STORY_ELEMENTS)
        assert "ai_suggestions" in result
        assert "traditional_suggestions" in result
        assert "combined_suggestions" in result
        assert "plot_structure_recommendations" in result
        assert "conflict_development" in result

    def test_traditional_suggestions_is_list(self, suggester):
        result = suggester.suggest_development(STORY_ELEMENTS)
        assert isinstance(result["traditional_suggestions"], list)
        assert len(result["traditional_suggestions"]) > 0

    def test_combined_suggestions_has_ai_and_traditional(self, suggester):
        result = suggester.suggest_development(STORY_ELEMENTS)
        combined = result["combined_suggestions"]
        assert "ai" in combined
        assert "traditional" in combined

    def test_conflict_development_is_list(self, suggester):
        result = suggester.suggest_development(STORY_ELEMENTS)
        assert isinstance(result["conflict_development"], list)
        assert len(result["conflict_development"]) > 0

    def test_mystery_conflict_gives_specific_recommendations(self, suggester):
        elements = {"conflict": ["mystery", "detective"]}
        result = suggester.suggest_development(elements)
        recs = " ".join(result["plot_structure_recommendations"]).lower()
        assert "revelation" in recs or "clue" in recs or "mystery" in recs

    def test_romance_conflict_gives_specific_recommendations(self, suggester):
        elements = {"conflict": ["romance", "love triangle"]}
        result = suggester.suggest_development(elements)
        recs = " ".join(result["plot_structure_recommendations"]).lower()
        assert "romantic" in recs or "relationship" in recs or "emotional" in recs

    def test_identity_theme_gives_specific_recommendations(self, suggester):
        elements = {"theme": ["identity", "self-discovery"]}
        result = suggester.suggest_development(elements)
        recs = " ".join(result["plot_structure_recommendations"]).lower()
        assert "identity" in recs or "transformation" in recs or "self" in recs

    def test_empty_elements_still_returns_generic_suggestions(self, suggester):
        result = suggester.suggest_development({})
        assert len(result["traditional_suggestions"]) > 0
        assert len(result["conflict_development"]) > 0

    def test_get_plot_structure_known(self, suggester):
        result = suggester.get_plot_structure("three_act_structure")
        assert "stages" in result
        assert len(result["stages"]) > 0

    def test_get_plot_structure_unknown(self, suggester):
        result = suggester.get_plot_structure("alien_structure")
        assert "error" in result

    def test_large_character_list_adds_extra_suggestion(self, suggester):
        elements = {"characters": ["hero", "villain", "mentor", "sidekick"]}
        result = suggester.suggest_development(elements)
        combined_text = " ".join(result["traditional_suggestions"]).lower()
        assert "goal" in combined_text or "friction" in combined_text


# ---------------------------------------------------------------------------
# TestCreativeWritingAssistant  (integration-level, all AI calls mocked)
# ---------------------------------------------------------------------------


class TestCreativeWritingAssistant:
    """Integration tests for CreativeWritingAssistant."""

    @pytest.fixture
    def assistant(self):
        """
        Return an assistant whose AIModelClient is replaced by a mock so no
        real API calls are made.
        """
        with patch("src.writer_assistant.AIModelClient") as mock_cls:
            mock_cls.return_value = make_mock_client()
            asst = CreativeWritingAssistant("gpt-3.5-turbo")
        return asst

    # --- Initialisation ---

    def test_assistant_has_correct_model_name(self, assistant):
        assert assistant.model_name == "gpt-3.5-turbo"

    def test_assistant_has_all_sub_modules(self, assistant):
        assert hasattr(assistant, "style_analyzer")
        assert hasattr(assistant, "literary_depth_analyzer")
        assert hasattr(assistant, "genre_engine")
        assert hasattr(assistant, "plot_suggester")

    def test_assistant_repr(self, assistant):
        r = repr(assistant)
        assert "CreativeWritingAssistant" in r
        assert "gpt-3.5-turbo" in r

    # --- analyze_text ---

    def test_analyze_text_all_sections(self, assistant):
        result = assistant.analyze_text(SAMPLE_TEXT)
        assert "style_analysis" in result
        assert "literary_depth" in result
        assert "genre_analysis" in result

    def test_analyze_text_style_only(self, assistant):
        result = assistant.analyze_text(
            SAMPLE_TEXT, style_analysis=True, depth_analysis=False, genre_analysis=False
        )
        assert "style_analysis" in result
        assert "literary_depth" not in result
        assert "genre_analysis" not in result

    def test_analyze_text_depth_only(self, assistant):
        result = assistant.analyze_text(
            SAMPLE_TEXT, style_analysis=False, depth_analysis=True, genre_analysis=False
        )
        assert "literary_depth" in result
        assert "style_analysis" not in result
        assert "genre_analysis" not in result

    def test_analyze_text_genre_only(self, assistant):
        result = assistant.analyze_text(
            SAMPLE_TEXT, style_analysis=False, depth_analysis=False, genre_analysis=True
        )
        assert "genre_analysis" in result
        assert "style_analysis" not in result
        assert "literary_depth" not in result

    def test_analyze_text_empty_string(self, assistant):
        result = assistant.analyze_text("")
        assert "error" in result

    def test_analyze_text_whitespace_only(self, assistant):
        result = assistant.analyze_text("   ")
        assert "error" in result

    # --- generate_style_simulation ---

    def test_generate_style_simulation_returns_string(self, assistant):
        assistant.style_analyzer.model_client.complete.return_value = (
            "Short story text."
        )
        result = assistant.generate_style_simulation("ernest_hemingway", SAMPLE_TEXT)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_generate_style_simulation_unknown_author(self, assistant):
        result = assistant.generate_style_simulation("not_an_author", SAMPLE_TEXT)
        assert "not recognised" in result.lower()

    # --- suggest_plot_development ---

    def test_suggest_plot_development_returns_dict(self, assistant):
        result = assistant.suggest_plot_development(STORY_ELEMENTS)
        assert isinstance(result, dict)

    def test_suggest_plot_development_has_ai_key(self, assistant):
        result = assistant.suggest_plot_development(STORY_ELEMENTS)
        assert "ai_suggestions" in result

    def test_suggest_plot_development_empty_elements(self, assistant):
        result = assistant.suggest_plot_development({})
        assert "error" in result

    # --- get_genre_guidelines ---

    def test_get_genre_guidelines_mystery(self, assistant):
        result = assistant.get_genre_guidelines("mystery")
        assert "error" not in result
        assert result["genre"] == "mystery"

    def test_get_genre_guidelines_unknown_genre(self, assistant):
        result = assistant.get_genre_guidelines("cooking")
        assert "error" in result

    def test_get_genre_guidelines_empty_string(self, assistant):
        result = assistant.get_genre_guidelines("")
        assert "error" in result

    # --- utility helpers ---

    def test_get_available_authors_returns_list(self, assistant):
        authors = assistant.get_available_authors()
        assert isinstance(authors, list)
        assert "ernest_hemingway" in authors

    def test_get_available_genres_returns_list(self, assistant):
        genres = assistant.get_available_genres()
        assert isinstance(genres, list)
        assert "mystery" in genres
        assert "fantasy" in genres

    def test_get_available_models_structure(self, assistant):
        info = assistant.get_available_models()
        assert "current_model" in info
        assert "provider" in info
        assert "available_models" in info
        assert info["current_model"] == "gpt-3.5-turbo"

    # --- offline / degraded mode ---

    def test_assistant_initialises_offline_when_no_key(self):
        """
        When EnvironmentError is raised during client setup, the assistant
        should still be constructable (offline mode).
        """
        with patch(
            "src.writer_assistant.AIModelClient",
            side_effect=EnvironmentError("OPENAI_API_KEY is not set"),
        ):
            asst = CreativeWritingAssistant("gpt-3.5-turbo")

        assert asst.model_client is None
        # Sub-modules are still created (with None client)
        assert asst.style_analyzer is not None
        assert asst.genre_engine is not None

    def test_traditional_analysis_works_offline(self):
        """Rule-based metrics should be available even without an AI client."""
        with patch(
            "src.writer_assistant.AIModelClient",
            side_effect=EnvironmentError("OPENAI_API_KEY is not set"),
        ):
            asst = CreativeWritingAssistant("gpt-3.5-turbo")

        trad = asst.style_analyzer._traditional_style_analysis(SAMPLE_TEXT)
        assert trad["text_length"]["words"] > 0


# ---------------------------------------------------------------------------
# Run directly with  python tests/test_all.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
