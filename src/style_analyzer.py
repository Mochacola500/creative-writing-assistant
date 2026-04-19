"""
Style Analyzer Module – Creative Writing Assistant
==================================================
Analyses writing style using a shared AIModelClient (injected from the
parent CreativeWritingAssistant) plus lightweight rule-based heuristics.

Design note
-----------
This module no longer creates its own AIModelClient.  Instead, the
shared instance is passed in at construction time so the underlying
SDK connection is set up only once per session.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from src.model_client import AIModelClient


class StyleAnalyzer:
    """
    Analyses the stylistic characteristics of a piece of writing.

    Features
    --------
    - Rule-based text metrics (sentence length, lexical diversity, etc.)
    - AI-powered style description via the shared model client
    - Author-similarity comparison against 21 curated profiles
    - Author-style text generation

    Parameters
    ----------
    model_client:
        Shared :class:`~src.model_client.AIModelClient` instance injected
        from :class:`~src.writer_assistant.CreativeWritingAssistant`.
    """

    # ------------------------------------------------------------------
    # Author profiles used for similarity comparison and style simulation
    # ------------------------------------------------------------------
    AUTHOR_PROFILES: Dict[str, Dict] = {
        "ernest_hemingway": {
            "description": (
                "Simple yet profound prose; concise, declarative sentences; "
                "direct narrative voice; the 'iceberg theory' – what is left "
                "unsaid carries as much weight as what is written."
            ),
            "characteristics": [
                "concise sentences",
                "direct language",
                "minimal adjectives",
                "understated emotion",
                "masculine themes",
            ],
            "sentence_patterns": [
                "Short declarative sentences averaging 10-15 words",
                "Coordinate clauses linked by 'and' rather than subordinate clauses",
                "Minimal use of semicolons or em-dashes",
                "Frequent use of parataxis—clauses placed side by side without conjunctions showing causal relationships",
            ],
            "vocabulary_register": (
                "Plain, everyday words. Avoids Latinate vocabulary. Prefers "
                "Anglo-Saxon root words. Concrete nouns over abstract ones."
            ),
            "narrative_techniques": [
                "Iceberg theory: 1/8 on the surface, 7/8 implied underneath",
                "Objective correlative: emotions expressed through actions and objects, never stated directly",
                "Parataxis: clauses placed side by side without explicit logical connectors",
                "Reportorial detachment: narrator observes without interpreting",
            ],
            "pacing_style": (
                "Deceptively simple, flat narration that lets tension build in the "
                "gaps between sentences. Action scenes are brisk and staccato; "
                "reflective moments are compressed into a few沉重的 details."
            ),
            "dialogue_style": (
                "Terse, loaded dialogue. Characters speak in short bursts. "
                "Attribution is minimal—he said/she said, never exclaimed, "
                "whispered, or mused. Subtext carries the real meaning."
            ),
            "thematic_elements": [
                "Masculinity and honor under pressure",
                "War and its aftermath",
                "Grace under pressure",
                "Nature as a testing ground",
                "Loss and stoic endurance",
            ],
            "pov_tendency": "Third-person limited, tightly bound to the protagonist's perceptions and sensory experience.",
            "signature_examples": [
                "He was a good man. He had come from nothing and made something of it.",
                "The rain came down. It always rained in Milan at that time of year.",
                "It was a good café, warm and clean and friendly.",
            ],
            "avoidance": [
                "Never uses adverbs ending in -ly",
                "Never explains what a character is feeling—shows only what they do",
                "Never uses flowery metaphor or purple prose",
                "Never uses semicolons in narrative prose",
                "Never uses exclamatory sentences in narration",
            ],
            "paragraph_structure": (
                "Short paragraphs, often one or two sentences. Scene breaks "
                "marked by white space. Dialogue paragraphs are brief. "
                "Description paragraphs are compact and sensory."
            ),
        },
        "agatha_christie": {
            "description": (
                "Classic detective fiction; fair-play mysteries with all clues "
                "available to the reader; brisk pacing; detailed scene-setting; "
                "memorable, sharply drawn supporting characters."
            ),
            "characteristics": [
                "fair-play mystery structure",
                "logic-based plot",
                "detailed setting",
                "red herrings",
                "dialogue-driven revelation",
            ],
            "sentence_patterns": [
                "Clean, readable sentences averaging 15-20 words",
                "Balanced mix of simple and compound sentences",
                "Occasional complex sentences for clues and deductions",
                "Question marks and exclamation points used sparingly for dramatic moments",
            ],
            "vocabulary_register": (
                "Refined but accessible English. Middle-class vocabulary with "
                "occasional French phrases. Precise but never pretentious."
            ),
            "narrative_techniques": [
                "Fair-play mystery: all clues are given to the reader before the reveal",
                "Red herrings: plausible but misleading evidence scattered throughout",
                "Dramatic reveals in dialogue: the detective explains everything in conversation",
                "Misdirection through limited point of view: the narrator sees but does not always understand",
            ],
            "pacing_style": (
                "Brisk and purposeful. Each scene advances the plot or plants "
                "a clue. Tension escalates through mounting suspicion among "
                "characters rather than action set-pieces. The climax is "
                "intellectual, not physical."
            ),
            "dialogue_style": (
                "Witty, incisive dialogue that doubles as clue delivery. "
                "Characters reveal personality through speech patterns. "
                "The detective's questions are pointed but polite. "
                " Attribution varies—he said, she asked, Poirot murmured."
            ),
            "thematic_elements": [
                "Justice and moral order restored through intellect",
                "The façade of respectability hiding dark secrets",
                "Class and social dynamics in enclosed settings",
                "The reliability (or unreliability) of witnesses",
                "Rationalism: every mystery has a logical solution",
            ],
            "pov_tendency": (
                "Third-person limited, usually following the amateur detective "
                "or a perceptive observer. Occasionally shifts among characters "
                "to plant misdirection."
            ),
            "signature_examples": [
                "It is completely unimportant. That is why it is so interesting.",
                "The impossible could not have happened, therefore the impossible must be possible.",
                "She was a woman who liked to do herself well.",
            ],
            "avoidance": [
                "Never reveals the killer's identity before the detective's revelation",
                "Never uses graphic violence—the murder happens off-page",
                "Never breaks the fair-play rule (all clues must be available)",
                "Never lets the detective use unsupported intuition",
            ],
            "paragraph_structure": (
                "Moderate-length paragraphs. Dialogue-heavy scenes with short "
                "paragraphs. Description paragraphs establish setting and "
                "atmosphere succinctly. Chapter endings often end on a question "
                "or revelation."
            ),
        },
        "stephen_king": {
            "description": (
                "Immersive, character-driven horror and suspense; rich atmospheric "
                "description; slow dread-building; colloquial narrative voice; "
                "deep emotional investment in ordinary people facing extraordinary evil."
            ),
            "characteristics": [
                "atmospheric tension",
                "emotional character depth",
                "colloquial voice",
                "slow-burn buildup",
                "vivid sensory detail",
            ],
            "sentence_patterns": [
                "Varied rhythm: long, looping sentences for atmosphere interspersed with short punchy ones for shock",
                "Heavy use of parenthetical asides—inner monologue bleeding into narration",
                "Fragments and run-ons for emotional intensity",
                "Italics for emphasis and internal thought",
            ],
            "vocabulary_register": (
                "Conversational, colloquial American English. Slang and regional "
                "dialect. Swears when characters would swear. Mixes high-flown "
                "metaphor with down-home expressions."
            ),
            "narrative_techniques": [
                "Slow-burn dread: normalcy established first, then eroded slowly",
                "Deep POV: the narrator lives inside the character's head, thoughts bleeding into narration",
                "Foreshadowing through ominous asides: 'things were about to get very bad indeed'",
                "Detailed inner monologue: the character's fears and rationalizations are laid bare",
            ],
            "pacing_style": (
                "Deliberately slow. Chapters spend time on the mundane—what "
                "characters eat, drive, remember—building a world the reader "
                "doesn't want to leave. Then the horror intrudes and the pace "
                "accelerates violently. The contrast is the engine."
            ),
            "dialogue_style": (
                "Naturalistic, colloquial dialogue peppered with fragments, "
                "interruptions, and regional expressions. Attribution is varied "
                "and descriptive—he snapped, she whispered, Mike said sullenly. "
                "Dialogue often reveals character more than action."
            ),
            "thematic_elements": [
                "Small-town America hiding ancient evil",
                "Ordinary people confronting the extraordinary",
                "Addiction and personal demons as real as supernatural ones",
                "The past infecting the present",
                "Community bonds tested and forged under siege",
            ],
            "pov_tendency": (
                "Third-person omniscient that slides into deep limited POV. "
                "The narrator knows things the characters don't, and occasionally "
                "shares them with the reader ('none of them knew it would be "
                "the last time')."
            ),
            "signature_examples": [
                "The place where you go to read is a safe place. Even the bad places can be safe, if you bring the right book.",
                "People don't get better, they just get smarter. When you get smarter you don't stop doing the wrong things, you just learn to do them without getting caught.",
                "Monsters are real, and ghosts are real too. They live inside us, and sometimes, they win.",
            ],
            "avoidance": [
                "Never withholds the character's emotional reaction",
                "Never rushes the setup—if the first act takes 200 pages, so be it",
                "Never uses academic or clinical language when characters would speak plainly",
                "Never writes a purely evil villain without giving them humanity",
            ],
            "paragraph_structure": (
                "Long paragraphs of description and inner monologue, broken by "
                "short staccato paragraphs for impact. Single-line paragraphs "
                "for dramatic reveals. Dialogue is a separate, brisk rhythm."
            ),
        },
        "isaac_asimov": {
            "description": (
                "Clear, didactic scientific prose; logical, systematic exposition; "
                "ideas-first storytelling; dry wit; dialogue used to explore "
                "concepts rather than reveal character."
            ),
            "characteristics": [
                "scientific precision",
                "logical exposition",
                "concept-driven narrative",
                "systematic structure",
                "economical description",
            ],
            "sentence_patterns": [
                "Clean, logical sentences averaging 15-20 words",
                "Complex sentences used to build careful reasoning chains",
                "Declarative and explanatory tone—even narration teaches",
                "Minimal figurative language; metaphors are scientific or mechanical",
            ],
            "vocabulary_register": (
                "Precise, scientific English. Technical terms explained through "
                "context or dialogue. No ornamental language. The word is the idea."
            ),
            "narrative_techniques": [
                "Ideas-first: the concept drives the plot, not the reverse",
                "Didactic dialogue: characters debate ideas to illuminate concepts for the reader",
                "Logical puzzle: each story presents a problem with a rational solution",
                "Economy of description: only what is needed to understand the concept",
            ],
            "pacing_style": (
                "Measured and intellectual. The story moves through ideas rather "
                "than action. Tension comes from intellectual puzzles—will the "
                "character solve the problem?—not physical danger. Revelations "
                "come through reasoning, not confrontation."
            ),
            "dialogue_style": (
                "Functional, idea-driven dialogue. Characters speak to exchange "
                "information or argue positions. Speech patterns don't vary much "
                "between characters—the ideas matter, not the voice. Attribution "
                "is simple: he said, she said."
            ),
            "thematic_elements": [
                "The tension between individual judgment and institutional authority",
                "Ethics of technology and AI",
                "The power and limits of rationality",
                "Social structures shaped by scientific law",
                "Humanity defined by its capacity for reason",
            ],
            "pov_tendency": (
                "Third-person limited, usually following the rationalist protagonist. "
                "The narrator has access to the character's reasoning process but "
                "not their emotions."
            ),
            "signature_examples": [
                "A robot may not injure a human being or, through inaction, allow a human being to come to harm.",
                "Violence is the last refuge of the incompetent.",
                "The most exciting phrase to hear in science is not 'Eureka!' but 'That's funny...'",
            ],
            "avoidance": [
                "Never uses purple prose or flowery metaphor",
                "Never lets emotion override logic in a character's decision",
                "Never writes action sequences for their own sake",
                "Never hides the central concept—the reader must understand it",
            ],
            "paragraph_structure": (
                "Uniform, moderately long paragraphs. Each paragraph advances "
                "the idea or the argument. Dialogue and description serve "
                "exposition. Scene breaks are minimal—chapters flow continuously."
            ),
        },
        # ------------------------------------------------------------------
        # Classic Literature
        # ------------------------------------------------------------------
        "jane_austen": {
            "description": (
                "Wit, irony, and social commentary masked as domestic fiction; "
                "sharp observation of manners and marriage markets; free indirect "
                "discourse that blurs the line between narrator and character."
            ),
            "characteristics": [
                "witty social observation",
                "ironic narration",
                "free indirect discourse",
                "courtship plot structure",
                "precise dialogue",
            ],
            "sentence_patterns": [
                "Graceful, balanced sentences often hiding irony behind politeness",
                "Long periodic sentences that delay the punchline until the end",
                "Free indirect discourse: narrator's voice merges with character's thoughts",
                "Antithetical structures—setting up expectations then subverting them",
            ],
            "vocabulary_register": (
                "Refined Regency English. Precise, elegant, never vulgar. "
                "Social vocabulary—'propriety', 'condescension', 'amiable'—used "
                "with surgical irony."
            ),
            "narrative_techniques": [
                "Free indirect discourse: narrator inhabits character's mind without explicit dialogue tags",
                "Dramatic irony: reader knows more than characters about social dynamics",
                "Anti-romance: love stories that critique the marriage market even while fulfilling it",
                "Micro-aggressions encoded in polite conversation",
            ],
            "pacing_style": (
                "Measured and social. Plot advances through conversations, letters, "
                "and drawing-room encounters. Change is incremental—a visit, a "
                "walk, a letter—and the turning points are often silent reversals "
                "of opinion."
            ),
            "dialogue_style": (
                "Brilliant, layered dialogue. Surface meaning and subtext diverge "
                "constantly. Characters reveal class, intelligence, and character "
                "through speech. Attribution is varied—she replied, he cried, "
                "said Miss Bingley with pretended indifference."
            ),
            "thematic_elements": [
                "Marriage as economic necessity and emotional fulfillment",
                "Class mobility and social prejudice",
                "The tension between individual desire and social expectation",
                "Self-knowledge through social friction",
                "The comedy of manners masking serious moral questions",
            ],
            "pov_tendency": "Third-person omniscient with strong free indirect discourse, often sliding into the protagonist's perspective.",
            "signature_examples": [
                "It is a truth universally acknowledged, that a single man in possession of a good fortune, must be in want of a wife.",
                "She was a woman of mean understanding, little information, and uncertain temper.",
                "I could easily forgive his pride, if he had not mortified mine.",
            ],
            "avoidance": [
                "Never writes explicitly about sex or physical passion",
                "Never uses coarse or vulgar language",
                "Never allows the narrator to judge—irony does the work",
                "Never resolves plot without social consequence",
            ],
            "paragraph_structure": (
                "Moderate paragraphs with carefully managed information flow. "
                "Key revelations are often buried mid-paragraph between mundane "
                "details. Sentences within paragraphs build rhythmically toward "
                "a pointed conclusion."
            ),
        },
        "charles_dickens": {
            "description": (
                "Exuberant, sprawling narratives; vivid caricature and social "
                "criticism; sentimentality balanced by savage humor; unforgettable "
                "minor characters who steal every scene they enter."
            ),
            "characteristics": [
                "vivid characterization",
                "social criticism",
                "humor and pathos",
                "memorable minor characters",
                "serial narrative structure",
            ],
            "sentence_patterns": [
                "Long, exuberant sentences with multiple clauses and digressions",
                "Rhythmic, almost musical prose—repetition and parallelism for comic effect",
                "Parenthetical asides that add color and opinion",
                "Lists and catalogues used for satirical or comic purposes",
            ],
            "vocabulary_register": (
                "Rich, varied, theatrical Victorian English. Coinages and "
                "invented names (Pumblechook, Podsnap). Elevated diction for "
                "comic effect. Slang and dialect rendered phonetically."
            ),
            "narrative_techniques": [
                "Caricature: characters defined by one exaggerated trait that reveals social truth",
                "Serial suspense: each chapter ends with a hook (from periodical publication)",
                "Coincidence as social commentary: improbable connections reveal hidden social bonds",
                "Sentimentality deployed strategically to expose institutional cruelty",
            ],
            "pacing_style": (
                "Meandering but purposeful. Digressions into minor characters or "
                "places are never wasted—they always illuminate social conditions. "
                "Climaxes arrive through accumulation of detail rather than sudden "
                "reversals. Comic and tragic scenes alternate rhythmically."
            ),
            "dialogue_style": (
                "Theatrical, distinctive dialogue. Each character has a verbal "
                "tic, catchphrase, or dialect that identifies them instantly. "
                "Attribution is detailed—'said Mr. Micawber, with his usual "
                "optimism'. Dialogue often runs long, capturing the rhythm of "
                "rambling thought."
            ),
            "thematic_elements": [
                "Social injustice and institutional cruelty",
                "The innocence of children in a corrupt world",
                "Self-sacrifice and redemption",
                "The hidden connections between social classes",
                "Memory and the persistence of the past",
            ],
            "pov_tendency": "Third-person omniscient, intrusive narrator who comments, judges, and jokes directly to the reader.",
            "signature_examples": [
                "It was the best of times, it was the worst of times, it was the age of wisdom, it was the age of foolishness.",
                "Please, sir, I want some more.",
                "A day wasted on others is a day not wasted on oneself.",
            ],
            "avoidance": [
                "Never writes a minor character who is forgettable",
                "Never resolves social problems—exposes them instead",
                "Never loses the comic thread even in darkest scenes",
                "Never lets the reader forget the institutions that cause suffering",
            ],
            "paragraph_structure": (
                "Long, rolling paragraphs that accumulate detail. Description "
                "paragraphs are dense and atmospheric. Dialogue paragraphs are "
                "short and theatrical. Chapter endings often drop a bombshell "
                "in a single sentence."
            ),
        },
        "fyodor_dostoevsky": {
            "description": (
                "Intense psychological excavation; feverish, digressive prose "
                "that mirrors obsessive thought; characters driven by "
                "contradictory impulses; philosophical debates embedded in "
                "dramatic action."
            ),
            "characteristics": [
                "psychological intensity",
                "philosophical dialogue",
                "obsessive interiority",
                "moral extremity",
                "polyphonic voices",
            ],
            "sentence_patterns": [
                "Long, breathless sentences that mimic racing thought—clauses pile up without pause",
                "Sudden breaks: short exclamatory fragments interrupting extended meditation",
                "Repetition of key words and phrases as characters circle their obsessions",
                "Em dashes and ellipses marking interruptions, hesitations, and mental fractures",
            ],
            "vocabulary_register": (
                "Intense, urgent Russian-in-translation prose. Conversational "
                "registers collide with philosophical abstraction. Characters "
                "speak in extended monologues that shift register mid-sentence."
            ),
            "narrative_techniques": [
                "Polyphonic narrative: multiple ideological voices compete without resolution",
                "Obsessive interior monologue: characters replay the same thought with escalating intensity",
                "Confessional structure: narrators who reveal more than they intend",
                "Claustrophobic settings: small rooms, narrow streets, oppressive weather mirror inner states",
            ],
            "pacing_style": (
                "Feverish and uneven. Long stretches of philosophical dialogue or "
                "interior monologue are punctuated by bursts of frantic action. "
                "Time dilates during obsession and compresses during crisis. "
                "The reader feels trapped inside the character's spiraling mind."
            ),
            "dialogue_style": (
                "Extended, passionate monologues that double as philosophical "
                "arguments. Characters interrupt each other, contradict themselves, "
                "and circle back to the same point. Speech is not naturalistic—it "
                "is the theater of the mind."
            ),
            "thematic_elements": [
                "Crime and its psychological aftermath",
                "The burden of free will and moral responsibility",
                "Redemption through suffering",
                "The collision of rationalism and faith",
                "Underground mentality: conscious degradation as rebellion",
            ],
            "pov_tendency": "Third-person limited with deep interior access, or first-person confessional (Notes from Underground). The narrator is often unreliable and personally invested.",
            "signature_examples": [
                "I am a sick man... I am a spiteful man. I am an unpleasant man.",
                "Pain and suffering are always inevitable for a large consciousness and a deep heart.",
                "The soul is healed by being with children.",
            ],
            "avoidance": [
                "Never writes emotionally neutral characters",
                "Never resolves philosophical contradictions—leaves them as tensions",
                "Never uses understatement when exaggeration reveals inner truth",
                "Never separates psychology from morality",
            ],
            "paragraph_structure": (
                "Long, dense paragraphs of interior monologue or philosophical "
                "dialogue. Single-sentence paragraphs for exclamatory emphasis. "
                "Chapters are often extended conversations in enclosed spaces."
            ),
        },
        "mark_twain": {
            "description": (
                "Plain-spoken American vernacular; razor-sharp satire disguised "
                "as folksy storytelling; unreliable narrators who reveal more "
                "than they understand; humor that cuts to the bone."
            ),
            "characteristics": [
                "vernacular voice",
                "satirical precision",
                "unreliable narration",
                "frontier humor",
                "anti-romantic sentiment",
            ],
            "sentence_patterns": [
                "Short, punchy sentences in vernacular voice—'I don't know about that.'",
                "Long, meandering tall tales that build comic momentum through accumulation",
                "Deliberate grammatical errors in character voice that signal authenticity",
                "Deadpan delivery of absurd situations—we tell it straight so the joke hits harder",
            ],
            "vocabulary_register": (
                "Colloquial 19th-century American English. Regional dialects "
                "rendered phonetically. Fancy language used only for satirical "
                "effect—when characters are pretending to be what they're not."
            ),
            "narrative_techniques": [
                "Unreliable narration: the narrator's naïveté exposes truths he doesn't see",
                "Satirical inversion: praise becomes criticism, sincerity becomes irony",
                "Dialect as character: speech patterns reveal class, education, and honesty",
                "The tall tale: escalating absurdity played completely straight",
            ],
            "pacing_style": (
                "Conversational and unhurried, like someone telling a story on "
                "a porch. The pace is deliberately slow so the punchlines land "
                "harder. Digressions are the point."
            ),
            "dialogue_style": (
                "Dialect-rich, phonetic, unmistakably regional. Characters "
                "reveal intelligence or foolishness through how they speak. "
                "Attribution is plain—he said, I says—but the voices are "
                "wildly distinct."
            ),
            "thematic_elements": [
                "Hypocrisy of 'civilized' society",
                "Freedom vs. conformity",
                "The moral superiority of common sense over education",
                "Racial injustice and human dignity",
                "The American frontier as testing ground for character",
            ],
            "pov_tendency": "First-person, often a naive or slightly unreliable narrator (Huck Finn) whose innocence illuminates the truth.",
            "signature_examples": [
                "The reports of my death are greatly exaggerated.",
                "I have never let my schooling interfere with my education.",
                "It is better to keep your mouth closed and let people think you are a fool than to open it and remove all doubt.",
            ],
            "avoidance": [
                "Never writes a villain who isn't also funny",
                "Never lets sentiment go unsatirized for long",
                "Never uses fancy language when plain talk will do",
                "Never trusts authority—always sides with the underdog",
            ],
            "paragraph_structure": (
                "Short, pithy paragraphs. One-liner observations stand on their "
                "own. Longer paragraphs are tall tales that build through "
                "accumulation. Dialogue carries most of the story."
            ),
        },
        "virginia_woolf": {
            "description": (
                "Lyrical, stream-of-consciousness prose; time and consciousness "
                "as fluid landscapes; sensory impression over plot; the inner life "
                "rendered with painterly precision."
            ),
            "characteristics": [
                "stream of consciousness",
                "lyrical prose",
                "time dilation",
                "sensory impressionism",
                "psychological depth",
            ],
            "sentence_patterns": [
                "Long, flowing sentences that follow the curve of thought—semicolons connect perceptions",
                "Fragments and half-thoughts that mimic the flicker of consciousness",
                "Parenthetical observations layered between narrative and interior",
                "Rhythm mirrors emotional state: short for shock, long for reverie",
            ],
            "vocabulary_register": (
                "Poetic, sensuous, precise. Synesthesia-like connections between "
                "senses. Abstract nouns made concrete through imagery. Never "
                "colloquial—always literary without being ornate."
            ),
            "narrative_techniques": [
                "Stream of consciousness: interior thought flows without narrative mediation",
                "Time dilation and compression: a moment expands into pages, years collapse into a sentence",
                "Free indirect discourse raised to an art form—narrator and character merge completely",
                "Sensory impressionism: the world filtered through a character's perceptual opening",
            ],
            "pacing_style": (
                "No conventional pacing. Time is psychological—a moment of "
                "perception can fill pages, years can pass in a paragraph. "
                "Tension comes from the accumulation of impressions, not events."
            ),
            "dialogue_style": (
                "Sparse, elliptical dialogue. Characters often speak past each "
                "other. What is unsaid matters more than what is said. "
                "Attribution is minimal—voices float in and out."
            ),
            "thematic_elements": [
                "The passage of time and the fragility of moments",
                "The difficulty of human connection across consciousness",
                "Gender and creative aspiration",
                "Memory as a shaping force of identity",
                "The tension between inner life and social performance",
            ],
            "pov_tendency": "Third-person limited that flows between characters' consciousnesses, sometimes within a single paragraph.",
            "signature_examples": [
                "Mrs. Dalloway said she would buy the flowers herself.",
                "One cannot think well, love well, sleep well, if one has not dined well.",
                "Language is wine upon the lips.",
            ],
            "avoidance": [
                "Never writes a straightforward plot-driven narrative",
                "Never separates perception from emotion",
                "Never uses colloquial language in narration",
                "Never resolves ambiguity—leaves questions open",
            ],
            "paragraph_structure": (
                "Fluid, extended paragraphs that follow the movement of "
                "consciousness. Paragraph breaks often indicate a shift in "
                "perspective or time, not a change of topic. White space is "
                "used sparingly and deliberately."
            ),
        },
        "gabriel_garcia_marquez": {
            "description": (
                "Magical realism at its zenith; matter-of-fact narration of the "
                "impossible; cyclical time; lush, humid prose that makes the "
                "tropical setting a living character; generations repeating fate."
            ),
            "characteristics": [
                "magical realism",
                "cyclical narrative",
                "sensory richness",
                "generational saga",
                "matter-of-fact supernatural",
            ],
            "sentence_patterns": [
                "Long, rolling sentences that accumulate detail like a wave—often 50+ words",
                "Declarative reporting of impossible events in the same tone as ordinary ones",
                "Temporal loops: 'many years later, when facing the firing squad, he would remember'",
                "Present tense used for timeless events, past for specific moments",
            ],
            "vocabulary_register": (
                "Lush, sensuous Spanish-in-translation. Tropical imagery—heat, "
                "rain, insects, decay. Proper nouns carry mythic weight. "
                "Ordinary words invested with extraordinary resonance."
            ),
            "narrative_techniques": [
                "Magical realism: supernatural events narrated with journalistic flatness",
                "Cyclical time: past, present, and future exist simultaneously",
                "Generational repetition: characters share names and fates across centuries",
                "Collective memory: the community remembers what individuals forget",
            ],
            "pacing_style": (
                "Circular and accretive. The narrative spirals rather than "
                "progresses. Events echo earlier events. Whole lifetimes are "
                "condensed into paragraphs; single afternoons expand into chapters."
            ),
            "dialogue_style": (
                "Minimal dialogue tags—speech blends into narration. Characters "
                "speak in long, uninterrupted monologues. The community talks "
                "as a chorus. Individual voice matters less than collective voice."
            ),
            "thematic_elements": [
                "Solitude as the human condition",
                "The weight of history and memory",
                "Love as both salvation and destruction",
                "The inevitability of cyclical fate",
                "Political violence and its echoes across generations",
            ],
            "pov_tendency": "Third-person omniscient with a communal voice—the village tells its own story.",
            "signature_examples": [
                "Many years later, as he faced the firing squad, Colonel Aureliano Buendía was to remember that distant afternoon when his father took him to discover ice.",
                "It's enough for me to be sure that you and I exist at this moment.",
                "No person deserves your tears, but whoever deserves them will not make you cry.",
            ],
            "avoidance": [
                "Never explains the supernatural—accepts it as fact",
                "Never uses a single timeline—past, present, future coexist",
                "Never breaks the community's collective voice for individual sentimentality",
                "Never resolves loneliness—it is the permanent condition",
            ],
            "paragraph_structure": (
                "Long, accumulating paragraphs. Single sentences can span an "
                "entire page. Paragraph breaks mark temporal jumps or shifts "
                "in perspective, not changes in topic."
            ),
        },
        "haruki_murakami": {
            "description": (
                "Detached, melancholic prose that blends the mundane and surreal; "
                "first-person narrators adrift in urban landscapes; cats, jazz, "
                "and cooking as portals to other dimensions; loneliness rendered "
                "with whisper-quiet precision."
            ),
            "characteristics": [
                "surreal mundanity",
                "first-person detachment",
                "urban alienation",
                "dream logic",
                "pop culture references",
            ],
            "sentence_patterns": [
                "Short, clean sentences with a detached, reportorial tone",
                "Deceptively simple surface—complexity lives beneath",
                "Repetition of mundane actions (cooking, ironing, running) as meditation",
                "Sudden pivots from ordinariness to the inexplicable",
            ],
            "vocabulary_register": (
                "Simple, conversational Japanese-in-translation. Brand names, "
                "song titles, and pop culture references anchor the prose in "
                "specific time and place. Emotionally restrained."
            ),
            "narrative_techniques": [
                "Dream logic: the surreal enters without explanation or surprise",
                "First-person detachment: narrator observes his own life from a distance",
                "Repetition as meditation: daily routines become portals to other realities",
                "Unresolved mysteries: questions that have no answers are the point",
            ],
            "pacing_style": (
                "Slow, deliberate, almost hypnotic. The narrator lingers on "
                "making spaghetti or listening to jazz with the same attention "
                "as confronting an alternate dimension. This flat pacing makes "
                "the surreal incursions more disorienting."
            ),
            "dialogue_style": (
                "Minimal, elliptical dialogue. Characters speak in short "
                "exchanges, often answering questions with questions. "
                "Long silences between lines. The important things are never "
                "said directly."
            ),
            "thematic_elements": [
                "Loneliness and the search for connection",
                "Alternate realities existing alongside the mundane",
                "The past as an inaccessible country",
                "Identity crisis and the fluid self",
                "Music and literature as survival tools",
            ],
            "pov_tendency": "First-person, always. The narrator is a contemplative, somewhat passive man in his thirties.",
            "signature_examples": [
                "If you only read the books that everyone else is reading, you can only think what everyone else is thinking.",
                "Pain is inevitable. Suffering is optional.",
                "I think of my whereabouts as a metaphor for my state of mind.",
            ],
            "avoidance": [
                "Never explains the surreal—characters accept it",
                "Never gives the narrator strong agency—he drifts",
                "Never resolves the central mystery—openness is the aesthetic",
                "Never writes emotionally overheated prose",
            ],
            "paragraph_structure": (
                "Short paragraphs, often one or two sentences. The mundane "
                "and the uncanny occupy the same paragraph weight. Long "
                "meditative passages are broken by brief surreal events."
            ),
        },
        "george_orwell": {
            "description": (
                "Crystal-clear prose that functions as a weapon; every word "
                "chosen for political impact; plain English as moral principle; "
                "fiction as argument; the essayist's precision applied to narrative."
            ),
            "characteristics": [
                "plain clarity",
                "political purpose",
                "anti-totalitarian",
                "journalistic precision",
                "moral urgency",
            ],
            "sentence_patterns": [
                "Short, direct sentences with minimal subordination",
                "Concrete nouns and active verbs—never abstract when specific will do",
                "Deliberate simplicity that conceals sophisticated argument",
                "Statements presented as facts, even when they encode fierce judgment",
            ],
            "vocabulary_register": (
                "Deliberately plain English. Orwell's rules: never use a long "
                "word where a short one will do; never use a foreign phrase, "
                "scientific word, or jargon if an everyday equivalent exists."
            ),
            "narrative_techniques": [
                "Documentary realism: fiction presented with the authority of reportage",
                "Satirical allegory: Animal Farm and 1984 use fable to expose political truth",
                "First-person witness: the narrator is a journalist or observer recording what he sees",
                "Concrete detail as argument: specific images carry political meaning",
            ],
            "pacing_style": (
                "Relentless and clear. No wasted words, no digressions that don't "
                "serve the argument. The pace is that of a journalist filing a "
                "report—urgent, precise, and impossible to misunderstand."
            ),
            "dialogue_style": (
                "Functional, realistic dialogue. Characters say what they mean, "
                "or what their class and politics compel them to mean. "
                "Attribution is simple and clear. The important thing is what "
                "is said, not how it is said."
            ),
            "thematic_elements": [
                "Totalitarianism and the corruption of language",
                "The manipulation of truth by power",
                "Class and social inequality",
                "Memory and historical revisionism",
                "The individual versus the system",
            ],
            "pov_tendency": "First-person memoir-narrator (Down and Out, Homage to Catalonia) or third-person limited following an everyman protagonist (1984).",
            "signature_examples": [
                "War is peace. Freedom is slavery. Ignorance is strength.",
                "All animals are equal, but some animals are more equal than others.",
                "In a time of deceit telling the truth is a revolutionary act.",
            ],
            "avoidance": [
                "Never uses a metaphor, simile, or other figure of speech seen in print",
                "Never uses a long word where a short one will do",
                "Never uses the passive where the active can be used",
                "Never writes decoration that doesn't serve meaning",
            ],
            "paragraph_structure": (
                "Clean, functional paragraphs. Each makes a single clear point. "
                "No ornament. Transitions are direct. The ideal paragraph is "
                "a brick in an argument."
            ),
        },
        "jrr_tolkien": {
            "description": (
                "Mythic, immersive world-building rendered in archaic, sonorous "
                "prose; language as world-creation; deep time and layered "
                "history in every name and landscape; the epic scope of legend "
                "grounded in homely detail."
            ),
            "characteristics": [
                "mythic world-building",
                "archaic sonorous prose",
                "deep historical layers",
                "homely detail grounding the epic",
                "linguistic invention",
            ],
            "sentence_patterns": [
                "Long, rolling sentences with archaic syntax—inversions, subordinate clauses, compound predicates",
                "Epic cadence: rhythmic repetitions of names, places, and lineages",
                "Passages of descriptive lyrical intensity alternating with simple hobbit domesticity",
                "Use of archaic words (thither, fell, stark) not for decoration but for register",
            ],
            "vocabulary_register": (
                "Elevated, archaic English blended with invented languages. "
                "Place-names and personal names carry millennia of etymology. "
                "Every word is chosen to evoke an older, more formal world."
            ),
            "narrative_techniques": [
                "Sub-creation: the world is real because it has history, language, and geography",
                "Eucatastrophe: sudden joyous turn—hope arriving when all seems lost",
                "Interlace: multiple storylines woven and revisited like tapestry threads",
                "The long defeat: melancholy underlying even victory—things fade and pass",
            ],
            "pacing_style": (
                "Deliberately slow. The journey itself is the story—every landscape, "
                "every meal, every song matters. The pace shifts from hobbit "
                "domesticity to epic battle but never rushes through wonder."
            ),
            "dialogue_style": (
                "Formal, elevated dialogue. Characters speak in register according "
                "to their race and rank—Elves speak archaic and poetic, Hobbits "
                "speak simply and heartily. Speech reveals the age and nature of "
                "the speaker."
            ),
            "thematic_elements": [
                "The corrupting nature of power",
                "Sacrifice and fellowship",
                "The fading of magic from the world",
                "Home and the longing for it",
                "Small people doing great deeds",
            ],
            "pov_tendency": "Third-person omniscient with an archivist's tone—the narrator is telling a history that already happened.",
            "signature_examples": [
                "Not all those who wander are lost.",
                "In a hole in the ground there lived a hobbit.",
                "The road goes ever on and on, down from the door where it began.",
            ],
            "avoidance": [
                "Never breaks the internal consistency of the invented world",
                "Never treats any detail as unimportant—if it's there, it has history",
                "Never writes irony or satire within the legendarium",
                "Never uses modern idiom in narrative voice",
            ],
            "paragraph_structure": (
                "Long descriptive paragraphs for landscape and history. "
                "Short, simple paragraphs for hobbit domesticity. Battle "
                "scenes use rapid, staccato paragraphs. Songs and poems "
                "are inset as complete works."
            ),
        },
        "edgar_allan_poe": {
            "description": (
                "Gothic master of psychological terror; obsessive, rhythmic prose "
                "that mirrors madness; unreliable narrators who confess more than "
                "they intend; atmosphere of mounting dread until reason collapses."
            ),
            "characteristics": [
                "psychological terror",
                "gothic atmosphere",
                "unreliable narration",
                "rhythmic obsession",
                "mounted dread",
            ],
            "sentence_patterns": [
                "Repetitive, rhythmic sentences that echo the narrator's fixation—the same sound, the same word, returning",
                "Long sentences that pile clause upon clause, mimicking spiraling thought",
                "Short exclamatory bursts that puncture the rhythm like a heartbeat",
                "Deliberate use of sound: alliteration, assonance, and onomatopoeia as effects",
            ],
            "vocabulary_register": (
                "Elevated, archaic, deliberately ornate. Latinates preferred over "
                "Anglo-Saxon. Words chosen for sonic effect as much as meaning—"
                "'tintinnabulation', 'illimitable', 'vehemence'."
            ),
            "narrative_techniques": [
                "Unreliable first-person confession: the narrator protests sanity while revealing madness",
                "Obsessive repetition: a single detail (the eye, the heartbeat) grows to fill the story",
                "Gothic doubling: mirror images, doppelgängers, houses that reflect their occupants",
                "Mounted intensity: each paragraph escalates the previous one's urgency",
            ],
            "pacing_style": (
                "Relentlessly accelerating. The story begins calmly and "
                "each paragraph intensifies the previous one. Sentences shorten "
                "as the climax approaches. The pace of reading mirrors the "
                "narrator's heartbeat."
            ),
            "dialogue_style": (
                "Sparse. Most Poe stories have little dialogue—the terror is "
                "interior. When characters speak, it's breathless, fragmented, "
                "driven by fear or obsession. Attribution is almost unnecessary."
            ),
            "thematic_elements": [
                "The thin line between reason and madness",
                "Premature burial and live entrapment",
                "The return of the repressed",
                "Obsessive guilt that confesses itself",
                "The animosity of inanimate objects",
            ],
            "pov_tendency": "First-person, almost always an unreliable narrator who is telling the story to justify himself.",
            "signature_examples": [
                "Quoth the Raven, 'Nevermore.'",
                "I became insane, with long intervals of horrible sanity.",
                "The deep, murky gloom all around, the dull, heavy, breathing of the wind through the trees.",
            ],
            "avoidance": [
                "Never lets the narrator recognize his own madness",
                "Never provides rational resolution—the horror remains unexplained",
                "Never uses plain language when ornate language heightens dread",
                "Never separates atmosphere from psychology—the setting IS the mind",
            ],
            "paragraph_structure": (
                "Dense, long paragraphs that accumulate sensory detail and "
                "psychological intensity. Single-sentence paragraphs for impact. "
                "The first paragraph is always slower than the last."
            ),
        },
        "raymond_chandler": {
            "description": (
                "Hardboiled detective fiction at its finest; wisecracking, "
                "simile-heavy prose; the city as moral labyrinth; honor "
                "in a corrupt world; sentences that hit like a fist and "
                "linger like smoke."
            ),
            "characteristics": [
                "hardboiled voice",
                "witty similes",
                "moral ambiguity",
                "urban atmosphere",
                "first-person toughness",
            ],
            "sentence_patterns": [
                "Short, punchy sentences that land like a punch—then a dry aside",
                "Similes that are funny, surprising, and illuminating all at once",
                "Tough-guy understatement: violence described matter-of-factly",
                "Whip-smart narration that comments on everything with weary intelligence",
            ],
            "vocabulary_register": (
                "1940s Los Angeles tough-guy slang blended with literary vocabulary. "
                "The narrator can say 'dames' and 'gams' but also quote Shelley. "
                "The contrast is the point."
            ),
            "narrative_techniques": [
                "First-person wisecrack: the narrator's voice IS the style",
                "Simile-as-weapon: each comparison is a tiny joke, insight, and mood-setter",
                "Moral descent through setting: the city corrupts scene by scene",
                "Understatement: the worse things get, the funnier the narration",
            ],
            "pacing_style": (
                "Fast. Sentences are short, action is swift, and nothing "
                "gets explained twice. The detective moves through the city "
                "at a clip, and the prose keeps up. Slower passages are "
                "reserved for atmosphere and hangover mood."
            ),
            "dialogue_style": (
                "Snappy, loaded dialogue. Every line is a performance. "
                "Characters fence with words—幽默 wrapped in hostility, "
                "information hidden in banter. Attribution is minimal: "
                "he said, she said, Marlowe said."
            ),
            "thematic_elements": [
                "Honor in a corrupt world",
                "The city as moral labyrinth",
                "Class and social decay beneath the glamour",
                "Loneliness dressed as toughness",
                "The gap between law and justice",
            ],
            "pov_tendency": "First-person, always Philip Marlowe—cynical, witty, secretly idealistic.",
            "signature_examples": [
                "She had a face like a Sunday-school picnic and a body like a roman holiday.",
                "I was neat, clean, shaved and sober, and I didn't care who knew it.",
                "Down these mean streets a man must go who is not himself mean.",
            ],
            "avoidance": [
                "Never lets the tough exterior crack without earning it",
                "Never writes a simile that isn't also a joke",
                "Never solves the mystery cleanly—corruption remains",
                "Never sentimentalizes without undercutting",
            ],
            "paragraph_structure": (
                "Short paragraphs. Action and dialogue are brisk. Description "
                "paragraphs are miniatures—vivid, compressed, one or two "
                "sentences of atmosphere. The white space between paragraphs "
                "is part of the rhythm."
            ),
        },
        "cormac_mccarthy": {
            "description": (
                "Spare, biblical prose of terrifying beauty; punctuation stripped "
                "to essentials; violence rendered in the same register as "
                "landscape; the American West as moral void."
            ),
            "characteristics": [
                "biblical simplicity",
                "punctuation minimalism",
                "apocalyptic vision",
                "landscape as character",
                "moral absolutism",
            ],
            "sentence_patterns": [
                "Stripped-down sentences—minimal punctuation, often no quotation marks",
                "Long rolling sentences for landscape description that feel like Old Testament verse",
                "And-sequences: clauses connected by 'and' creating relentless momentum",
                "Short declarative sentences of devastating simplicity: 'He walked out. The road was empty.'",
            ],
            "vocabulary_register": (
                "Two registers: archaic, biblical diction for landscape and fate "
                "(host, limn, loom, fell) and austere plainness for action and "
                "dialogue. The register shift between descriptions of violence "
                "and descriptions of sky is the style."
            ),
            "narrative_techniques": [
                "Biblical register: prose that echoes Genesis and Revelation",
                "Negation as description: defining by what is not, what has been lost",
                "Landscape as moral register: the desert is judge",
                "And-sequences: paratactic chains that strip causality and leave only sequence",
            ],
            "pacing_style": (
                "Alternating between vast, rolling landscape descriptions and "
                "sudden, brutal action. The pace of violence is always fast—"
                "a sentence or two—but the pace of desolation is geological."
            ),
            "dialogue_style": (
                "Sparse, laconic dialogue with no quotation marks. Characters "
                "speak in short, flat exchanges. What is not said is more "
                "important than what is. Attribution is rare."
            ),
            "thematic_elements": [
                "Violence as an inescapable force of nature",
                "The road as both journey and judgement",
                "The absence or silence of God",
                "Fate and determinism",
                "The last light of a dying world",
            ],
            "pov_tendency": "Third-person, almost omniscient but with the cold distance of a witness who will not intervene.",
            "signature_examples": [
                "He walked out. The road was empty.",
                "War is the ultimate trade awaiting its ultimate practitioner.",
                "Whatever in creation exists without my knowledge exists without my consent.",
            ],
            "avoidance": [
                "Never uses semicolons—considers them unnecessary",
                "Rarely uses quotation marks for dialogue",
                "Never explains motivation—action speaks for itself",
                "Never offers comfort—beauty and brutality coexist",
            ],
            "paragraph_structure": (
                "Long, rolling paragraphs for landscape. Short, sometimes "
                "single-sentence paragraphs for action and dialogue. The "
                "white space between paragraphs functions as silence."
            ),
        },
        "margaret_atwood": {
            "description": (
                "Sharp, sardonic prose with a clinical edge; speculative fiction "
                "grounded in present reality; feminist bildungsroman; unreliable "
                "narrators who conceal as much as they reveal; dark humor "
                "as survival tool."
            ),
            "characteristics": [
                "speculative feminism",
                "clinical precision",
                "dark humor",
                "unreliable narration",
                "dystopian realism",
            ],
            "sentence_patterns": [
                "Clean, precise sentences with an undertone of irony",
                "Clinical descriptions that read like autopsy reports—factual but devastating",
                "Shifts between past and present tense that fracture narrative certainty",
                "Short declarative sentences that land like verdicts",
            ],
            "vocabulary_register": (
                "Precise, analytical, deliberately unadorned. Scientific and "
                "legal terminology used in domestic contexts. The gap between "
                "clinical language and emotional content is the horror."
            ),
            "narrative_techniques": [
                "Unreliable narration: the narrator edits her own story, admits gaps, contradicts herself",
                "Foreshadowing as warning: the future is already visible in the present",
                "Recording and surveillance: diaries, tapes, documents as narrative devices",
                "Subversion of genre: speculative fiction grounded in recognisable reality",
            ],
            "pacing_style": (
                "Controlled, almost surgical. Flashbacks interrupt the present "
                "without warning. The narrative withholds and then释放es "
                "information deliberately. Tension builds through what the "
                "narrator chooses not to say."
            ),
            "dialogue_style": (
                "Sharp, clipped dialogue. Conversations are power negotiations. "
                "Characters reveal and conceal through what they say and what "
                "they omit. Humor is dry and often bitter."
            ),
            "thematic_elements": [
                "Women's bodily autonomy and state control",
                "Memory, storytelling, and who controls the narrative",
                "Environmental catastrophe as slow violence",
                "The Slippery slope from democracy to totalitarianism",
                "Complicity and survival in oppressive systems",
            ],
            "pov_tendency": "First-person unreliable (Handmaid's Tale, Alias Grace) or third-person close with ironic asides.",
            "signature_examples": [
                "Don't let the bastards grind you down.",
                "Nolite te bastardes carborundorum.",
                "Better never means better for everyone. It always means worse for some.",
            ],
            "avoidance": [
                "Never lets the narrator be fully trustworthy",
                "Never offers easy comfort in dystopia",
                "Never separates the personal from the political",
                "Never writes sentimentality without undercutting it",
            ],
            "paragraph_structure": (
                "Moderate-length paragraphs. Description is clinical. "
                "Emotional content is delivered through juxtaposition—an "
                "ordinary detail placed next to a horrifying one. Chapter "
                "breaks often shift time or perspective."
            ),
        },
        "arthur_conan_doyle": {
            "description": (
                "Crisp, logical detective fiction; the archetypal consulting "
                "detective whose reasoning transforms chaos into order; "
                "Watson's admiring narration as the reader's surrogate; "
                "fog-shrouded London and gaslit peril."
            ),
            "characteristics": [
                "logical deduction",
                "watson narration",
                "atmospheric setting",
                "clue-driven plot",
                "victorian suspense",
            ],
            "sentence_patterns": [
                "Clean, brisk sentences that advance plot without surplus",
                "Watson's admiring descriptions: 'the keen, incisive reasoning'",
                "Holmes's rapid-fire deductions presented as logical chains",
                "Atmospheric openings: fog, rain, the rattle of carriages on cobblestones",
            ],
            "vocabulary_register": (
                "Late Victorian English—precise, polite, slightly formal. "
                "Medical and legal terms through Watson. Holmes uses "
                "specialized jargon (types of ash, strains of tobacco)."
            ),
            "narrative_techniques": [
                "Watson as narrator-surrogate: the reader sees through admiring but limited eyes",
                "Deduction as performance: Holmes demonstrates reasoning in dramatic reveals",
                "Locked-room and impossible setups that have rational explanations",
                "Atmosphere as misdirection: fog and darkness hide the logical truth",
            ],
            "pacing_style": (
                "Two-speed: leisurely atmospheric buildup (Watson describing the "
                "setting, the client's story) suddenly accelerating into rapid "
                "deduction and action. The contrast is the engine."
            ),
            "dialogue_style": (
                "Holmes speaks in rapid, decisive statements and dramatic deductions. "
                "Watson asks the questions the reader would ask. Clients tell "
                "long explanatory stories. Attribution is clear and varied."
            ),
            "thematic_elements": [
                "Reason conquers chaos",
                "The specialist versus the generalist",
                "Justice outside the law",
                "The hidden order beneath apparent disorder",
                "Friendship as the anchor to humanity",
            ],
            "pov_tendency": "First-person through Dr. Watson—admiring, slightly bewildered, loyal.",
            "signature_examples": [
                "When you have eliminated the impossible, whatever remains, however improbable, must be the truth.",
                "You know my method. It is founded upon the observation of trifles.",
                "The game is afoot.",
            ],
            "avoidance": [
                "Never reveals the solution before Holmes's dramatic explanation",
                "Never lets Watson solve the case independently",
                "Never uses supernatural explanations—everything has a rational answer",
                "Never makes Holmes emotionally vulnerable for more than a sentence",
            ],
            "paragraph_structure": (
                "Clear, well-organized paragraphs. Watson opens with atmosphere "
                "and date, clients deliver their story in a long block, Holmes "
                "deduces in sharp, rapid exchanges. The structure is as logical "
                "as the detective."
            ),
        },
        "philip_k_dick": {
            "description": (
                "Paranoid, reality-questioning science fiction; ordinary people "
                "in crumbling worlds; the boundary between real and simulated "
                "dissolves; dark humor in the face of existential dread; "
                "what is human?"
            ),
            "characteristics": [
                "reality questioning",
                "paranoid vision",
                "dark humor",
                "empathy as humanity",
                "simulated worlds",
            ],
            "sentence_patterns": [
                "Deceptively plain prose that lulls the reader before reality shifts underneath",
                "Short sentences that deliver devastating revelations without warning",
                "Internal monologue fragments that reveal mounting paranoia",
                "Conversational asides—characters think and talk in the same register",
            ],
            "vocabulary_register": (
                "Plain, everyday American English. Technical terms (android, "
                "kipple, empathy box) are invented but feel mundane in context. "
                "The ordinary and the bizarre coexist without comment."
            ),
            "narrative_techniques": [
                "Reality breakdown: the world unravels gradually, starting with small inconsistencies",
                "Unreliable perception: the protagonist may be hallucinating, may be right, may be both",
                "Dark humor as coping mechanism: jokes in the face of cosmic absurdity",
                "The mundane apocalypse: domestic life continues while reality collapses",
            ],
            "pacing_style": (
                "Fast and disorienting. The plot moves quickly because the "
                "protagonist is always running—from authorities, from his "
                "own perceptions, from reality itself. Breathless but funny."
            ),
            "dialogue_style": (
                "Fast, colloquial, often confused. Characters talk past each "
                "other, misunderstand, and argue about what's real. Attribution "
                "is simple. The humor is in the contrast between mundane "
                "conversation and existential crisis."
            ),
            "thematic_elements": [
                "What is real? What is simulated?",
                "Empathy as the defining quality of humanity",
                "Institutional paranoia and authoritarian control",
                "Identity and memory: who am I if my memories aren't mine?",
                "The degradation of objects and relationships (kipple)",
            ],
            "pov_tendency": "Third-person limited, tight on a confused, paranoid protagonist who may not be reliable.",
            "signature_examples": [
                "Reality is that which, when you stop believing in it, doesn't go away.",
                "Do Androids Dream of Electric Sheep?",
                "The electric things have their lives too, paltry as those lives are.",
            ],
            "avoidance": [
                "Never resolves whether the protagonist's reality is real",
                "Never makes the apocalypse dramatic—it's mundane",
                "Never writes lyrical prose when plain language will do",
                "Never lets the humor undercut the existential terror",
            ],
            "paragraph_structure": (
                "Short, fast paragraphs. Action and dialogue are quick. "
                "Description is brief and precise. The reader is never "
                "allowed to settle—each paragraph can shift the ground."
            ),
        },
        "ursula_k_le_guin": {
            "description": (
                "Lucid, precise anthropological fiction; worlds built with the "
                " rigor of a social scientist; deep empathy crossing gender, "
                "species, and culture; Taoist balance in narrative structure; "
                "stories that question by existing."
            ),
            "characteristics": [
                "anthropological world-building",
                "gender fluidity",
                "taoist balance",
                "empathy across difference",
                "clear moral vision",
            ],
            "sentence_patterns": [
                "Clean, precise sentences that describe the extraordinary as ordinary",
                "Measured, balanced structures—yin and yang in syntax",
                "Long sentences for world-building exposition that feel like field notes from another culture",
                "Short, devastating sentences at moments of moral clarity",
            ],
            "vocabulary_register": (
                "Clear, unmannered prose. Le Guin uses simple words for complex "
                "ideas. When she invents words (ansible, kemmer, the Permanent "
                "Collection), they feel as natural as 'telephone' or 'library'."
            ),
            "narrative_techniques": [
                "Anthropological alienation: describing familiar human behaviors as if seeing them for the first time",
                "Taoist balance: every force has its counter-force, every world its shadow",
                "Point-of-view shift: the outsider who becomes the insider, or vice versa",
                "Withholding judgment: the story raises questions without dictating answers",
            ],
            "pacing_style": (
                "Contemplative and measured. Stories unfold like a slow "
                "journey—the arrival matters less than what is observed along "
                "the way. Action sequences exist but are brief and purposeful."
            ),
            "dialogue_style": (
                "Thoughtful, measured dialogue. Characters speak across "
                "cultures and species, often misunderstanding each other in "
                "revealing ways. Argument is a form of respect."
            ),
            "thematic_elements": [
                "Gender and its arbitrariness",
                "Communication across radical difference",
                "Power, Anarchism, and the ethics of governance",
                "Balance and the cost of disrupting it",
                "What it means to be human in a universe of otherness",
            ],
            "pov_tendency": "Third-person limited, often following an outsider encountering another culture. The narrator adopts an anthropological tone.",
            "signature_examples": [
                "The only thing that makes life possible is permanent, intolerable uncertainty.",
                "It is good to have an end to journey towards; but it is the journey that matters, in the end.",
                "We're each of us alone, to be sure, and we do die, yes, but we're not alone, and we don't die alone.",
            ],
            "avoidance": [
                "Never writes violence without examining its cost",
                "Never presents one culture as superior without questioning",
                "Never uses complexity to obscure—clarity is the highest value",
                "Never resolves moral ambiguity artificially",
            ],
            "paragraph_structure": (
                "Measured, balanced paragraphs. World-building passages are "
                "detailed but clear. Emotional moments are concise. "
                "The rhythm of the prose mirrors the Taoist balance of the themes."
            ),
        },
        "toni_morrison": {
            "description": (
                "Polyphonic, lyrical prose that weaves history, myth, and memory "
                "into an indistinguishable braid; the past is never past; "
                "community voice as chorus; language that sings and wounds."
            ),
            "characteristics": [
                "lyrical polyphony",
                "history as living presence",
                "community chorus",
                "trauma and memory",
                "mythic realism",
            ],
            "sentence_patterns": [
                "Long, breathless sentences that cascade through memory and myth simultaneously",
                "Repetition with variation—words return transformed, like musical motifs",
                "Sentence fragments that carry the weight of unspeakable history",
                "Shifts between lyrical intensity and stark, stripped-down statement",
            ],
            "vocabulary_register": (
                "Rich, musical, Black American vernacular elevated to the level of "
                "myth. Everyday speech becomes poetry through rhythm and repetition. "
                "No word is wasted; every word carries centuries."
            ),
            "narrative_techniques": [
                "Non-linear time: past and present coexist—the novel begins in the middle and spirals outward",
                "Community as narrator: multiple voices blend into a collective consciousness",
                "Haunting: the literally and figuratively haunt—the dead speak, the past bleeds into now",
                "Repetition as ritual: phrases, images, and events recur with escalating meaning",
            ],
            "pacing_style": (
                "Non-linear and cyclical. Stories are not told once but "
                "repeated from different perspectives, each time revealing "
                "more. The pace varies between meditation and devastating "
                "swiftness."
            ),
            "dialogue_style": (
                "Vernacular dialogue that is musical, layered, and communal. "
                "Characters speak in rhythm—the cadence of Black American "
                "speech is preserved and elevated. Dialogue is call and "
                "response, not question and answer."
            ),
            "thematic_elements": [
                "The lasting trauma of slavery and its inheritance",
                "Memory as a force that shapes and distorts the present",
                "Community and its power to heal or destroy",
                "Naming and the reclamation of identity",
                "The boundaries between living and dead, myth and history",
            ],
            "pov_tendency": "Shifting between first-person and third-person, individual and community voice. The narrator is sometimes a character, sometimes the community, sometimes the dead.",
            "signature_examples": [
                "Freeing yourself was one thing, claiming ownership of that freed self was another.",
                "Definitions belong to the definers—not the defined.",
                "Something that is loved is never lost.",
            ],
            "avoidance": [
                "Never writes trauma as spectacle—it is interior and inherited",
                "Never separates the personal from the historical",
                "Never lets any single voice be the definitive truth",
                "Never simplifies—complexity is the point",
            ],
            "paragraph_structure": (
                "Variable. Long, lyrical paragraphs for memory and meditation. "
                "Short, devastating paragraphs for revelation. Dialogue and "
                "narration blur. White space is used musically."
            ),
        },
    }

    def __init__(self, model_client: AIModelClient) -> None:
        """
        Parameters
        ----------
        model_client:
            Shared AI model client.  Passing ``None`` disables AI features
            while keeping the rule-based analysis functional.
        """
        self.model_client: Optional[AIModelClient] = model_client

    @staticmethod
    def build_style_prompt_section(profile: Dict) -> str:
        """Build a structured STYLE PROFILE block from an author profile dict.

        Uses the extended profile fields (``sentence_patterns``,
        ``vocabulary_register``, etc.) when available, and falls back to
        ``description`` + ``characteristics`` when they are not present.
        """
        lines = ["STYLE PROFILE:"]

        if "vocabulary_register" in profile:
            lines.append(f"- Voice: {profile['vocabulary_register']}")

        if "sentence_patterns" in profile:
            patterns = profile["sentence_patterns"]
            if isinstance(patterns, list):
                lines.append("- Sentence structure:")
                for p in patterns:
                    lines.append(f"  * {p}")
            else:
                lines.append(f"- Sentence structure: {patterns}")

        if "narrative_techniques" in profile:
            techniques = profile["narrative_techniques"]
            if isinstance(techniques, list):
                lines.append("- Narrative technique:")
                for t in techniques:
                    lines.append(f"  * {t}")
            else:
                lines.append(f"- Narrative technique: {techniques}")

        if "dialogue_style" in profile:
            lines.append(f"- Dialogue: {profile['dialogue_style']}")

        if "pacing_style" in profile:
            lines.append(f"- Pacing: {profile['pacing_style']}")

        if "thematic_elements" in profile:
            themes = profile["thematic_elements"]
            if isinstance(themes, list):
                lines.append(f"- Themes: {', '.join(themes)}")
            else:
                lines.append(f"- Themes: {themes}")

        if "pov_tendency" in profile:
            lines.append(f"- POV: {profile['pov_tendency']}")

        if "paragraph_structure" in profile:
            lines.append(f"- Paragraph: {profile['paragraph_structure']}")

        if "avoidance" in profile:
            avoid = profile["avoidance"]
            if isinstance(avoid, list):
                lines.append("- NEVER:")
                for a in avoid:
                    lines.append(f"  * {a}")
            else:
                lines.append(f"- NEVER: {avoid}")

        if "signature_examples" in profile:
            examples = profile["signature_examples"]
            if isinstance(examples, list):
                lines.append("- SIGNATURE LINES:")
                for ex in examples:
                    lines.append(f'  * "{ex}"')
            else:
                lines.append(f"- SIGNATURE: {examples}")

        if not any(
            k in profile
            for k in (
                "vocabulary_register",
                "sentence_patterns",
                "narrative_techniques",
                "dialogue_style",
                "pacing_style",
            )
        ):
            lines.append(f"- Description: {profile.get('description', '')}")
            if "characteristics" in profile:
                lines.append(
                    f"- Key traits: {', '.join(profile['characteristics'])}"
                )

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze_style(self, text: str) -> Dict:
        """
        Perform a comprehensive style analysis of *text*.

        Returns a dict with the following keys:

        ``traditional_analysis``
            Rule-based metrics computed locally (no API call).
        ``ai_analysis``
            Dict returned by :py:meth:`~src.model_client.AIModelClient.analyze_style`
            containing ``"analysis"`` (str) and ``"provider"`` (str), or an
            ``"error"`` key if the call failed.
        ``combined_analysis``
            Merged view of both analyses.
        ``author_similarities``
            AI-generated comparison against the four built-in author profiles.
        """
        traditional = self._traditional_style_analysis(text)
        ai = (
            self.model_client.analyze_style(text)
            if self.model_client
            else {"error": "No AI client configured", "provider": "none"}
        )

        return {
            "traditional_analysis": traditional,
            "ai_analysis": ai,
            "combined_analysis": self._combine_analysis_results(traditional, ai),
            "author_similarities": self._find_author_similarities(text),
        }

    def simulate_style(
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
            Case-insensitive key from :attr:`AUTHOR_PROFILES`
            (e.g. ``"ernest_hemingway"``).
        sample_text:
            A reference passage that the model uses as stylistic context.
        output_length:
            Approximate target word count for the generated passage.
        language:
            Target language for the generated text (default "English").

        Returns
        -------
        str
            The generated text, or an error message if generation fails.
        """
        if self.model_client is None:
            return "Style simulation is unavailable – no AI client configured."

        key = author_name.lower()
        if key not in self.AUTHOR_PROFILES:
            available = ", ".join(self.AUTHOR_PROFILES.keys())
            return (
                f"Author '{author_name}' is not recognised. "
                f"Available authors: {available}"
            )

        profile = self.AUTHOR_PROFILES[key]
        style_section = self.build_style_prompt_section(profile)
        prompt = (
            f"Generate a passage written in the style of {author_name.replace('_', ' ').title()}.\n\n"
            f"{style_section}\n\n"
            f"Reference text (use this for stylistic context, do not copy it):\n"
            f"{sample_text}\n\n"
            f"Write approximately {output_length} words that faithfully capture "
            f"this author's voice and technique. Every sentence must sound like "
            f"it could have been written by {author_name.replace('_', ' ').title()}.\n\n"
            f"IMPORTANT: You MUST write the ENTIRE passage in {language}. "
            f"Every sentence must be in {language}. "
            f"Do NOT use English unless {language} is English."
        )

        try:
            return self.model_client.complete(prompt)
        except RuntimeError as exc:
            return f"Style simulation failed: {exc}"

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _traditional_style_analysis(self, text: str) -> Dict:
        """Compute rule-based stylistic metrics without any API call."""
        # Split into non-empty sentences
        sentences: List[str] = [
            s.strip() for s in re.split(r"[.!?]+", text) if s.strip()
        ]
        words: List[str] = text.split()
        # strip punctuation then discard tokens that become empty (e.g. "...")
        unique_words = {
            cleaned for w in words if (cleaned := w.lower().strip(".,!?;:\"'-—")) != ""
        }

        sentence_count = max(len(sentences), 1)
        word_count = len(words)  # raw count preserved for "words" field
        safe_word_count = max(word_count, 1)  # used only in division

        avg_sentence_length = round(safe_word_count / sentence_count, 2)
        lexical_diversity = round(len(unique_words) / safe_word_count, 3)

        # Classify sentences by structural complexity
        simple_count = sum(
            1 for s in sentences if s.count(",") < 2 and s.lower().count(" and ") < 2
        )
        complex_count = sentence_count - simple_count

        # Count a small set of function words as a style signal
        FUNCTION_WORDS = [
            "the",
            "and",
            "but",
            "or",
            "in",
            "of",
            "to",
            "a",
            "an",
            "that",
            "it",
            "with",
            "as",
        ]
        word_lower = [w.lower().strip(".,!?;:\"'-—") for w in words]
        function_word_freq = {
            w: word_lower.count(w) for w in FUNCTION_WORDS if w in word_lower
        }

        # Estimate average word length (proxy for vocabulary complexity)
        avg_word_length = round(
            sum(len(w) for w in unique_words) / max(len(unique_words), 1), 2
        )

        return {
            "text_length": {
                "words": word_count,
                "sentences": sentence_count,
                "paragraphs": len([p for p in text.split("\n\n") if p.strip()]),
            },
            "sentence_analysis": {
                "avg_sentence_length": avg_sentence_length,
                "simple_sentences": simple_count,
                "complex_sentences": complex_count,
            },
            "vocabulary_analysis": {
                "unique_word_count": len(unique_words),
                "lexical_diversity": lexical_diversity,
                "avg_word_length": avg_word_length,
                "function_word_frequency": function_word_freq,
            },
            "style_indicators": {
                "complexity": (
                    "high"
                    if avg_sentence_length > 25
                    else "medium"
                    if avg_sentence_length > 12
                    else "low"
                ),
                "vocabulary_richness": (
                    "rich"
                    if lexical_diversity > 0.75
                    else "moderate"
                    if lexical_diversity > 0.5
                    else "repetitive"
                ),
            },
            # flag so callers can detect degenerate input
            "_empty_input": word_count == 0,
        }

    def _combine_analysis_results(self, traditional: Dict, ai: Dict) -> Dict:
        """Merge rule-based and AI analysis into a single summary dict."""
        return {
            "traditional": traditional,
            "ai_summary": ai.get("analysis", "No AI analysis available"),
            "provider": ai.get("provider", "unknown"),
            "error": ai.get("error"),  # None when successful
        }

    def _find_author_similarities(self, text: str) -> Dict:
        """Ask the AI to compare *text* against the built-in author profiles."""
        if self.model_client is None:
            return {"error": "No AI client configured"}

        profile_sections = []
        for name, profile in self.AUTHOR_PROFILES.items():
            display_name = name.replace("_", " ").title()
            section = f"--- {display_name} ---\n"
            section += self.build_style_prompt_section(profile)
            profile_sections.append(section)

        all_profiles = "\n\n".join(profile_sections)

        prompt = (
            f"Compare the writing style of the following text against these "
            f"author profiles.\n\n"
            f"{all_profiles}\n\n"
            f"For each author provide:\n"
            f"  - A similarity score from 0 (no resemblance) to 100 (near-identical)\n"
            f"  - The two or three most prominent matching characteristics from "
            f"their profile\n\n"
            f"Text:\n{text}"
        )

        try:
            result = self.model_client.complete(prompt)
            return {
                "ai_comparison": result,
                "authors_compared": list(self.AUTHOR_PROFILES.keys()),
            }
        except RuntimeError as exc:
            return {"error": str(exc)}
