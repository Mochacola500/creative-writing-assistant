"""
Plot Suggester Module – Creative Writing Assistant
==================================================
Generates plot development suggestions by combining AI-generated ideas
with structural heuristics.

The AIModelClient is injected from the parent CreativeWritingAssistant so
that only a single SDK connection is used across the whole application.
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.model_client import AIModelClient


class PlotSuggester:
    """
    Suggests plot development paths using a shared AI model client and
    built-in narrative-structure heuristics.

    Parameters
    ----------
    model_client:
        A pre-configured ``AIModelClient`` instance supplied by the parent
        ``CreativeWritingAssistant``.  The class never creates its own client.
    """

    PLOT_STRUCTURES: Dict[str, Dict] = {
        "three_act_structure": {
            "name": "Three-Act Structure",
            "description": "Classic setup → confrontation → resolution arc",
            "stages": [
                "Exposition",
                "Rising Action",
                "Climax",
                "Falling Action",
                "Resolution",
            ],
        },
        "hero_journey": {
            "name": "Hero's Journey",
            "description": "Campbell's monomyth – departure, initiation, return",
            "stages": [
                "Ordinary World",
                "Call to Adventure",
                "Refusal of the Call",
                "Meeting the Mentor",
                "Crossing the Threshold",
                "Tests, Allies, Enemies",
                "Approach to the Inmost Cave",
                "The Ordeal",
                "The Reward",
                "The Road Back",
                "Resurrection",
                "Return with the Elixir",
            ],
        },
        "dual_plot": {
            "name": "Dual Plot",
            "description": "Two parallel storylines that intersect and converge",
            "stages": [
                "Parallel Development",
                "Intersection",
                "Convergence",
                "Resolution",
            ],
        },
        "in_medias_res": {
            "name": "In Medias Res",
            "description": "Story begins in the middle of the action, then fills in backstory",
            "stages": [
                "Immediate conflict",
                "Backstory revelation",
                "Continued escalation",
                "Resolution",
            ],
        },
    }

    def __init__(self, model_client: AIModelClient) -> None:
        self.model_client = model_client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def suggest_development(self, story_elements: Dict[str, Any]) -> Dict:
        """
        Return a comprehensive set of plot development suggestions.

        Parameters
        ----------
        story_elements:
            A dict whose keys describe story components.  Recognised keys
            include ``characters``, ``setting``, ``theme``, and ``conflict``.
            Values may be strings or lists of strings.

        Returns
        -------
        Dict
            Keys: ``ai_suggestions``, ``traditional_suggestions``,
            ``combined_suggestions``, ``plot_structure_recommendations``,
            ``conflict_development``.
        """
        if self.model_client is None:
            ai = {
                "error": "No AI client configured – AI suggestions unavailable.",
                "provider": "none",
            }
        else:
            ai = self.model_client.suggest_plot_development(story_elements)
        traditional = self._get_traditional_suggestions(story_elements)

        return {
            "ai_suggestions": ai,
            "traditional_suggestions": traditional,
            "combined_suggestions": self._combine_suggestions(ai, traditional),
            "plot_structure_recommendations": self._recommend_plot_structures(
                story_elements
            ),
            "conflict_development": self._suggest_conflict_development(story_elements),
        }

    def get_plot_structure(self, structure_name: str) -> Dict:
        """
        Return the stages of a named plot structure.

        Parameters
        ----------
        structure_name:
            One of the keys in ``PLOT_STRUCTURES``.

        Returns
        -------
        Dict
            Structure details, or an error dict if the name is unknown.
        """
        key = structure_name.lower()
        if key not in self.PLOT_STRUCTURES:
            return {
                "error": (
                    f"Plot structure '{structure_name}' is not recognised. "
                    f"Available structures: {list(self.PLOT_STRUCTURES.keys())}"
                )
            }
        return self.PLOT_STRUCTURES[key]

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_traditional_suggestions(self, story_elements: Dict) -> List[str]:
        """Generate rule-based suggestions from the supplied story elements."""
        suggestions: List[str] = []

        if story_elements.get("characters"):
            suggestions.append(
                "Develop character arcs that mirror and amplify the central conflict."
            )
            chars = story_elements["characters"]
            if isinstance(chars, list) and len(chars) > 2:
                suggestions.append(
                    "With multiple characters, assign each a distinct goal that "
                    "naturally creates friction with the others."
                )

        if story_elements.get("setting"):
            suggestions.append(
                "Use the setting as a dynamic force – let the environment evolve "
                "alongside the plot (e.g. seasons changing, a city decaying)."
            )

        if story_elements.get("theme"):
            suggestions.append(
                "Anchor each major plot beat to the central theme so every scene "
                "earns its place in the narrative."
            )

        if story_elements.get("conflict"):
            suggestions.append(
                "Escalate the conflict in graduated steps, raising the stakes each "
                "time the protagonist thinks they've found relief."
            )

        # Universal structural tips
        suggestions.extend(
            [
                "Plant a meaningful complication at the midpoint to shift the "
                "story's direction and prevent a sagging middle.",
                "Ensure the climax directly tests the protagonist's core flaw or "
                "deepest desire – not just their physical abilities.",
                "Resolve sub-plots before the final confrontation so the ending "
                "can remain emotionally focused.",
                "Plant foreshadowing early so the resolution feels earned rather "
                "than arbitrary.",
                "Consider a 'dark night of the soul' moment just before the climax "
                "to maximise emotional stakes.",
            ]
        )

        return suggestions

    def _combine_suggestions(self, ai: Dict, traditional: List[str]) -> Dict:
        """Merge AI and heuristic suggestions into a unified view."""
        return {
            "ai": ai.get("suggestions", "No AI suggestions available"),
            "traditional": traditional,
            "note": (
                "Traditional structural principles provide a reliable scaffold; "
                "AI suggestions add creative specificity and novelty."
            ),
        }

    def _recommend_plot_structures(self, story_elements: Dict) -> List[str]:
        """
        Recommend one or more plot structures based on the story's conflict
        and theme.
        """
        recs: List[str] = []
        conflict = str(story_elements.get("conflict", "")).lower()
        theme = str(story_elements.get("theme", "")).lower()

        # --- Conflict-driven recommendations ---
        if any(
            w in conflict for w in ["mystery", "detective", "investigation", "clue"]
        ):
            recs += [
                "Use a staged-revelation structure: distribute clues across all "
                "three acts and withhold the key fact until the climax.",
                "Consider starting in medias res – drop the reader into the crime "
                "scene immediately, then unravel the backstory.",
            ]
        elif any(w in conflict for w in ["war", "battle", "survival", "army"]):
            recs += [
                "A three-act escalation works well for action-heavy stories: "
                "skirmish → major setback → decisive confrontation.",
                "Alternate between large-scale action sequences and intimate "
                "character moments to sustain emotional investment.",
            ]
        elif any(w in conflict for w in ["romance", "love", "relationship", "heart"]):
            recs += [
                "Build the romantic arc around a misunderstanding that deepens "
                "gradually, reaching its worst point just before the resolution.",
                "Use the emotional midpoint reversal (the couple nearly gets "
                "together, then is torn apart) to test the relationship's "
                "foundations.",
            ]
        elif any(w in conflict for w in ["politics", "power", "throne", "dynasty"]):
            recs += [
                "A dual-plot structure works well: one POV near the seat of power, "
                "one on the fringes, converging at the climax.",
                "Introduce a morally ambiguous antagonist whose goals partially "
                "overlap with the protagonist's.",
            ]

        # --- Theme-driven recommendations ---
        if any(w in theme for w in ["time", "past", "memory", "nostalgia"]):
            recs += [
                "Non-linear narrative can powerfully reflect a theme of fragmented "
                "memory – use time-shifts to reveal backstory at maximum impact.",
                "Contrast the protagonist's idealised memory of the past with its "
                "messy reality to create dramatic irony.",
            ]
        elif any(w in theme for w in ["identity", "self", "transformation", "growth"]):
            recs += [
                "Structure the story around three distinct phases of the "
                "protagonist's self-perception: who they think they are, who they "
                "fear they are, and who they choose to become.",
                "Each act should mark a visible, irreversible change in how the "
                "character sees themselves.",
            ]
        elif any(w in theme for w in ["isolation", "loneliness", "belonging"]):
            recs += [
                "Use physical setting (e.g. a remote lighthouse, a locked room) "
                "as an externalisation of the character's internal isolation.",
                "Introduce a catalyst character whose arrival disrupts the "
                "protagonist's equilibrium and forces a choice.",
            ]

        return recs or [
            "The classic three-act structure is a solid baseline for most stories.",
            "Consider the hero's journey if your protagonist undergoes significant "
            "personal transformation.",
        ]

    def _suggest_conflict_development(self, story_elements: Dict) -> List[str]:
        """Return actionable advice for escalating and sustaining conflict."""
        suggestions: List[str] = [
            "Establish the stakes clearly within the first quarter of the story "
            "so readers know what the protagonist stands to lose.",
            "Layer internal conflict (character's beliefs/fears) with external "
            "conflict (antagonist/environment) so they reinforce each other.",
            "Introduce obstacles that specifically exploit the protagonist's "
            "greatest weakness – this keeps conflict personal.",
            "Ensure every scene either advances the conflict or deepens a key "
            "relationship; scenes that do neither should be cut.",
            "Reserve the strongest, most devastating obstacle for the climax – "
            "spending your best conflict too early deflates the ending.",
        ]

        if story_elements.get("setting"):
            suggestions.append(
                "Leverage environmental or societal constraints (weather, law, "
                "geography) as natural, unpredictable conflict sources."
            )

        chars = story_elements.get("characters", [])
        if isinstance(chars, list) and len(chars) > 2:
            suggestions.append(
                "With a large cast, ensure each supporting character either "
                "creates a micro-conflict or resolves one – avoid passive bystanders."
            )

        return suggestions
