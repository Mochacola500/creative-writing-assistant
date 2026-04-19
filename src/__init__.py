"""
Creative Writing Assistant
==========================
A comprehensive tool for analysing and enhancing creative writing with
AI-powered insights.

Public API
----------
The simplest way to use the package is through the top-level
``CreativeWritingAssistant`` class, which wires all sub-modules together
and exposes a clean, unified interface:

    from src import CreativeWritingAssistant

    assistant = CreativeWritingAssistant("gpt-3.5-turbo")
    results   = assistant.analyze_text("The old lighthouse stood on the cliffs…")

For lower-level access you can import individual components directly:

    from src import AIModelClient, StyleAnalyzer, GenreEngine

All sub-modules share the same ``AIModelClient`` instance when instantiated
through ``CreativeWritingAssistant``, so the underlying SDK connection is
set up only once per session.
"""

from src.config import API_KEYS, MODEL_CONFIG, MODEL_PARAMS
from src.genre_engine import GenreEngine
from src.literary_depth import LiteraryDepthAnalyzer
from src.model_client import AIModelClient
from src.plot_suggester import PlotSuggester
from src.settings_manager import DEFAULT_SETTINGS, SettingsManager
from src.style_analyzer import StyleAnalyzer
from src.writer_assistant import CreativeWritingAssistant

__all__ = [
    # Main entry-point
    "CreativeWritingAssistant",
    # Individual analysis modules (for advanced / standalone use)
    "AIModelClient",
    "StyleAnalyzer",
    "LiteraryDepthAnalyzer",
    "GenreEngine",
    "PlotSuggester",
    # Settings
    "SettingsManager",
    "DEFAULT_SETTINGS",
    # Configuration objects
    "MODEL_CONFIG",
    "MODEL_PARAMS",
    "API_KEYS",
]
