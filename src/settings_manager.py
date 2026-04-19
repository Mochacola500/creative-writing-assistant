"""
Settings Manager – Creative Writing Assistant
=============================================
Manages persistent user configuration stored as JSON in the project root
(``settings.json``).

The file is created automatically with sensible defaults on the first run.
Users can edit it directly with any text editor, or use the interactive
settings menu inside ``main.py``.

Supported settings (dot-notation keys)
---------------------------------------
``model``
    AI model identifier, e.g. ``"gpt-3.5-turbo"``, ``"gpt-4"``,
    ``"claude-3-sonnet-20240229"``.

``model_params.max_tokens``
    Maximum tokens to generate per response (default: 1000).

``model_params.temperature``
    Sampling temperature 0.0–2.0 (default: 0.7).
    Lower → more deterministic.  Higher → more creative.

``model_params.top_p``
    Nucleus-sampling threshold 0.0–1.0 (default: 1.0).

``model_params.frequency_penalty``
    Penalises repeating the same tokens (default: 0.0).

``model_params.presence_penalty``
    Penalises tokens already present in the prompt (default: 0.0).

``ui.clear_screen``
    Clear the terminal between interactions (default: true).

``analysis.style``
    Include style analysis in the full-analysis run (default: true).

``analysis.depth``
    Include literary-depth analysis in the full-analysis run (default: true).

``analysis.genre``
    Include genre classification in the full-analysis run (default: true).

Example
-------
::

    from src.settings_manager import SettingsManager

    sm = SettingsManager()                       # load (or create) settings.json
    sm.create_if_missing()                       # write defaults if first run

    model = sm.get("model")                      # "gpt-3.5-turbo"
    temp  = sm.get("model_params.temperature")   # 0.7

    sm.set("model", "gpt-4")
    sm.set("model_params.temperature", 0.9)
    sm.save()                                    # persist to disk
"""

from __future__ import annotations

import copy
import json
import os
from typing import Any, Dict, Optional

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

# The project root is two levels above this file:  src/ → project_root/
_PROJECT_ROOT: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Default path for the settings file – ``<project_root>/settings.json``
DEFAULT_SETTINGS_PATH: str = os.path.join(_PROJECT_ROOT, "settings.json")

# ---------------------------------------------------------------------------
# Built-in defaults
# ---------------------------------------------------------------------------

DEFAULT_SETTINGS: Dict[str, Any] = {
    # Schema version – bumped when breaking changes are introduced
    "_version": "1.0",
    # ── AI model ────────────────────────────────────────────────────────────
    "model": "gpt-3.5-turbo",
    # ── Generation parameters ───────────────────────────────────────────────
    "model_params": {
        "max_tokens": 1000,
        "temperature": 0.7,
        "top_p": 1.0,
        "frequency_penalty": 0.0,
        "presence_penalty": 0.0,
    },
    # ── User-interface preferences ──────────────────────────────────────────
    "ui": {
        "clear_screen": True,
    },
    # ── Default analysis options (used by the "full analysis" command) ───────
    "analysis": {
        "style": True,
        "depth": True,
        "genre": True,
    },
}

# ---------------------------------------------------------------------------
# Validation rules  { dot-key: (type, min, max) }
# ---------------------------------------------------------------------------

_NUMERIC_RULES: Dict[str, tuple] = {
    "model_params.max_tokens": (int, 50, 32000),
    "model_params.temperature": (float, 0.0, 2.0),
    "model_params.top_p": (float, 0.0, 1.0),
    "model_params.frequency_penalty": (float, 0.0, 2.0),
    "model_params.presence_penalty": (float, 0.0, 2.0),
}


# ---------------------------------------------------------------------------
# SettingsManager
# ---------------------------------------------------------------------------


