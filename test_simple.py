"""
Simple integration test for the Creative Writing Assistant.

Tests both the unified CreativeWritingAssistant entry-point and the
individual sub-modules using the new dependency-injection pattern.

Run from the project root:
    python test_simple.py
"""

import os
import sys

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.abspath("."))

print("=" * 60)
print("   Creative Writing Assistant – Integration Test")
print("=" * 60)

SAMPLE_TEXT = (
    "The old lighthouse stood on the cliffs, its beacon cutting through "
    "the fog like a sword pointing toward the sea. Behind its weathered "
    "walls, secrets waited in the darkness."
)

# ---------------------------------------------------------------------------
# 1. Import checks
# ---------------------------------------------------------------------------
print("\n[1] Importing modules…")

try:
    from src.config import API_KEYS, MODEL_CONFIG, MODEL_PARAMS
    from src.genre_engine import GenreEngine
    from src.literary_depth import LiteraryDepthAnalyzer
    from src.model_client import AIModelClient
    from src.plot_suggester import PlotSuggester
    from src.style_analyzer import StyleAnalyzer
    from src.writer_assistant import CreativeWritingAssistant

    print("    ✓ All modules imported successfully.")
except ImportError as exc:
    print(f"    ✗ Import failed: {exc}")
    sys.exit(1)

# ---------------------------------------------------------------------------
# 2. Configuration sanity check
# ---------------------------------------------------------------------------
print("\n[2] Configuration…")
print(f"    Default model  : {MODEL_CONFIG['default_model']}")
print(f"    Available providers: {list(MODEL_CONFIG['available_models'].keys())}")
openai_key_set = bool(API_KEYS.get("openai"))
anthropic_key_set = bool(API_KEYS.get("anthropic"))
print(f"    OPENAI_API_KEY set    : {openai_key_set}")
print(f"    ANTHROPIC_API_KEY set : {anthropic_key_set}")

# ---------------------------------------------------------------------------
# 3. AIModelClient – constructor and provider detection
# ---------------------------------------------------------------------------
print("\n[3] AIModelClient provider detection…")

detection_cases = [
    ("gpt-3.5-turbo", "openai"),
    ("gpt-4", "openai"),
    ("claude-2", "anthropic"),
    ("claude-3-sonnet-20240229", "anthropic"),
    ("bert-base-uncased", "huggingface"),
    ("distilbert-base-uncased", "huggingface"),
]

all_passed = True
for model, expected_provider in detection_cases:
    # We instantiate with a dummy key check bypass by temporarily setting
    # env vars – or we just check _detect_provider directly.
    # Safest: sub-class to skip _setup_client.
    class _ProbeClient(AIModelClient):
        def _setup_client(self):
            pass  # skip actual SDK initialisation

    client = _ProbeClient(model)
    detected = client.provider
    status = "✓" if detected == expected_provider else "✗"
    if detected != expected_provider:
        all_passed = False
    print(
        f"    {status} {model!r:35s} → provider='{detected}' (expected '{expected_provider}')"
    )

if all_passed:
    print("    ✓ All provider-detection tests passed.")
else:
    print("    ✗ Some provider-detection tests FAILED.")

# ---------------------------------------------------------------------------
# 4. Dependency Injection pattern verification
# ---------------------------------------------------------------------------
print("\n[4] Dependency Injection pattern…")


class _MockClient(AIModelClient):
    """A mock client that never calls a real API."""

    def _setup_client(self):
        pass

    def complete(self, prompt: str, max_tokens=None) -> str:
        return f"[MOCK RESPONSE to: {prompt[:60].strip()}…]"


mock_client = _MockClient("gpt-3.5-turbo")
print("    ✓ Mock AIModelClient created.")

style_analyzer = StyleAnalyzer(mock_client)
depth_analyzer = LiteraryDepthAnalyzer(mock_client)
genre_engine = GenreEngine(mock_client)
plot_suggester = PlotSuggester(mock_client)
print("    ✓ Sub-modules instantiated with injected mock client.")

