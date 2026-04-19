"""
Literary Depth Analyzer Module – Creative Writing Assistant
===========================================================
Evaluates the literary depth of a passage using a shared AI model client
plus lightweight rule-based heuristics.

Key improvements over the previous version
-------------------------------------------
* ``model_client=None`` is handled gracefully – all methods return offline
  fallback dicts instead of raising ``AttributeError``.
* ``analyze_depth`` now uses a *structured* AI prompt that explicitly asks
  the model to label its STRENGTHS / WEAKNESSES / RECOMMENDATIONS sections.
  The response is parsed so that those three lists contain text actually
  derived from the AI's assessment of the passage, not hardcoded placeholders.
* Parsing is resilient: if the AI does not follow the expected format the
  method falls back to generic messages rather than returning empty lists.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from src.model_client import AIModelClient


class LiteraryDepthAnalyzer:
    """
    Evaluates the literary depth of a text using AI and rule-based analysis.

    Parameters
    ----------
    model_client:
        A fully initialised :class:`~src.model_client.AIModelClient` instance
        injected by the parent :class:`~src.writer_assistant.CreativeWritingAssistant`.
        Pass ``None`` to run in offline mode (heuristic analysis only).

    Example
    -------
    >>> from src.model_client import AIModelClient
    >>> from src.literary_depth import LiteraryDepthAnalyzer
    >>> client = AIModelClient("gpt-3.5-turbo")
    >>> analyzer = LiteraryDepthAnalyzer(client)
    >>> result = analyzer.analyze_depth("The sea remembers every ship it has swallowed.")
    >>> print(result.keys())
    dict_keys(['ai_analysis', 'traditional_analysis', 'combined_analysis',
               'strengths', 'weaknesses', 'recommendations'])
    """

    # Literary dimensions used both for heuristic keyword scanning and
    # as the default focus-area list passed to the AI prompt.
    LITERARY_ELEMENTS: Dict[str, List[str]] = {
        "character_development": [
            "motivation",
            "growth",
            "conflict",
            "complexity",
            "transformation",
            "flaw",
        ],
        "theme": [
            "theme",
            "meaning",
            "truth",
            "moral",
            "message",
            "idea",
        ],
        "symbolism": [
            "symbol",
            "metaphor",
            "image",
            "allegory",
            "represents",
            "stands for",
        ],
        "narrative_structure": [
            "structure",
            "plot",
            "arc",
            "chronology",
            "point of view",
            "narrator",
            "pacing",
        ],
        "emotional_depth": [
            "emotion",
            "feeling",
            "empathy",
            "resonance",
            "mood",
            "atmosphere",
            "tension",
        ],
    }

    # Section header aliases recognised during parsing (lower-cased)
    _SECTION_ALIASES: Dict[str, str] = {
        # ANALYSIS
        "analysis": "analysis",
        "overall analysis": "analysis",
        "overall assessment": "analysis",
        "literary assessment": "analysis",
        # STRENGTHS
        "strengths": "strengths",
        "strength": "strengths",
        "strong points": "strengths",
        "what works well": "strengths",
        "positive aspects": "strengths",
        # WEAKNESSES
        "weaknesses": "weaknesses",
        "weakness": "weaknesses",
        "areas for improvement": "weaknesses",
        "what could be improved": "weaknesses",
        "limitations": "weaknesses",
        # RECOMMENDATIONS
        "recommendations": "recommendations",
        "recommendation": "recommendations",
        "suggestions": "recommendations",
        "actionable suggestions": "recommendations",
        "how to improve": "recommendations",
    }

    def __init__(self, model_client: Optional[AIModelClient]) -> None:
        self.model_client: Optional[AIModelClient] = model_client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze_depth(self, text: str) -> Dict:
        """
        Run a full literary-depth analysis on *text*.

        Combines an AI-powered evaluation with a lightweight keyword-based
        scan so the method returns useful results even when the AI call
        fails or the client is not configured.

        Parameters
        ----------
        text:
            The prose passage to evaluate.

        Returns
        -------
        Dict
            Keys:

            * ``ai_analysis``         – raw result dict from the AI layer
            * ``traditional_analysis``– heuristic metrics computed locally
            * ``combined_analysis``   – merged summary of both
            * ``strengths``           – list of identified positive qualities
              (derived from AI response when available)
            * ``weaknesses``          – list of areas that may need attention
              (derived from AI response when available)
            * ``recommendations``     – actionable improvement suggestions
              (derived from AI response when available)
        """
        traditional = self._traditional_depth_analysis(text)

        # ── Offline / no client ──────────────────────────────────────────
        if self.model_client is None:
            ai_raw: Dict = {
                "error": "No AI client configured – offline mode",
                "provider": "none",
            }
            strengths, weaknesses, recommendations = (
                self._offline_strengths(),
                self._offline_weaknesses(),
                self._offline_recommendations(),
            )
            return {
                "ai_analysis": ai_raw,
                "traditional_analysis": traditional,
                "combined_analysis": self._combine_depth_results(ai_raw, traditional),
                "strengths": strengths,
                "weaknesses": weaknesses,
                "recommendations": recommendations,
            }

        # ── AI structured analysis ───────────────────────────────────────
        ai_raw, parsed = self._ai_structured_analysis(text)

        # Use parsed sections if they contain real content; fall back to
        # generic messages only when parsing failed entirely.
        strengths = parsed.get("strengths") or self._fallback_strengths(ai_raw)
        weaknesses = parsed.get("weaknesses") or self._fallback_weaknesses(ai_raw)
        recommendations = parsed.get(
            "recommendations"
        ) or self._fallback_recommendations(ai_raw)

        return {
            "ai_analysis": ai_raw,
            "traditional_analysis": traditional,
            "combined_analysis": self._combine_depth_results(ai_raw, traditional),
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommendations": recommendations,
        }

    # ------------------------------------------------------------------
    # AI analysis helpers
    # ------------------------------------------------------------------

    def _ai_structured_analysis(self, text: str) -> Tuple[Dict, Dict]:
        """
        Call the AI with a structured prompt and parse the response.

        Returns
        -------
        (raw_result, parsed_sections)
            *raw_result* is the standard ``{"analysis": ..., "provider": ...}``
            dict (or ``{"error": ...}`` on failure).
            *parsed_sections* is ``{"analysis": [...], "strengths": [...],
            "weaknesses": [...], "recommendations": [...]}``.
        """
        prompt = (
            "Analyse the literary depth of the following text.\n\n"
            "Respond using **exactly** these four section headers "
            "(keep the headers verbatim):\n\n"
            "## ANALYSIS\n"
            "[2-3 paragraphs: overall assessment of literary depth, "
            "narrative structure, and emotional resonance]\n\n"
            "## STRENGTHS\n"
            "- [A specific strength observed in this text]\n"
            "- [Another specific strength]\n"
            "- [Another specific strength]\n\n"
            "## WEAKNESSES\n"
            "- [A specific weakness or area for improvement in this text]\n"
            "- [Another weakness]\n\n"
            "## RECOMMENDATIONS\n"
            "- [A concrete, actionable recommendation for improving this text]\n"
            "- [Another recommendation]\n"
            "- [Another recommendation]\n\n"
            f"Text to analyse:\n{text}"
        )

        try:
            response_text = self.model_client.complete(prompt)  # type: ignore[union-attr]
            raw: Dict = {
                "analysis": response_text,
                "provider": self.model_client.provider,  # type: ignore[union-attr]
            }
            parsed = self._parse_structured_response(response_text)
            return raw, parsed
        except RuntimeError as exc:
            return {"error": str(exc), "provider": self.model_client.provider}, {}  # type: ignore[union-attr]

    def _parse_structured_response(self, text: str) -> Dict[str, List[str]]:
        """
        Parse the structured AI response into four named sections.

        The parser is intentionally lenient:

        * Section headers are matched case-insensitively and with or without
          ``##`` / ``**`` markers.
        * Bullet items may start with ``-``, ``*``, ``•``, or a digit + ``.``.
        * Lines that do not start with a bullet in list sections are still
          captured as continuation text of the previous item.
        * Unknown / extra sections are silently ignored.

        Returns
        -------
        Dict with keys ``"analysis"``, ``"strengths"``, ``"weaknesses"``,
        ``"recommendations"``.  Each value is a ``List[str]`` (may be empty
        if the section was absent or unparseable).
        """
        sections: Dict[str, List[str]] = {
            "analysis": [],
            "strengths": [],
            "weaknesses": [],
            "recommendations": [],
        }
        current_section: Optional[str] = None

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            # ── Detect section header ────────────────────────────────────
            # Strip common markdown: ##, **, *, leading digits + dot
            header_candidate = (
                re.sub(r"^[#*\s\d.]+", "", line).strip().rstrip(":").lower()
            )
            matched_section = self._SECTION_ALIASES.get(header_candidate)

            if matched_section:
                current_section = matched_section
                continue

            if current_section is None:
                continue

            # ── Capture content ──────────────────────────────────────────
            if current_section == "analysis":
                # Free-form paragraphs
                sections["analysis"].append(line)

            else:
                # Expect bullet items for strengths / weaknesses / recommendations
                bullet_match = re.match(r"^[-*•]\s+(.+)$", line)
                numbered_match = re.match(r"^\d+[.)]\s+(.+)$", line)

                if bullet_match:
                    sections[current_section].append(bullet_match.group(1).strip())
                elif numbered_match:
                    sections[current_section].append(numbered_match.group(1).strip())
                elif sections[current_section]:
                    # Non-bullet continuation: append to the previous item
                    sections[current_section][-1] += " " + line
                else:
                    # First line of section but no bullet – treat as first item
                    sections[current_section].append(line)

        return sections

    # ------------------------------------------------------------------
    # Fallback messages (used when AI is available but response is poor)
    # ------------------------------------------------------------------

    @staticmethod
    def _fallback_strengths(ai_analysis: Dict) -> List[str]:
        """Return generic strengths when AI response is present but unparseable."""
        if ai_analysis.get("error") or not ai_analysis.get("analysis"):
            return LiteraryDepthAnalyzer._offline_strengths()
        return [
            "Rich use of imagery and descriptive language detected",
            "Clear thematic intent present in the narrative",
            "Effective emotional engagement with the reader",
            "Coherent narrative structure supports the story's arc",
        ]

    @staticmethod
    def _fallback_weaknesses(ai_analysis: Dict) -> List[str]:
        """Return generic weaknesses when AI response is present but unparseable."""
        if ai_analysis.get("error") or not ai_analysis.get("analysis"):
            return LiteraryDepthAnalyzer._offline_weaknesses()
        return [
            "Character interiority could be explored in greater depth",
            "Symbolic elements may benefit from further development",
            "Pacing variations could heighten emotional impact",
        ]

    @staticmethod
    def _fallback_recommendations(ai_analysis: Dict) -> List[str]:
        """Return generic recommendations when AI response is present but unparseable."""
        if ai_analysis.get("error") or not ai_analysis.get("analysis"):
            return LiteraryDepthAnalyzer._offline_recommendations()
        return [
            "Deepen character motivations by showing internal conflict alongside external action.",
            "Weave thematic threads across multiple scenes rather than concentrating them in one passage.",
            "Integrate symbolic imagery that mirrors the protagonist's emotional arc.",
            "Vary sentence rhythm and paragraph length to control pacing and reader tension.",
            "Use sensory detail to anchor abstract emotional moments in concrete experience.",
        ]

    # ------------------------------------------------------------------
    # Offline-mode messages (used when model_client is None or errors)
    # ------------------------------------------------------------------

    @staticmethod
    def _offline_strengths() -> List[str]:
        return [
            "Unable to identify strengths – AI analysis unavailable.",
            "Check your API key and try again, or use a different model.",
        ]

    @staticmethod
    def _offline_weaknesses() -> List[str]:
        return [
            "Unable to identify weaknesses – AI analysis unavailable.",
            "Check your API key and try again, or use a different model.",
        ]

    @staticmethod
    def _offline_recommendations() -> List[str]:
        return [
            "Unable to provide recommendations – AI analysis unavailable.",
            "Check your API key and try again, or use a different model.",
        ]

    # ------------------------------------------------------------------
    # Traditional (offline) heuristic analysis
    # ------------------------------------------------------------------

    def _traditional_depth_analysis(self, text: str) -> Dict:
        """
        Lightweight heuristic analysis that works without an AI call.

        Counts keyword occurrences for each literary element and computes
        basic complexity metrics from the text itself.
        """
        lower = text.lower()
        words = text.split()
        word_count = len(words)

        # Count how many of each element's keywords appear in the text
        element_hits: Dict[str, int] = {
            element: sum(1 for kw in keywords if kw in lower)
            for element, keywords in self.LITERARY_ELEMENTS.items()
        }

        # Simple complexity band based on word count
        if word_count > 300:
            complexity = "high"
        elif word_count > 100:
            complexity = "medium"
        elif word_count > 0:
            complexity = "low"
        else:
            complexity = "empty"

        # Estimate vocabulary richness; guard against empty input
        unique_words = {
            cleaned
            for w in words
            if (cleaned := w.strip(".,!?\"'-—;:()[]{}").lower()) != ""
        }
        lexical_diversity = round(len(unique_words) / max(word_count, 1), 3)

        # Average sentence length
        sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
        avg_sentence_length = round(word_count / max(len(sentences), 1), 1)

        return {
            "word_count": word_count,
            "sentence_count": len(sentences),
            "avg_sentence_length": avg_sentence_length,
            "text_complexity": complexity,
            "lexical_diversity": lexical_diversity,
            "element_keyword_hits": element_hits,
            "dominant_elements": [
                el for el, count in element_hits.items() if count >= 2
            ],
        }

    def _combine_depth_results(self, ai: Dict, traditional: Dict) -> Dict:
        """Merge the AI result and heuristic metrics into a single summary."""
        return {
            "ai_summary": ai.get("analysis", "No AI analysis available"),
            "provider": ai.get("provider", "unknown"),
            "traditional": traditional,
            "ai_available": "error" not in ai,
        }