class SettingsManager:
    """
    Load, access, mutate, and persist user settings.

    Parameters
    ----------
    path:
        Path to the JSON settings file.  Defaults to
        ``<project_root>/settings.json``.

    Notes
    -----
    *  Values in the file are deep-merged over ``DEFAULT_SETTINGS``, so
       newly added default keys are always available even if the file was
       written by an older version of the application.
    *  If the file is missing or contains invalid JSON the built-in defaults
       are used silently; the file is (re-)created on the next :meth:`save`.
    """

    def __init__(self, path: str = DEFAULT_SETTINGS_PATH) -> None:
        self.path: str = path
        self._data: Dict[str, Any] = self._load()
        self._dirty: bool = False  # tracks unsaved changes

    # ------------------------------------------------------------------
    # Load / save
    # ------------------------------------------------------------------

    def _load(self) -> Dict[str, Any]:
        """Read the settings file and merge it over the built-in defaults."""
        base = copy.deepcopy(DEFAULT_SETTINGS)
        if not os.path.exists(self.path):
            return base
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if not isinstance(loaded, dict):
                return base
            return _deep_merge(base, loaded)
        except (json.JSONDecodeError, OSError):
            return base

    def save(self) -> None:
        """
        Write the current settings to :attr:`path` as pretty-printed JSON.

        Raises
        ------
        RuntimeError
            If the file cannot be written (permission error, disk full, …).
        """
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
            self._dirty = False
        except OSError as exc:
            raise RuntimeError(
                f"Failed to save settings to '{self.path}': {exc}"
            ) from exc

    def create_if_missing(self) -> bool:
        """
        Write the default settings file if it does not already exist.

        Returns
        -------
        bool
            ``True`` when the file was created, ``False`` when it already
            existed.
        """
        if not os.path.exists(self.path):
            self.save()
            return True
        return False

    @property
    def has_unsaved_changes(self) -> bool:
        """``True`` when :meth:`set` or :meth:`reset_to_defaults` was called
        since the last :meth:`save`."""
        return self._dirty

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """
        Return the value at *key* (dot-notation supported).

        Parameters
        ----------
        key:
            Dot-separated path such as ``"model_params.temperature"``.
        default:
            Returned when the key does not exist.

        Examples
        --------
        >>> sm.get("model")
        'gpt-3.5-turbo'
        >>> sm.get("model_params.temperature")
        0.7
        >>> sm.get("nonexistent.key", "fallback")
        'fallback'
        """
        node: Any = self._data
        for part in key.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    def all(self) -> Dict[str, Any]:
        """Return a deep copy of the entire settings dict."""
        return copy.deepcopy(self._data)

    def get_model_params(self) -> Dict[str, Any]:
        """
        Return a copy of the ``model_params`` section.

        Convenient for passing directly to :class:`~src.model_client.AIModelClient`.
        """
        return copy.deepcopy(self._data.get("model_params", {}))

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def set(self, key: str, value: Any) -> None:
        """
        Set *key* to *value* (dot-notation supported).

        Intermediate dicts are created as needed.  The change is held in
        memory until :meth:`save` is called.

        Parameters
        ----------
        key:
            Dot-separated path, e.g. ``"model_params.temperature"``.
        value:
            New value.  Must pass :meth:`validate` for numeric keys.

        Raises
        ------
        ValueError
            If *value* fails validation for a known numeric key.
        """
        error = self.validate(key, value)
        if error:
            raise ValueError(error)

        parts = key.split(".")
        node = self._data
        for part in parts[:-1]:
            if part not in node or not isinstance(node[part], dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = value
        self._dirty = True

    def reset_to_defaults(self) -> None:
        """Restore **all** settings to the built-in defaults (unsaved)."""
        self._data = copy.deepcopy(DEFAULT_SETTINGS)
        self._dirty = True

    def reload(self) -> None:
        """
        Discard all unsaved changes and reload settings from :attr:`path`.

        If the file no longer exists or is corrupt, the built-in defaults
        are restored instead.  After this call :attr:`has_unsaved_changes`
        is ``False``.

        Typical use-case: the user chose "cancel without saving" in the
        interactive settings menu.
        """
        self._data = self._load()
        self._dirty = False

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self, key: str, value: Any) -> Optional[str]:
        """
        Validate *value* for *key*.

        Returns ``None`` when the value is acceptable, or a human-readable
        error message string when it is not.

        Parameters
        ----------
        key:
            Dot-separated settings key.
        value:
            Candidate value to validate.
        """
        if key not in _NUMERIC_RULES:
            return None

        expected_type, lo, hi = _NUMERIC_RULES[key]

        # Coerce if possible (e.g. int "1000" → 1000)
        try:
            coerced = expected_type(value)
        except (ValueError, TypeError):
            return (
                f"'{key}' must be a {expected_type.__name__} "
                f"(got {type(value).__name__}: {value!r})"
            )

        if not (lo <= coerced <= hi):
            return f"'{key}' must be between {lo} and {hi} (got {coerced})"

        return None

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def summary_lines(self) -> list[str]:
        """
        Return a list of human-readable summary lines for display.

        Example output::

            model             : gpt-3.5-turbo
            max_tokens        : 1000
            temperature       : 0.7
            top_p             : 1.0
            frequency_penalty : 0.0
            presence_penalty  : 0.0
            clear_screen      : True
            분석 – 스타일     : ✓
            분석 – 깊이       : ✓
            분석 – 장르       : ✓
        """
        mp = self._data.get("model_params", {})
        ui = self._data.get("ui", {})
        an = self._data.get("analysis", {})

        def _tick(v: Any) -> str:
            return "✓" if v else "✗"

        return [
            f"model             : {self._data.get('model', '-')}",
            f"max_tokens        : {mp.get('max_tokens', '-')}",
            f"temperature       : {mp.get('temperature', '-')}",
            f"top_p             : {mp.get('top_p', '-')}",
            f"frequency_penalty : {mp.get('frequency_penalty', '-')}",
            f"presence_penalty  : {mp.get('presence_penalty', '-')}",
            f"clear_screen      : {_tick(ui.get('clear_screen', True))}",
            f"분석 – 스타일     : {_tick(an.get('style', True))}",
            f"분석 – 깊이       : {_tick(an.get('depth', True))}",
            f"분석 – 장르       : {_tick(an.get('genre', True))}",
        ]

    def __repr__(self) -> str:
        dirty = " [unsaved changes]" if self._dirty else ""
        return f"SettingsManager(path={self.path!r}{dirty})"


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively merge *override* into *base* and return the result.

    * Dict values are merged recursively.
    * Scalar / list values in *override* replace those in *base*.
    * Keys present in *base* but absent from *override* are preserved.
    """
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result