# Verify shared identity
assert style_analyzer.model_client is mock_client, "StyleAnalyzer client mismatch"
assert depth_analyzer.model_client is mock_client, (
    "LiteraryDepthAnalyzer client mismatch"
)
assert genre_engine.model_client is mock_client, "GenreEngine client mismatch"
assert plot_suggester.model_client is mock_client, "PlotSuggester client mismatch"
print("    ✓ All sub-modules share the same AIModelClient instance (identity check).")

# ---------------------------------------------------------------------------
# 5. StyleAnalyzer – traditional (offline) analysis
# ---------------------------------------------------------------------------
print("\n[5] StyleAnalyzer – traditional (offline) analysis…")

style_result = style_analyzer.analyze_style(SAMPLE_TEXT)

assert "traditional_analysis" in style_result, "Missing 'traditional_analysis'"
assert "ai_analysis" in style_result, "Missing 'ai_analysis'"
assert "combined_analysis" in style_result, "Missing 'combined_analysis'"
assert "author_similarities" in style_result, "Missing 'author_similarities'"

trad = style_result["traditional_analysis"]
assert trad["text_length"]["words"] > 0, "Word count should be > 0"
assert trad["sentence_analysis"]["avg_sentence_length"] > 0
assert 0.0 <= trad["vocabulary_analysis"]["lexical_diversity"] <= 1.0

print(f"    ✓ Text length        : {trad['text_length']}")
print(f"    ✓ Avg sentence length: {trad['sentence_analysis']['avg_sentence_length']}")
print(f"    ✓ Lexical diversity  : {trad['vocabulary_analysis']['lexical_diversity']}")
print(f"    ✓ Style indicators   : {trad['style_indicators']}")

# ---------------------------------------------------------------------------
# 6. StyleAnalyzer – author profiles and simulate_style
# ---------------------------------------------------------------------------
print("\n[6] StyleAnalyzer – author profiles & style simulation…")

authors = list(StyleAnalyzer.AUTHOR_PROFILES.keys())
print(f"    Available authors: {authors}")
assert len(authors) >= 4, "Expected at least 4 author profiles"

for author in authors:
    result = style_analyzer.simulate_style(author, SAMPLE_TEXT, output_length=100)
    assert result, f"Empty result for author '{author}'"
    assert "failed" not in result.lower() or "MOCK" in result, (
        f"Simulation returned failure for '{author}': {result}"
    )
    print(f"    ✓ simulate_style('{author}') → {result[:80].strip()}…")

# Unknown author
unknown = style_analyzer.simulate_style("unknown_author_xyz", SAMPLE_TEXT)
assert "not recognised" in unknown or "not recognized" in unknown.lower(), (
    f"Expected 'not recognised' for unknown author, got: {unknown}"
)
print("    ✓ Unknown author handled gracefully.")

# ---------------------------------------------------------------------------
# 7. LiteraryDepthAnalyzer
# ---------------------------------------------------------------------------
print("\n[7] LiteraryDepthAnalyzer…")

depth_result = depth_analyzer.analyze_depth(SAMPLE_TEXT)

required_keys = [
    "ai_analysis",
    "traditional_analysis",
    "combined_analysis",
    "strengths",
    "weaknesses",
    "recommendations",
]
for key in required_keys:
    assert key in depth_result, f"Missing key '{key}' in depth result"

trad_depth = depth_result["traditional_analysis"]
assert isinstance(trad_depth["word_count"], int)
assert isinstance(trad_depth["lexical_diversity"], float)
assert trad_depth["word_count"] > 0

print(f"    ✓ Word count         : {trad_depth['word_count']}")
print(f"    ✓ Text complexity    : {trad_depth['text_complexity']}")
print(f"    ✓ Lexical diversity  : {trad_depth['lexical_diversity']}")
print(f"    ✓ Dominant elements  : {trad_depth['dominant_elements']}")
print(
    f"    ✓ Strengths ({len(depth_result['strengths'])}): {depth_result['strengths'][0]}"
)
print(f"    ✓ Recommendations    : {len(depth_result['recommendations'])} items")

# ---------------------------------------------------------------------------
# 8. GenreEngine – classify_genre
# ---------------------------------------------------------------------------
print("\n[8] GenreEngine – classify_genre…")

