"""
Novel Generator Module – Creative Writing Assistant
====================================================
Generates long-form fiction (novels / novellas) in the style of a chosen
author, based on a user-provided background / premise.

Architecture
------------
The generation pipeline consists of three stages:

1. **Outline generation** – produces a chapter-by-chapter outline with
   brief summaries, key events, and character arcs.
2. **Chapter generation** – iterates over each outline entry and generates
   full prose for that chapter, carrying forward context from previous
   chapters to maintain continuity.
3. **Assembly** – joins all chapters into a single novel document.

Design note
-----------
Each chapter is generated in a separate API call to stay within token
limits.  A running "context summary" (the previous chapter's text,
truncated if necessary) is injected into each prompt so the narrative
remains coherent across chapters.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Generator, List, Optional

from src.model_client import AIModelClient
from src.style_analyzer import StyleAnalyzer


class NovelGenerator:
    """
    Generates a multi-chapter novel in a specified author's style.

    Parameters
    ----------
    model_client:
        Shared AIModelClient instance.
    """

    MAX_CONTEXT_CHARS = 3000

    def __init__(self, model_client: Optional[AIModelClient]) -> None:
        self.model_client = model_client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_novel(
        self,
        author_name: str,
        background: str,
        num_chapters: int = 5,
        chapter_length_words: int = 800,
        language: str = "English",
    ) -> Dict[str, Any]:
        """
        Generate a complete novel.

        Parameters
        ----------
        author_name:
            Case-insensitive key from StyleAnalyzer.AUTHOR_PROFILES.
        background:
            User-provided premise / setting / background for the story.
        num_chapters:
            Number of chapters to generate (default 5).
        chapter_length_words:
            Approximate word count per chapter (default 800).
        language:
            Target language for the generated text (default "English").

        Returns
        -------
        Dict with keys:
            - "title": str
            - "author": str
            - "chapters": list of {"chapter_num": int, "title": str, "content": str}
            - "full_text": str (all chapters joined)
            - "error": str (only present on failure)
        """
        if self.model_client is None:
            return {"error": "Novel generation requires an AI client."}

        key = author_name.lower()
        if key not in StyleAnalyzer.AUTHOR_PROFILES:
            available = ", ".join(StyleAnalyzer.AUTHOR_PROFILES.keys())
            return {
                "error": f"Author '{author_name}' not recognised. Available: {available}"
            }

        if not background or not background.strip():
            return {"error": "Background / premise is required."}

        try:
            outline = self._generate_outline(author_name, background, num_chapters, language)
            if "error" in outline:
                return {"error": f"Outline generation failed: {outline['error']}"}

            chapters = self._generate_chapters(
                author_name, background, outline, chapter_length_words, language
            )

            full_text = self._assemble_novel(outline.get("title", "Untitled"), chapters)

            return {
                "title": outline.get("title", "Untitled"),
                "author": author_name.replace("_", " ").title(),
                "chapters": chapters,
                "full_text": full_text,
            }

        except Exception as exc:
            return {"error": f"Novel generation failed: {exc}"}

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _generate_outline(
        self,
        author_name: str,
        background: str,
        num_chapters: int,
        language: str = "English",
    ) -> Dict[str, Any]:
        """Generate a chapter-by-chapter outline with titles and summaries."""
        profile = StyleAnalyzer.AUTHOR_PROFILES[author_name.lower()]
        style_section = StyleAnalyzer.build_style_prompt_section(profile)

        prompt = (
            f"You are writing a novel in the style of "
            f"{author_name.replace('_', ' ').title()}.\n\n"
            f"{style_section}\n\n"
            f"Story background / premise:\n{background}\n\n"
            f"Create a detailed outline for a {num_chapters}-chapter novel. "
            f"For each chapter provide:\n"
            f"  - Chapter number\n"
            f"  - A compelling chapter title\n"
            f"  - A 3-5 sentence summary of what happens\n"
            f"  - Key events and character developments\n\n"
            f"You MUST begin your response with the overall novel title on the "
            f"very first line using this EXACT format:\n"
            f"TITLE: [novel title]\n\n"
            f"Then list each chapter using this EXACT format:\n"
            f"CHAPTER 1: [chapter title]\n"
            f"SUMMARY: [chapter summary]\n"
            f"KEY EVENTS: [key events]\n\n"
            f"CHAPTER 2: [chapter title]\n"
            f"SUMMARY: [chapter summary]\n"
            f"KEY EVENTS: [key events]\n\n"
            f"...and so on for all {num_chapters} chapters.\n\n"
            f"Do NOT use markdown formatting (no #, *, or **). "
            f"Use ONLY the plain text format shown above.\n\n"
            f"IMPORTANT: You MUST write EVERY title, summary, and key event in {language}. "
            f"Do NOT use English unless {language} is English."
        )

        try:
            raw = self.model_client.complete(prompt, max_tokens=4000)
            return self._parse_outline(raw, num_chapters)
        except RuntimeError as exc:
            return {"error": str(exc)}

    def _parse_outline(self, raw: str, num_chapters: int) -> Dict[str, Any]:
        """Parse the raw outline text into a structured dict."""
        # Strip markdown bold/italic markers that LLMs frequently add
        cleaned = re.sub(r"\*{1,2}(.*?)\*{1,2}", r"\1", raw)
        lines = cleaned.strip().split("\n")
        title = "Untitled"
        chapters: List[Dict[str, str]] = []
        current_chapter: Optional[Dict[str, str]] = None

        for line in lines:
            line = line.strip()
            # Strip leading markdown headers (# ## ###)
            line = re.sub(r"^#{1,6}\s*", "", line)

            upper = line.upper()
            # Title detection: "TITLE:", "Title:", "NOVEL TITLE:", "Book Title:", "# Title"
            if upper.startswith("TITLE:") or upper.startswith("NOVEL TITLE:"):
                title = line.split(":", 1)[1].strip()
            elif upper.startswith("BOOK TITLE:") or upper.startswith("NOVEL:"):
                title = line.split(":", 1)[1].strip()
            # Fallback: first non-empty, non-chapter line before any CHAPTER line
            # that looks like a title (short, no colon-keyword prefix)
            elif (
                title == "Untitled"
                and line
                and not upper.startswith(("CHAPTER", "SUMMARY", "KEY EVENTS"))
                and ":" not in line
                and len(line) < 120
                and not current_chapter
            ):
                title = line

            if upper.startswith("CHAPTER"):
                if current_chapter is not None:
                    chapters.append(current_chapter)
                # Handle "CHAPTER 1:" and "Chapter 1 - Title" patterns
                after_chapter = line.split(":", 1)
                if len(after_chapter) > 1:
                    chapter_title = after_chapter[1].strip()
                else:
                    # "Chapter 1 - Some Title" or "Chapter 1 Some Title"
                    dash_split = re.split(r"\s+[-–—]\s*", line, maxsplit=1)
                    if len(dash_split) > 1:
                        chapter_title = dash_split[1].strip()
                    else:
                        chapter_title = ""
                current_chapter = {
                    "title": chapter_title,
                    "summary": "",
                    "key_events": "",
                }
            elif upper.startswith("SUMMARY:") and current_chapter is not None:
                current_chapter["summary"] = line.split(":", 1)[1].strip()
            elif upper.startswith("KEY EVENTS:") and current_chapter is not None:
                current_chapter["key_events"] = line.split(":", 1)[1].strip()
            elif current_chapter is not None and line:
                if not current_chapter["summary"] or current_chapter["summary"].endswith(" "):
                    current_chapter["summary"] += line + " "
                elif not current_chapter["key_events"]:
                    current_chapter["key_events"] += line + " "
                else:
                    current_chapter["key_events"] += line + " "

        if current_chapter is not None:
            chapters.append(current_chapter)

        if len(chapters) < num_chapters:
            for i in range(len(chapters) + 1, num_chapters + 1):
                chapters.append({
                    "title": f"Chapter {i}",
                    "summary": f"Continue the narrative.",
                    "key_events": "",
                })

        return {
            "title": title,
            "chapters": chapters[:num_chapters],
        }

    def _generate_chapters(
        self,
        author_name: str,
        background: str,
        outline: Dict[str, Any],
        chapter_length_words: int,
        language: str = "English",
    ) -> List[Dict[str, Any]]:
        """Generate full prose for each chapter in the outline."""
        profile = StyleAnalyzer.AUTHOR_PROFILES[author_name.lower()]
        style_section = StyleAnalyzer.build_style_prompt_section(profile)
        chapters: List[Dict[str, Any]] = []
        prev_context = ""

        for idx, ch_outline in enumerate(outline["chapters"]):
            chapter_num = idx + 1
            print(f"  Generating chapter {chapter_num}/{len(outline['chapters'])}...")

            context_instruction = ""
            if prev_context:
                truncated = prev_context[: self.MAX_CONTEXT_CHARS]
                if len(prev_context) > self.MAX_CONTEXT_CHARS:
                    truncated += "\n...[previous chapter truncated]..."
                context_instruction = (
                    f"\n\nPrevious chapter context (for continuity):\n{truncated}\n\n"
                    f"Continue the story naturally from where the previous chapter left off."
                )

            prompt = (
                f"Write chapter {chapter_num} of a novel in the style of "
                f"{author_name.replace('_', ' ').title()}.\n\n"
                f"{style_section}\n\n"
                f"Story background:\n{background}\n\n"
                f"Chapter {chapter_num} title: {ch_outline['title']}\n"
                f"Chapter summary: {ch_outline['summary']}\n"
                f"Key events: {ch_outline['key_events']}\n\n"
                f"Write approximately {chapter_length_words} words. "
                f"Every sentence must sound like it could have been written by "
                f"{author_name.replace('_', ' ').title()}.{context_instruction}\n\n"
                f"IMPORTANT: You MUST write the ENTIRE chapter in {language}. "
                f"Every sentence, every paragraph, every piece of dialogue must be in {language}. "
                f"Do NOT use English unless {language} is English."
            )

            try:
                content = self.model_client.complete(prompt, max_tokens=8000)
                chapters.append({
                    "chapter_num": chapter_num,
                    "title": ch_outline["title"],
                    "content": content.strip(),
                })
                prev_context = content.strip()
            except RuntimeError as exc:
                chapters.append({
                    "chapter_num": chapter_num,
                    "title": ch_outline["title"],
                    "content": f"[Chapter generation failed: {exc}]",
                })
                prev_context = ""

        return chapters

    def _assemble_novel(
        self,
        title: str,
        chapters: List[Dict[str, Any]],
    ) -> str:
        """Assemble all chapters into a single novel text."""
        parts = [f"# {title}\n\n"]

        for ch in chapters:
            parts.append(f"## Chapter {ch['chapter_num']}: {ch['title']}\n\n")
            parts.append(ch["content"])
            parts.append("\n\n---\n\n")

        return "".join(parts).rstrip("\n---\n\n")

    def generate_novel_stream(
        self,
        author_name: str,
        background: str,
        num_chapters: int = 5,
        chapter_length_words: int = 800,
        language: str = "English",
    ) -> Generator[str, None, None]:
        """
        Generate a novel while yielding progress events as JSON strings.

        Each yielded string is a JSON object with keys:
            - "type": one of "start", "outline", "chapter_start", "chapter_done", "done", "error"
            - "message": human-readable status
            - "progress": 0-100 percentage
            - "data": additional info (chapters array built up incrementally)
        """
        if self.model_client is None:
            yield json.dumps({"type": "error", "message": "Novel generation requires an AI client.", "progress": 0})
            return

        key = author_name.lower()
        if key not in StyleAnalyzer.AUTHOR_PROFILES:
            available = ", ".join(StyleAnalyzer.AUTHOR_PROFILES.keys())
            yield json.dumps({"type": "error", "message": f"Author '{author_name}' not recognised. Available: {available}", "progress": 0})
            return

        if not background or not background.strip():
            yield json.dumps({"type": "error", "message": "Background / premise is required.", "progress": 0})
            return

        try:
            yield json.dumps({"type": "start", "message": "Starting novel generation...", "progress": 0})

            yield json.dumps({"type": "outline", "message": "Generating outline...", "progress": 5})
            outline = self._generate_outline(author_name, background, num_chapters, language)
            if "error" in outline:
                yield json.dumps({"type": "error", "message": f"Outline generation failed: {outline['error']}", "progress": 5})
                return

            yield json.dumps({
                "type": "outline",
                "message": f"Outline complete: {outline.get('title', 'Untitled')}",
                "progress": 10,
                "data": {"title": outline.get("title", "Untitled"), "chapters": outline.get("chapters", [])},
            })

            chapters: List[Dict[str, Any]] = []
            prev_context = ""
            total = len(outline["chapters"])
            profile = StyleAnalyzer.AUTHOR_PROFILES[author_name.lower()]
            style_section = StyleAnalyzer.build_style_prompt_section(profile)

            for idx, ch_outline in enumerate(outline["chapters"]):
                chapter_num = idx + 1
                pct = 10 + int((chapter_num - 1) / total * 85)

                yield json.dumps({
                    "type": "chapter_start",
                    "message": f"Writing chapter {chapter_num}/{total}: {ch_outline['title']}",
                    "progress": pct,
                    "data": {"chapter_num": chapter_num, "title": ch_outline["title"]},
                })

                context_instruction = ""
                if prev_context:
                    truncated = prev_context[: self.MAX_CONTEXT_CHARS]
                    if len(prev_context) > self.MAX_CONTEXT_CHARS:
                        truncated += "\n...[previous chapter truncated]..."
                    context_instruction = (
                        f"\n\nPrevious chapter context (for continuity):\n{truncated}\n\n"
                        f"Continue the story naturally from where the previous chapter left off."
                    )

                prompt = (
                    f"Write chapter {chapter_num} of a novel in the style of "
                    f"{author_name.replace('_', ' ').title()}.\n\n"
                    f"{style_section}\n\n"
                    f"Story background:\n{background}\n\n"
                    f"Chapter {chapter_num} title: {ch_outline['title']}\n"
                    f"Chapter summary: {ch_outline['summary']}\n"
                    f"Key events: {ch_outline['key_events']}\n\n"
                    f"Write approximately {chapter_length_words} words. "
                    f"Every sentence must sound like it could have been written by "
                    f"{author_name.replace('_', ' ').title()}.{context_instruction}\n\n"
                    f"IMPORTANT: You MUST write the ENTIRE chapter in {language}. "
                    f"Every sentence, every paragraph, every piece of dialogue must be in {language}. "
                    f"Do NOT use English unless {language} is English."
                )

                try:
                    content = self.model_client.complete(prompt, max_tokens=8000)
                    chapter_data = {
                        "chapter_num": chapter_num,
                        "title": ch_outline["title"],
                        "content": content.strip(),
                    }
                    chapters.append(chapter_data)
                    prev_context = content.strip()

                    yield json.dumps({
                        "type": "chapter_done",
                        "message": f"Chapter {chapter_num} complete",
                        "progress": 10 + int(chapter_num / total * 85),
                        "data": {"chapter": chapter_data},
                    })
                except RuntimeError as exc:
                    chapters.append({
                        "chapter_num": chapter_num,
                        "title": ch_outline["title"],
                        "content": f"[Chapter generation failed: {exc}]",
                    })
                    prev_context = ""

            full_text = self._assemble_novel(outline.get("title", "Untitled"), chapters)

            yield json.dumps({
                "type": "done",
                "message": "Novel generation complete!",
                "progress": 100,
                "data": {
                    "title": outline.get("title", "Untitled"),
                    "author": author_name.replace("_", " ").title(),
                    "chapters": chapters,
                    "full_text": full_text,
                },
            })

        except Exception as exc:
            yield json.dumps({"type": "error", "message": f"Novel generation failed: {exc}", "progress": 0})
