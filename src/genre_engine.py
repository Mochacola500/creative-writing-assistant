"""
Genre Engine Module – Creative Writing Assistant
================================================
Classifies text genres and provides genre-specific writing guidelines.

Design notes
------------
* Receives a shared ``AIModelClient`` instance via constructor injection –
  no SDK connection is created inside this module.
* ``classify_genre`` combines AI classification with lightweight keyword
  heuristics so results degrade gracefully when no API key is available.
* ``get_guidelines`` calls ``model_client.complete()`` directly with a
  focused prompt, keeping the genre data and AI call in one place.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.model_client import AIModelClient


class GenreEngine:
    """
    Classifies the genre of a text and provides genre-specific writing guidelines.

    Parameters
    ----------
    model_client:
        Shared ``AIModelClient`` instance injected from ``CreativeWritingAssistant``.

    Example
    -------
    >>> engine = GenreEngine(model_client)
    >>> result = engine.classify_genre("The detective examined the blood-stained glove…")
    >>> guidelines = engine.get_guidelines("mystery")
    """

    # ------------------------------------------------------------------
    # Genre knowledge base
    # ------------------------------------------------------------------

    GENRES: Dict[str, Dict[str, Any]] = {
        "science_fiction": {
            "description": (
                "Fiction grounded in imagined future science, technology, "
                "or space exploration"
            ),
            "characteristics": [
                "technology",
                "scientific concepts",
                "future or alternate settings",
                "speculative elements",
            ],
            "key_elements": [
                "space travel",
                "artificial intelligence",
                "time travel",
                "alien civilisations",
                "dystopian societies",
            ],
            "writing_tips": [
                "Ground speculative concepts in real or plausible science.",
                "Build consistent internal rules for your fictional world.",
                "Use technology as a lens to examine present-day human concerns.",
            ],
            # Keywords used for lightweight heuristic matching
            "keywords": [
                "spaceship",
                "robot",
                "android",
                "galaxy",
                "planet",
                "cyber",
                "orbit",
                "alien",
                "warp",
                "nanobots",
            ],
        },
        "mystery": {
            "description": "Fiction centred on a crime or puzzle that must be solved",
            "characteristics": [
                "suspense",
                "red herrings",
                "carefully planted clues",
                "logical deduction",
            ],
            "key_elements": [
                "detective or investigator",
                "crime scene",
                "pool of suspects",
                "revelation of truth",
            ],
            "writing_tips": [
                "Practise fair play – all clues must be available to the reader.",
                "Use misdirection sparingly but effectively.",
                "Ensure the solution is surprising yet inevitable in retrospect.",
            ],
            "keywords": [
                "murder",
                "detective",
                "investigation",
                "clue",
                "suspect",
                "alibi",
                "evidence",
                "crime",
                "witness",
                "solved",
            ],
        },
        "psychological_thriller": {
            "description": (
                "A thriller that focuses on the mental and emotional states "
                "of its characters to generate tension"
            ),
            "characteristics": [
                "psychological tension",
                "unreliable narrator",
                "complex inner lives",
                "blurring of reality and perception",
            ],
            "key_elements": [
                "unreliable narrator",
                "psychological manipulation",
                "paranoia or obsession",
                "identity crisis",
            ],
            "writing_tips": [
                "Exploit the gap between what characters believe and what is true.",
                "Use internal monologue to draw readers into unreliable perspectives.",
                "Reveal information incrementally to sustain dread.",
            ],
            "keywords": [
                "anxiety",
                "paranoia",
                "madness",
                "sanity",
                "manipulation",
                "obsession",
                "delusion",
                "fear",
                "mind",
                "psyche",
            ],
        },
        "fantasy": {
            "description": (
                "Fiction set in an imaginary world governed by magic "
                "or supernatural forces"
            ),
            "characteristics": [
                "magic systems",
                "fantastical creatures",
                "world-building",
                "mythic or epic scope",
            ],
            "key_elements": [
                "hero's journey",
                "magic and sorcery",
                "quests",
                "mythical creatures",
                "good vs evil",
            ],
            "writing_tips": [
                "Establish clear, consistent rules for your magic system.",
                "Create an immersive world with its own history and culture.",
                "Ground fantastical elements in emotional truth.",
            ],
            "keywords": [
                "magic",
                "spell",
                "wizard",
                "dragon",
                "elf",
                "enchanted",
                "sorcerer",
                "quest",
                "kingdom",
                "prophecy",
            ],
        },
        "literary_fiction": {
            "description": (
                "Fiction that prioritises character depth, prose quality, "
                "and thematic complexity over plot momentum"
            ),
            "characteristics": [
                "rich character development",
                "lyrical or precise prose",
                "thematic ambiguity",
                "social or philosophical commentary",
            ],
            "key_elements": [
                "character transformation",
                "moral dilemmas",
                "social commentary",
                "emotional authenticity",
            ],
            "writing_tips": [
                "Let character voice shape narrative structure.",
                "Pursue thematic resonance over plot momentum.",
                "Embrace ambiguity – not every question needs an answer.",
            ],
            "keywords": [
                "identity",
                "meaning",
                "loss",
                "memory",
                "mortality",
                "redemption",
                "longing",
                "consciousness",
                "humanity",
                "existential",
            ],
        },
        "romance": {
            "description": (
                "Fiction centred on a love story with an emotionally "
                "satisfying resolution"
            ),
            "characteristics": [
                "central love relationship",
                "emotional journey",
                "tension and resolution",
                "character vulnerability",
            ],
            "key_elements": [
                "meet-cute or inciting connection",
                "obstacles to the relationship",
                "emotional climax",
                "satisfying resolution",
            ],
            "writing_tips": [
                "Develop both leads so the relationship feels earned.",
                "Use misunderstandings that arise naturally from character flaws.",
                "Balance external conflict with internal emotional growth.",
            ],
            "keywords": [
                "love",
                "heart",
                "romance",
                "passion",
                "desire",
                "relationship",
                "attraction",
                "kiss",
                "tender",
                "yearning",
            ],
        },
    }

    # Map tokens that might appear in AI responses to GENRES keys
    _AI_LABEL_MAP: Dict[str, str] = {
        "science fiction": "science_fiction",
        "sci-fi": "science_fiction",
        "scifi": "science_fiction",
        "mystery": "mystery",
        "crime": "mystery",
        "thriller": "psychological_thriller",
        "psychological": "psychological_thriller",
        "fantasy": "fantasy",
        "literary": "literary_fiction",
        "literary fiction": "literary_fiction",
        "romance": "romance",
        "romantic": "romance",
    }

    def __init__(self, model_client: AIModelClient) -> None:
        self.model_client = model_client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify_genre(self, text: str) -> Dict[str, Any]:
        """Classify the genre of *text* using AI and keyword heuristics.

        Parameters
        ----------
        text:
            The passage to classify.

        Returns
        -------
        Dict with keys:
        - ``ai_classification`` – raw AI result dict
        - ``traditional_elements`` – keyword hits per genre
        - ``recommended_genres`` – ranked list of ``{genre, confidence, source}``
        - ``confidence`` – overall confidence float (0–1)
        - ``genre_details`` – full ``GENRES`` knowledge base
        """
        keyword_hits = self._identify_genre_elements(text)

        if self.model_client is None:
            ai_result: Dict[str, Any] = {
                "error": "No AI client configured – offline mode",
                "provider": "none",
            }
        else:
            ai_result = self.model_client.classify_genre(text)

        return {
            "ai_classification": ai_result,
            "traditional_elements": keyword_hits,
            "recommended_genres": self._determine_best_matches(ai_result, keyword_hits),
            "confidence": self._calculate_confidence(ai_result),
            "genre_details": self.GENRES,
        }

    def get_guidelines(self, genre: str) -> Dict[str, Any]:
        """Return writing guidelines for *genre*, enriched with AI insights.

        Parameters
        ----------
        genre:
            A key from ``GENRES`` (e.g. ``"mystery"``, ``"fantasy"``).
            Case-insensitive.

        Returns
        -------
        Dict with keys: ``genre``, ``description``, ``characteristics``,
        ``key_elements``, ``writing_tips``, ``ai_guidelines``,
        ``recommendations``.

        If the genre is not recognised, returns ``{"error": "…"}`` instead.
        """
        key = genre.lower().replace(" ", "_")
        if key not in self.GENRES:
            return {
                "error": (
                    f"Genre '{genre}' is not recognised. "
                    f"Available genres: {list(self.GENRES.keys())}"
                )
            }

        info = self.GENRES[key]

        if self.model_client is None:
            ai_guidelines: Dict[str, Any] = {
                "error": "No AI client configured – offline mode",
                "provider": "none",
            }
        else:
            prompt = (
                f"Provide detailed writing guidelines for the {genre} genre.\n\n"
                f"Genre characteristics: {', '.join(info['characteristics'])}\n"
                f"Key elements: {', '.join(info['key_elements'])}\n\n"
                "Structure your response as follows:\n"
                "1. Essential writing techniques specific to this genre\n"
                "2. Common mistakes writers make and how to avoid them\n"
                "3. Style and tone recommendations\n"
                "4. Structural advice (pacing, chapter structure, POV)\n"
                "5. How to engage and retain readers in this genre"
            )
            try:
                ai_text = self.model_client.complete(prompt)
                ai_guidelines = {
                    "guidelines": ai_text,
                    "provider": self.model_client.provider,
                }
            except RuntimeError as exc:
                ai_guidelines = {"error": str(exc)}

        return {
            "genre": key,
            "description": info["description"],
            "characteristics": info["characteristics"],
            "key_elements": info["key_elements"],
            "writing_tips": info["writing_tips"],
            "ai_guidelines": ai_guidelines,
            "recommendations": self._build_recommendations(info, ai_guidelines),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _identify_genre_elements(self, text: str) -> Dict[str, List[str]]:
        """Return per-genre lists of keywords found in *text*."""
        lower = text.lower()
        return {
            genre: [kw for kw in info["keywords"] if kw in lower]
            for genre, info in self.GENRES.items()
        }

    def _determine_best_matches(
        self,
        ai_result: Dict[str, Any],
        keyword_hits: Dict[str, List[str]],
        top_n: int = 3,
    ) -> List[Dict[str, Any]]:
        """Merge AI-derived and keyword-derived genre matches.

        Returns a deduplicated, confidence-sorted list of up to *top_n* entries.
        Each entry is ``{"genre": str, "confidence": float, "source": str}``.
        """
        matches: List[Dict[str, Any]] = []
        seen: set[str] = set()

        # ---- AI-derived matches ----
        classification = (ai_result.get("classification") or "").lower()
        for label, genre_key in self._AI_LABEL_MAP.items():
            if label in classification and genre_key not in seen:
                matches.append({"genre": genre_key, "confidence": 0.80, "source": "ai"})
                seen.add(genre_key)

        # ---- Keyword-based matches ----
        for genre, hits in keyword_hits.items():
            if not hits or genre in seen:
                continue
            # Confidence scales with keyword density, capped at 0.75
            conf = round(
                min(len(hits) / max(len(self.GENRES[genre]["keywords"]), 1), 0.75), 2
            )
            if conf > 0:
                matches.append(
                    {"genre": genre, "confidence": conf, "source": "keywords"}
                )
                seen.add(genre)

        matches.sort(key=lambda x: x["confidence"], reverse=True)
        return matches[:top_n]

    def _calculate_confidence(self, ai_result: Dict[str, Any]) -> float:
        """Estimate overall classification confidence from the AI response text."""
        text = (ai_result.get("classification") or "").lower()
        if not text:
            return 0.5
        if any(
            phrase in text
            for phrase in ("very confident", "highly certain", "strongly")
        ):
            return 0.90
        if "moderately" in text:
            return 0.70
        if "somewhat" in text:
            return 0.50
        if "uncertain" in text or "unclear" in text:
            return 0.30
        return 0.60  # neutral default

    def _build_recommendations(
        self,
        genre_info: Dict[str, Any],
        ai_guidelines: Dict[str, Any],
    ) -> List[str]:
        """Combine static writing tips with an AI-derived excerpt."""
        recs: List[str] = list(genre_info["writing_tips"])
        guidelines_text = ai_guidelines.get("guidelines", "")
        if guidelines_text:
            # Surface the first meaningful sentence from the AI response
            first_sentence = guidelines_text.split(".")[0].strip()
            if first_sentence:
                recs.append(f"AI insight: {first_sentence}.")
        return recs