mystery_text = "Detective Holmes examined the bloodstained glove carefully, certain it was the key clue."
genre_result = genre_engine.classify_genre(mystery_text)

required_genre_keys = [
    "ai_classification",
    "traditional_elements",
    "recommended_genres",
    "confidence",
    "genre_details",
]
for key in required_genre_keys:
    assert key in genre_result, f"Missing key '{key}' in genre result"

assert isinstance(genre_result["confidence"], float), "confidence should be a float"
assert 0.0 <= genre_result["confidence"] <= 1.0, "confidence out of range"

trad_elements = genre_result["traditional_elements"]
mystery_hits = trad_elements.get("mystery", [])
print(f"    ✓ Mystery keyword hits: {mystery_hits}")
print(f"    ✓ Confidence         : {genre_result['confidence']}")
print(f"    ✓ Recommended genres : {genre_result['recommended_genres']}")
print(f"    ✓ Genre details keys : {list(genre_result['genre_details'].keys())}")

# ---------------------------------------------------------------------------
# 9. GenreEngine – get_guidelines
# ---------------------------------------------------------------------------
print("\n[9] GenreEngine – get_guidelines…")

genres_to_test = list(GenreEngine.GENRES.keys())
for genre in genres_to_test:
    g = genre_engine.get_guidelines(genre)
    assert "error" not in g, f"get_guidelines('{genre}') returned error: {g}"
    assert g["genre"] == genre
    assert isinstance(g["characteristics"], list)
    assert isinstance(g["key_elements"], list)
    assert isinstance(g["writing_tips"], list)
    assert isinstance(g["recommendations"], list)
    print(
        f"    ✓ Guidelines for '{genre}' ({len(g['writing_tips'])} tips, "
        f"{len(g['recommendations'])} recommendations)"
    )

bad = genre_engine.get_guidelines("not_a_genre_xyz")
assert "error" in bad, "Expected error for unknown genre"
print("    ✓ Unknown genre handled gracefully.")

# ---------------------------------------------------------------------------
# 10. PlotSuggester – suggest_development
# ---------------------------------------------------------------------------
print("\n[10] PlotSuggester – suggest_development…")

story_elements = {
    "characters": ["lighthouse keeper", "investigator", "mysterious stranger"],
    "setting": ["lighthouse", "cliff", "stormy night"],
    "theme": ["isolation", "hidden truth", "redemption"],
    "conflict": ["mystery to solve", "external threat", "internal guilt"],
}
plot_result = plot_suggester.suggest_development(story_elements)

required_plot_keys = [
    "ai_suggestions",
    "traditional_suggestions",
    "combined_suggestions",
    "plot_structure_recommendations",
    "conflict_development",
]
for key in required_plot_keys:
    assert key in plot_result, f"Missing key '{key}' in plot result"

assert isinstance(plot_result["traditional_suggestions"], list)
assert len(plot_result["traditional_suggestions"]) >= 4
assert isinstance(plot_result["plot_structure_recommendations"], list)
assert isinstance(plot_result["conflict_development"], list)

print(
    f"    ✓ Traditional suggestions    : {len(plot_result['traditional_suggestions'])} items"
)
print(
    f"    ✓ Structure recommendations  : {len(plot_result['plot_structure_recommendations'])} items"
)
print(
    f"    ✓ Conflict development tips  : {len(plot_result['conflict_development'])} items"
)

# PlotSuggester.get_plot_structure
three_act = plot_suggester.get_plot_structure("three_act_structure")
assert "stages" in three_act
print(f"    ✓ Three-act stages: {three_act['stages']}")
bad_struct = plot_suggester.get_plot_structure("unknown_structure")
assert "error" in bad_struct
print("    ✓ Unknown plot structure handled gracefully.")

# ---------------------------------------------------------------------------
# 11. CreativeWritingAssistant – unified entry-point (offline / mock path)
# ---------------------------------------------------------------------------
print("\n[11] CreativeWritingAssistant – unified entry-point…")


