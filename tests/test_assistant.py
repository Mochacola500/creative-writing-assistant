"""
Integration test / demo script for the Creative Writing Assistant.

Run directly:
    python tests/test_assistant.py

Or via pytest:
    pytest tests/test_assistant.py -v
"""

import os
import sys

# Ensure the project root is on the path so ``src`` is importable.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.writer_assistant import CreativeWritingAssistant

# ---------------------------------------------------------------------------
# Sample fixtures
# ---------------------------------------------------------------------------

SAMPLE_TEXT = """
The old lighthouse stood on the cliffs, its beacon cutting through the fog
like a sword pointing toward the sea. Behind its weathered walls, secrets
waited in the darkness. The waves crashed against the rocks below, creating
a constant rhythm that seemed to echo the beating of the old lighthouse
keeper's heart.
"""

STORY_ELEMENTS = {
    "characters": ["protagonist", "antagonist"],
    "setting": ["lighthouse", "cliff"],
    "theme": ["isolation", "danger"],
    "conflict": ["mystery to solve", "external threat"],
}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


def test_assistant_initialisation():
    """CreativeWritingAssistant should initialise without raising."""
    assistant = CreativeWritingAssistant()
    assert assistant is not None
    assert hasattr(assistant, "model_client")
    assert hasattr(assistant, "style_analyzer")
    assert hasattr(assistant, "literary_depth_analyzer")
    assert hasattr(assistant, "genre_engine")
    assert hasattr(assistant, "plot_suggester")


def test_analyze_text_returns_all_sections():
    """analyze_text should return style, depth, and genre sections."""
    assistant = CreativeWritingAssistant()
    results = assistant.analyze_text(SAMPLE_TEXT)

    assert isinstance(results, dict)
    assert "style_analysis" in results
    assert "literary_depth" in results
    assert "genre_analysis" in results


def test_analyze_text_selective_sections():
    """analyze_text should respect the boolean flags for each section."""
    assistant = CreativeWritingAssistant()

    style_only = assistant.analyze_text(
        SAMPLE_TEXT, style_analysis=True, depth_analysis=False, genre_analysis=False
    )
    assert "style_analysis" in style_only
    assert "literary_depth" not in style_only
    assert "genre_analysis" not in style_only

    genre_only = assistant.analyze_text(
        SAMPLE_TEXT, style_analysis=False, depth_analysis=False, genre_analysis=True
    )
    assert "genre_analysis" in genre_only
    assert "style_analysis" not in genre_only


def test_analyze_text_empty_input():
    """analyze_text with empty text should return an error dict."""
    assistant = CreativeWritingAssistant()
    result = assistant.analyze_text("   ")
    assert "error" in result


def test_style_analysis_structure():
    """Style analysis result should contain expected sub-keys."""
    assistant = CreativeWritingAssistant()
    result = assistant.analyze_text(
        SAMPLE_TEXT, depth_analysis=False, genre_analysis=False
    )

    style = result["style_analysis"]
    assert "traditional_analysis" in style
    assert "ai_analysis" in style
    assert "combined_analysis" in style
    assert "author_similarities" in style


def test_traditional_style_metrics():
    """Traditional style analysis should compute non-zero numeric metrics."""
    assistant = CreativeWritingAssistant()
    result = assistant.analyze_text(
        SAMPLE_TEXT, depth_analysis=False, genre_analysis=False
    )

    trad = result["style_analysis"]["traditional_analysis"]
    assert trad["text_length"]["words"] > 0
    assert trad["text_length"]["sentences"] > 0
    assert trad["vocabulary_analysis"]["lexical_diversity"] > 0


def test_literary_depth_structure():
    """Literary depth result should contain expected sub-keys."""
    assistant = CreativeWritingAssistant()
    result = assistant.analyze_text(
        SAMPLE_TEXT, style_analysis=False, genre_analysis=False
    )

    depth = result["literary_depth"]
    assert "ai_analysis" in depth
    assert "traditional_analysis" in depth
    assert "combined_analysis" in depth
    assert "strengths" in depth
    assert "weaknesses" in depth
    assert "recommendations" in depth


def test_literary_depth_traditional_metrics():
    """Traditional depth analysis should include word count and keyword hits."""
    assistant = CreativeWritingAssistant()
    result = assistant.analyze_text(
        SAMPLE_TEXT, style_analysis=False, genre_analysis=False
    )

    trad = result["literary_depth"]["traditional_analysis"]
    assert trad["word_count"] > 0
    assert isinstance(trad["element_keyword_hits"], dict)
    assert isinstance(trad["dominant_elements"], list)


def test_genre_classification_structure():
    """Genre classification result should contain expected sub-keys."""
    assistant = CreativeWritingAssistant()
    result = assistant.analyze_text(
        SAMPLE_TEXT, style_analysis=False, depth_analysis=False
    )

    genre = result["genre_analysis"]
    assert "ai_classification" in genre
    assert "traditional_elements" in genre
    assert "recommended_genres" in genre
    assert "confidence" in genre
    assert "genre_details" in genre
    assert isinstance(genre["recommended_genres"], list)