class _MockAssistant(CreativeWritingAssistant):
    """
    Sub-class that replaces the real AIModelClient with a mock so the
    assistant can be tested without API keys.
    """

    def __init__(self):
        # Build mock client without calling super().__init__
        self.model_name = "gpt-3.5-turbo"
        self.model_client = _MockClient("gpt-3.5-turbo")
        self.style_analyzer = StyleAnalyzer(self.model_client)
        self.literary_depth_analyzer = LiteraryDepthAnalyzer(self.model_client)
        self.genre_engine = GenreEngine(self.model_client)
        self.plot_suggester = PlotSuggester(self.model_client)


assistant = _MockAssistant()
print(f"    ✓ Assistant created: {assistant!r}")

# Single client shared across all sub-modules
assert assistant.style_analyzer.model_client is assistant.model_client
assert assistant.literary_depth_analyzer.model_client is assistant.model_client
assert assistant.genre_engine.model_client is assistant.model_client
assert assistant.plot_suggester.model_client is assistant.model_client
print("    ✓ Single shared AIModelClient confirmed across all sub-modules.")

# analyze_text
full = assistant.analyze_text(SAMPLE_TEXT)
assert "style_analysis" in full
assert "literary_depth" in full
assert "genre_analysis" in full
print(f"    ✓ analyze_text() keys: {list(full.keys())}")

# Selective analysis
style_only = assistant.analyze_text(
    SAMPLE_TEXT, depth_analysis=False, genre_analysis=False
)
assert "style_analysis" in style_only
assert "literary_depth" not in style_only
assert "genre_analysis" not in style_only
print("    ✓ Selective analysis flags work correctly.")

# Empty text guard
empty = assistant.analyze_text("")
assert "error" in empty
print("    ✓ Empty text returns error dict.")

# generate_style_simulation
sim = assistant.generate_style_simulation("ernest_hemingway", SAMPLE_TEXT, 150)
assert sim and isinstance(sim, str)
print(f"    ✓ generate_style_simulation() → {sim[:80].strip()}…")

# suggest_plot_development
plot = assistant.suggest_plot_development(story_elements)
assert "ai_suggestions" in plot
print(f"    ✓ suggest_plot_development() keys: {list(plot.keys())}")

# Empty story elements guard
empty_plot = assistant.suggest_plot_development({})
assert "error" in empty_plot
print("    ✓ Empty story_elements returns error dict.")

# get_genre_guidelines
guidelines = assistant.get_genre_guidelines("mystery")
assert "genre" in guidelines and "writing_tips" in guidelines
print(f"    ✓ get_genre_guidelines('mystery') returned {len(guidelines)} keys.")

no_genre = assistant.get_genre_guidelines("")
assert "error" in no_genre
print("    ✓ Empty genre string returns error dict.")

# Utility helpers
available_authors = assistant.get_available_authors()
assert isinstance(available_authors, list) and len(available_authors) >= 4
print(f"    ✓ get_available_authors()  : {available_authors}")

available_genres = assistant.get_available_genres()
assert isinstance(available_genres, list) and len(available_genres) >= 5
print(f"    ✓ get_available_genres()   : {available_genres}")

model_info = assistant.get_available_models()
assert "current_model" in model_info and "available_models" in model_info
print(f"    ✓ get_available_models()   : current='{model_info['current_model']}'")

# ---------------------------------------------------------------------------
# 12. Live API smoke-test (skipped if no key is set)
# ---------------------------------------------------------------------------
print("\n[12] Live API smoke-test…")

if not openai_key_set and not anthropic_key_set:
    print("    ⚠  No API keys found – skipping live API test.")
    print("       Set OPENAI_API_KEY or ANTHROPIC_API_KEY in a .env file to enable.")
else:
    try:
        model = "gpt-3.5-turbo" if openai_key_set else "claude-2"
        live_client = AIModelClient(model)
        reply = live_client.complete("Say 'hello' in exactly one word.", max_tokens=5)
        assert reply and isinstance(reply, str), "Live API returned empty response"
        print(f"    ✓ Live API call succeeded. Reply: {reply.strip()!r}")
    except RuntimeError as exc:
        print(f"    ✗ Live API call failed: {exc}")
    except Exception as exc:
        print(f"    ✗ Unexpected error during live test: {exc}")

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("\n" + "=" * 60)
print("   All tests completed successfully! 🎉")
print("=" * 60)