def test_style_simulation_unknown_author():
    """Style simulation with an unrecognised author should return an error string."""
    assistant = CreativeWritingAssistant()
    result = assistant.generate_style_simulation(
        "unknown_author_xyz", SAMPLE_TEXT, output_length=100
    )
    assert isinstance(result, str)
    assert "not recognised" in result.lower() or "not recognized" in result.lower()


def test_style_simulation_known_author_returns_string():
    """Style simulation with a valid author key should return a non-empty string."""
    assistant = CreativeWritingAssistant()
    # Only check the return type – the content depends on a live API key.
    result = assistant.generate_style_simulation(
        "ernest_hemingway", SAMPLE_TEXT, output_length=100
    )
    assert isinstance(result, str)
    assert len(result) > 0


def test_plot_development_structure():
    """Plot development result should contain expected sub-keys."""
    assistant = CreativeWritingAssistant()
    result = assistant.suggest_plot_development(STORY_ELEMENTS)

    assert isinstance(result, dict)
    assert "ai_suggestions" in result
    assert "traditional_suggestions" in result
    assert "combined_suggestions" in result
    assert "plot_structure_recommendations" in result
    assert "conflict_development" in result


def test_plot_development_traditional_suggestions_non_empty():
    """Heuristic suggestions should always be present regardless of API availability."""
    assistant = CreativeWritingAssistant()
    result = assistant.suggest_plot_development(STORY_ELEMENTS)

    trad = result["traditional_suggestions"]
    assert isinstance(trad, list)
    assert len(trad) > 0


def test_plot_development_empty_elements():
    """suggest_plot_development with empty dict should return an error dict."""
    assistant = CreativeWritingAssistant()
    result = assistant.suggest_plot_development({})
    assert "error" in result


def test_genre_guidelines_known_genre():
    """get_genre_guidelines for a known genre should return the expected keys."""
    assistant = CreativeWritingAssistant()
    result = assistant.get_genre_guidelines("mystery")

    assert isinstance(result, dict)
    assert "error" not in result
    assert result["genre"] == "mystery"
    assert "description" in result
    assert "characteristics" in result
    assert "key_elements" in result
    assert "writing_tips" in result
    assert "ai_guidelines" in result
    assert "recommendations" in result


def test_genre_guidelines_unknown_genre():
    """get_genre_guidelines with an unknown genre should return an error dict."""
    assistant = CreativeWritingAssistant()
    result = assistant.get_genre_guidelines("underwater_basket_weaving")
    assert "error" in result


def test_genre_guidelines_empty_genre():
    """get_genre_guidelines with an empty string should return an error dict."""
    assistant = CreativeWritingAssistant()
    result = assistant.get_genre_guidelines("")
    assert "error" in result


def test_get_available_models():
    """get_available_models should return model and provider info."""
    assistant = CreativeWritingAssistant()
    info = assistant.get_available_models()

    assert "current_model" in info
    assert "available_models" in info
    assert isinstance(info["available_models"], dict)


def test_get_available_authors():
    """get_available_authors should return a non-empty list."""
    assistant = CreativeWritingAssistant()
    authors = assistant.get_available_authors()

    assert isinstance(authors, list)
    assert len(authors) > 0
    assert "ernest_hemingway" in authors


def test_get_available_genres():
    """get_available_genres should return a non-empty list."""
    assistant = CreativeWritingAssistant()
    genres = assistant.get_available_genres()

    assert isinstance(genres, list)
    assert len(genres) > 0
    assert "mystery" in genres
    assert "fantasy" in genres


def test_repr():
    """__repr__ should return a meaningful string."""
    assistant = CreativeWritingAssistant()
    representation = repr(assistant)
    assert "CreativeWritingAssistant" in representation
    assert "gpt-3.5-turbo" in representation


# ---------------------------------------------------------------------------
# Standalone runner (python tests/test_assistant.py)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    tests = [
        test_assistant_initialisation,
        test_analyze_text_returns_all_sections,
        test_analyze_text_selective_sections,
        test_analyze_text_empty_input,
        test_style_analysis_structure,
        test_traditional_style_metrics,
        test_literary_depth_structure,
        test_literary_depth_traditional_metrics,
        test_genre_classification_structure,
        test_style_simulation_unknown_author,
        test_style_simulation_known_author_returns_string,
        test_plot_development_structure,
        test_plot_development_traditional_suggestions_non_empty,
        test_plot_development_empty_elements,
        test_genre_guidelines_known_genre,
        test_genre_guidelines_unknown_genre,
        test_genre_guidelines_empty_genre,
        test_get_available_models,
        test_get_available_authors,
        test_get_available_genres,
        test_repr,
    ]

    passed = 0
    failed = 0

    print("\nCreative Writing Assistant – Test Suite")
    print("=" * 50)

    for test in tests:
        try:
            test()
            print(f"  ✓ {test.__name__}")
            passed += 1
        except Exception as exc:
            print(f"  ✗ {test.__name__}")
            print(f"      {type(exc).__name__}: {exc}")
            failed += 1

    print("=" * 50)
    print(f"  {passed} passed  |  {failed} failed  |  {len(tests)} total\n")
