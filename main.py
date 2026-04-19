"""
Creative Writing Assistant – Interactive CLI Entry Point
========================================================
Run this file directly to start the interactive menu:

    python main.py

CLI flags:
    --model  / -m   Override the model set in settings.json for this session
    --no-clear      Do not clear the screen between interactions
    --settings      Path to a custom settings file (default: settings.json)

On first run, ``settings.json`` is created automatically with sensible
defaults.  Every subsequent run reads and applies those settings before
anything else happens.
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap
from typing import Any, Dict, List, Optional, Tuple

# ── project root on path ──────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import MODEL_CONFIG
from src.genre_engine import GenreEngine
from src.settings_manager import DEFAULT_SETTINGS, SettingsManager
from src.style_analyzer import StyleAnalyzer
from src.writer_assistant import CreativeWritingAssistant

# ── terminal width ─────────────────────────────────────────────────────────────
_WIDTH = min(os.get_terminal_size().columns if sys.stdout.isatty() else 80, 100)


# ══════════════════════════════════════════════════════════════════════════════
# Display helpers
# ══════════════════════════════════════════════════════════════════════════════


def _hr(char: str = "─", width: int = _WIDTH) -> str:
    return char * width


def _section(title: str) -> None:
    print()
    print(_hr())
    print(f"  {title}")
    print(_hr())


def _wrap(text: str, indent: int = 2) -> str:
    prefix = " " * indent
    return textwrap.fill(
        str(text),
        width=_WIDTH - indent,
        initial_indent=prefix,
        subsequent_indent=prefix,
    )


def _print_kv(label: str, value: Any, indent: int = 2) -> None:
    label_str = f"{' ' * indent}{label}: "
    val_str = str(value)
    if len(label_str) + len(val_str) <= _WIDTH:
        print(f"{label_str}{val_str}")
    else:
        print(label_str)
        print(_wrap(val_str, indent + 2))


def _clear() -> None:
    os.system("cls" if sys.platform == "win32" else "clear")


def _pause() -> None:
    print()
    input("  계속하려면 Enter 키를 누르세요…")


def _tick(value: Any) -> str:
    return "✓" if value else "✗"


# ══════════════════════════════════════════════════════════════════════════════
# Banner & Menu
# ══════════════════════════════════════════════════════════════════════════════

_BANNER = r"""
   ____                _   _              __        __    _ _   _
  / ___|_ __ ___  __ _| |_(_)_   _____   \ \      / / __(_) |_(_)_ __   __ _
 | |   | '__/ _ \/ _` | __| \ \ / / _ \   \ \ /\ / / '__| | __| | '_ \ / _` |
 | |___| | |  __/ (_| | |_| |\ V /  __/    \ V  V /| |  | | |_| | | | | (_| |
  \____|_|  \___|\__,_|\__|_| \_/ \___|     \_/\_/ |_|  |_|\__|_|_| |_|\__, |
                                                                         |___/
        A s s i s t a n t                              AI-Powered Edition
"""

_MENU_ITEMS: List[Tuple[str, str]] = [
    ("1", "전체 분석          │ 스타일 + 문학적 깊이 + 장르를 한 번에 분석"),
    ("2", "스타일 분석        │ 문장 구조·어휘·작가 특성 분석"),
    ("3", "문학적 깊이 분석   │ 캐릭터·주제·상징·서사 구조 평가"),
    ("4", "장르 분류          │ 텍스트 장르 자동 감지"),
    ("5", "장르 가이드라인    │ 특정 장르의 집필 기법·팁 조회"),
    ("6", "작가 스타일 시뮬레이션 │ 유명 작가 스타일로 텍스트 생성"),
    ("7", "플롯 개발 제안     │ 스토리 요소를 바탕으로 플롯 아이디어 생성"),
    ("8", "설정 관리          │ 모델·파라미터·UI·분석 항목 설정"),
    ("9", "도움말             │ 기능 설명 및 사용 팁"),
    ("0", "종료"),
]


def _print_banner(assistant: CreativeWritingAssistant, sm: SettingsManager) -> None:
    print(_BANNER)
    provider = assistant.model_client.provider if assistant.model_client else "오프라인"
    status = "✓ 온라인" if assistant.model_client else "✗ 오프라인 (AI 없음)"
    mp = sm.get_model_params()
    unsaved = "  [설정 미저장]" if sm.has_unsaved_changes else ""

    print(_hr("═"))
    print(f"  모델       : {assistant.model_name}  [{provider}]   {status}")
    print(
        f"  temperature: {mp.get('temperature', '-')}  │  "
        f"max_tokens: {mp.get('max_tokens', '-')}  │  "
        f"top_p: {mp.get('top_p', '-')}"
    )
    an = sm.all().get("analysis", {})
    flags = (
        f"스타일 {_tick(an.get('style', True))}  "
        f"깊이 {_tick(an.get('depth', True))}  "
        f"장르 {_tick(an.get('genre', True))}"
    )
    print(f"  전체분석   : {flags}  │  설정 파일: {os.path.basename(sm.path)}{unsaved}")
    print(_hr("═"))


def _print_menu() -> None:
    # Borders are computed from _WIDTH so they align on any terminal width.
    inner = _WIDTH - 4  # space between the two │ characters
    border_top = "  ┌" + "─" * inner + "┐"
    border_mid = "  ├" + "─" * inner + "┤"
    border_bot = "  └" + "─" * inner + "┘"
    # Korean title – pad with spaces manually because len() != display width
    title_raw = "메  인  메  뉴"
    title_display_len = len(title_raw) + 2  # rough terminal width (each char = 2)
    pad = max(inner - title_display_len, 0)
    left_pad = pad // 2
    right_pad = pad - left_pad
    title_line = "  │" + " " * (left_pad + 1) + title_raw + " " * (right_pad + 1) + "│"

    print()
    print(border_top)
    print(title_line)
    print(border_mid)
    for num, desc in _MENU_ITEMS:
        line = f"  │  [{num}]  {desc}"
        line = line.ljust(_WIDTH - 1) + "│"
        print(line)
    print(border_bot)
    print()


# ══════════════════════════════════════════════════════════════════════════════
# Input helpers
# ══════════════════════════════════════════════════════════════════════════════

_SAMPLE_TEXT = (
    "The old lighthouse stood on the cliffs, its beacon cutting through the fog "
    "like a sword pointing toward the sea. Behind its weathered walls, secrets "
    "waited in the darkness. The waves crashed against the rocks below, creating "
    "a constant rhythm that seemed to echo the beating of the old keeper's heart. "
    "He had tended the light for forty years, watching ships pass, watching storms "
    "rise and fall, never once leaving the island that had become both his prison "
    "and his sanctuary."
)


def _input_text() -> Optional[str]:
    """여러 줄 텍스트 입력. 빈 줄 2회 → 완료 / s → 샘플 / q → 취소."""
    print()
    print("  ┌─ 텍스트 입력 ──────────────────────────────────────────────────")
    print("  │  • 텍스트를 붙여넣거나 입력한 뒤 빈 줄에서 Enter 두 번")
    print("  │  • [s] + Enter → 샘플 텍스트 사용")
    print("  │  • [q] + Enter → 취소하고 메뉴로 돌아가기")
    print("  └────────────────────────────────────────────────────────────────")
    print()

    lines: List[str] = []
    blank_count = 0

    while True:
        try:
            line = input("  > ")
        except (EOFError, KeyboardInterrupt):
            print()
            return None

        stripped = line.strip().lower()
        if not lines and stripped == "s":
            print()
            print("  [샘플 텍스트 사용]")
            print(_wrap(_SAMPLE_TEXT, 2))
            return _SAMPLE_TEXT

        if not lines and stripped == "q":
            return None

        if line.strip() == "":
            blank_count += 1
            if blank_count >= 2:
                break
        else:
            blank_count = 0
            lines.append(line)

    text = "\n".join(lines).strip()
    if not text:
        print("  ⚠  텍스트가 비어 있습니다.")
        return None
    return text


def _choose_from_list(
    title: str, items: List[str], zero_label: str = "취소"
) -> Optional[str]:
    """번호 목록에서 항목 하나를 선택한다. 취소 시 None."""
    print()
    print(f"  {title}")
    print(f"  {_hr('-', _WIDTH - 2)}")
    for i, item in enumerate(items, start=1):
        print(f"  [{i:2d}]  {item}")
    print(f"  [ 0]  {zero_label}")
    print()

    while True:
        try:
            raw = input("  선택 번호 입력: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None

        if raw == "0":
            return None
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(items):
                return items[idx]
        print("  ⚠  올바른 번호를 입력하세요.")


def _input_story_elements() -> Optional[Dict[str, List[str]]]:
    """플롯 개발에 필요한 스토리 요소를 단계별 입력."""
    fields = [
        ("characters", "등장인물  (예: 탐정, 피해자, 용의자)"),
        ("setting", "배경      (예: 폐등대, 폭풍우 치는 밤, 고립된 섬)"),
        ("theme", "테마      (예: 고독, 속죄, 진실 추구)"),
        ("conflict", "갈등      (예: 살인 미스터리, 외부 위협, 내적 죄책감)"),
    ]

    print()
    print("  ┌─ 스토리 요소 입력 ──────────────────────────────────────────────")
    print("  │  각 항목을 쉼표(,)로 구분해 입력하세요.")
    print("  │  [q] + Enter → 취소  /  Enter 그냥 → 항목 건너뛰기")
    print("  └────────────────────────────────────────────────────────────────")

    elements: Dict[str, List[str]] = {}
    for key, label in fields:
        print()
        try:
            raw = input(f"  {label}\n  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None

        if raw.lower() == "q":
            return None

        values = [v.strip() for v in raw.split(",") if v.strip()]
        if values:
            elements[key] = values

    if not elements:
        print("  ⚠  입력된 스토리 요소가 없습니다.")
        return None

    return elements


def _input_float(prompt: str, lo: float, hi: float, current: float) -> Optional[float]:
    """범위 내 실수를 입력받는다. Enter → 현재 값 유지."""
    while True:
        try:
            raw = input(
                f"  {prompt} [{lo}–{hi}] (현재: {current}, Enter = 유지): "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if raw == "":
            return current
        try:
            val = float(raw)
            if lo <= val <= hi:
                return val
            print(f"  ⚠  {lo} 이상 {hi} 이하의 값을 입력하세요.")
        except ValueError:
            print("  ⚠  숫자를 입력하세요.")


def _input_int(prompt: str, lo: int, hi: int, current: int) -> Optional[int]:
    """범위 내 정수를 입력받는다. Enter → 현재 값 유지."""
    while True:
        try:
            raw = input(
                f"  {prompt} [{lo}–{hi}] (현재: {current}, Enter = 유지): "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if raw == "":
            return current
        try:
            val = int(raw)
            if lo <= val <= hi:
                return val
            print(f"  ⚠  {lo} 이상 {hi} 이하의 값을 입력하세요.")
        except ValueError:
            print("  ⚠  정수를 입력하세요.")


# ══════════════════════════════════════════════════════════════════════════════
# Result formatters
# ══════════════════════════════════════════════════════════════════════════════


def _fmt_style(result: Dict[str, Any]) -> None:
    trad = result.get("traditional_analysis", {})
    ai = result.get("ai_analysis", {})
    sim = result.get("author_similarities", {})

    _section("📊  전통적 분석 지표")
    length = trad.get("text_length", {})
    _print_kv("단어 수", length.get("words", "-"))
    _print_kv("문장 수", length.get("sentences", "-"))
    _print_kv("단락 수", length.get("paragraphs", "-"))

    sa = trad.get("sentence_analysis", {})
    _print_kv("평균 문장 길이", f"{sa.get('avg_sentence_length', '-')} 단어")
    _print_kv("단순 문장", sa.get("simple_sentences", "-"))
    _print_kv("복합 문장", sa.get("complex_sentences", "-"))

    va = trad.get("vocabulary_analysis", {})
    _print_kv("고유 단어 수", va.get("unique_word_count", "-"))
    _print_kv("어휘 다양성", va.get("lexical_diversity", "-"))
    _print_kv("평균 단어 길이", f"{va.get('avg_word_length', '-')} 자")

    si = trad.get("style_indicators", {})
    _print_kv("문장 복잡도", si.get("complexity", "-"))
    _print_kv("어휘 풍부도", si.get("vocabulary_richness", "-"))

    if ai.get("analysis"):
        _section("🤖  AI 스타일 분석")
        print(_wrap(ai["analysis"], 2))

    if sim.get("ai_comparison"):
        _section("👤  작가 유사도 비교")
        print(_wrap(sim["ai_comparison"], 2))
    elif sim.get("error"):
        print(f"\n  ⚠  작가 비교 오류: {sim['error']}")


def _fmt_depth(result: Dict[str, Any]) -> None:
    ai = result.get("ai_analysis", {})
    trad = result.get("traditional_analysis", {})

    _section("📊  기본 지표")
    _print_kv("단어 수", trad.get("word_count", "-"))
    _print_kv("텍스트 복잡도", trad.get("text_complexity", "-"))
    _print_kv("어휘 다양성", trad.get("lexical_diversity", "-"))

    dominant = trad.get("dominant_elements", [])
    if dominant:
        _print_kv("두드러진 문학 요소", ", ".join(dominant))

    hits = trad.get("element_keyword_hits", {})
    if hits:
        print()
        print("  키워드 감지 수:")
        for elem, count in hits.items():
            bar = "█" * count if count else "·"
            print(f"    {elem:<25}  {bar}  ({count})")

    if ai.get("analysis"):
        _section("🤖  AI 문학적 깊이 분석")
        print(_wrap(ai["analysis"], 2))

    strengths = result.get("strengths", [])
    if strengths and "unavailable" not in strengths[0].lower():
        _section("✅  강점")
        for s in strengths:
            print(f"    •  {s}")

    weaknesses = result.get("weaknesses", [])
    if weaknesses and "unavailable" not in weaknesses[0].lower():
        _section("⚠  개선 포인트")
        for w in weaknesses:
            print(f"    •  {w}")

    recs = result.get("recommendations", [])
    if recs and "unavailable" not in recs[0].lower():
        _section("💡  권고사항")
        for r in recs:
            print(f"    •  {r}")


def _fmt_genre(result: Dict[str, Any]) -> None:
    ai_cls = result.get("ai_classification", {})
    recs = result.get("recommended_genres", [])
    conf = result.get("confidence", 0.0)
    trad_els = result.get("traditional_elements", {})

    _section("🏷  추천 장르 (종합)")
    if recs:
        for i, item in enumerate(recs, start=1):
            genre = item.get("genre", "?").replace("_", " ").title()
            conf_g = int(item.get("confidence", 0) * 100)
            source = item.get("source", "?")
            filled = int(conf_g / 5)
            bar = "█" * filled + "░" * (20 - filled)
            print(f"    {i}. {genre:<28} [{bar}] {conf_g:3d}%  ({source})")
    else:
        print("    감지된 장르 없음")
    _print_kv("전체 신뢰도", f"{int(conf * 100)}%")

    _section("🔍  키워드 기반 장르 신호")
    has_hits = False
    for genre, kws in trad_els.items():
        if kws:
            has_hits = True
            print(f"    {genre.replace('_', ' ').title():<28}  {', '.join(kws)}")
    if not has_hits:
        print("    감지된 키워드 없음")

    if ai_cls.get("classification"):
        _section("🤖  AI 장르 분류 상세")
        print(_wrap(ai_cls["classification"], 2))


def _fmt_guidelines(result: Dict[str, Any]) -> None:
    if "error" in result:
        print(f"\n  ✗  {result['error']}")
        return

    genre = result.get("genre", "").replace("_", " ").title()
    _section(f"📖  {genre}  장르 가이드라인")
    _print_kv("설명", result.get("description", "-"))

    for label, key in [("특성", "characteristics"), ("핵심 요소", "key_elements")]:
        items = result.get(key, [])
        if items:
            print()
            print(f"  {label}:")
            for c in items:
                print(f"    •  {c}")

    tips = result.get("writing_tips", [])
    if tips:
        _section("✍️  기본 집필 팁")
        for t in tips:
            print(f"    •  {t}")

    recs = result.get("recommendations", [])
    if recs:
        _section("💡  권고사항")
        for r in recs:
            print(f"    •  {r}")

    ai_g = result.get("ai_guidelines", {})
    if ai_g.get("guidelines"):
        _section("🤖  AI 심화 가이드라인")
        print(_wrap(ai_g["guidelines"], 2))


def _fmt_plot(result: Dict[str, Any]) -> None:
    if "error" in result:
        print(f"\n  ✗  {result['error']}")
        return

    ai = result.get("ai_suggestions", {})
    trad = result.get("traditional_suggestions", [])
    strct = result.get("plot_structure_recommendations", [])
    conf = result.get("conflict_development", [])

    if ai.get("suggestions"):
        _section("🤖  AI 플롯 아이디어")
        print(_wrap(ai["suggestions"], 2))

    if trad:
        _section("📚  구조 기반 제안")
        for t in trad:
            print(f"    •  {t}")

    if strct:
        _section("🗺  플롯 구조 추천")
        for s in strct:
            print(f"    •  {s}")

    if conf:
        _section("⚡  갈등 발전 전략")
        for c in conf:
            print(f"    •  {c}")


# ══════════════════════════════════════════════════════════════════════════════
# Feature handlers
# ══════════════════════════════════════════════════════════════════════════════


def _run_full_analysis(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("1  전체 분석")
    text = _input_text()
    if not text:
        return

    # 설정 파일의 분석 항목 플래그를 적용한다
    an = sm.all().get("analysis", {})
    do_style = an.get("style", True)
    do_depth = an.get("depth", True)
    do_genre = an.get("genre", True)

    if not any([do_style, do_depth, do_genre]):
        print("  ⚠  설정에서 모든 분석 항목이 비활성화되어 있습니다.")
        print("      설정 관리 [8] → 기본 분석 항목 [4]에서 활성화하세요.")
        return

    print()
    print("  분석 중…")
    result = assistant.analyze_text(
        text,
        style_analysis=do_style,
        depth_analysis=do_depth,
        genre_analysis=do_genre,
    )

    if "error" in result:
        print(f"  ✗  {result['error']}")
        return

    total = sum([do_style, do_depth, do_genre])
    current = 0

    if "style_analysis" in result:
        current += 1
        _section(f"═  [{current}/{total}]  스타일 분석")
        _fmt_style(result["style_analysis"])

    if "literary_depth" in result:
        current += 1
        _section(f"═  [{current}/{total}]  문학적 깊이 분석")
        _fmt_depth(result["literary_depth"])

    if "genre_analysis" in result:
        current += 1
        _section(f"═  [{current}/{total}]  장르 분류")
        _fmt_genre(result["genre_analysis"])


def _run_style_analysis(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("2  스타일 분석")
    text = _input_text()
    if not text:
        return

    print("\n  분석 중…")
    result = assistant.analyze_text(
        text, style_analysis=True, depth_analysis=False, genre_analysis=False
    )
    if "style_analysis" in result:
        _fmt_style(result["style_analysis"])


def _run_depth_analysis(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("3  문학적 깊이 분석")
    text = _input_text()
    if not text:
        return

    print("\n  분석 중…")
    result = assistant.analyze_text(
        text, style_analysis=False, depth_analysis=True, genre_analysis=False
    )
    if "literary_depth" in result:
        _fmt_depth(result["literary_depth"])


def _run_genre_classify(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("4  장르 분류")
    text = _input_text()
    if not text:
        return

    print("\n  분류 중…")
    result = assistant.analyze_text(
        text, style_analysis=False, depth_analysis=False, genre_analysis=True
    )
    if "genre_analysis" in result:
        _fmt_genre(result["genre_analysis"])


def _run_genre_guidelines(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("5  장르 가이드라인")

    available_genres = assistant.get_available_genres()
    display_names = [g.replace("_", " ").title() for g in available_genres]
    choice_display = _choose_from_list("장르를 선택하세요:", display_names)
    if choice_display is None:
        return

    idx = display_names.index(choice_display)
    genre = available_genres[idx]

    print(f"\n  '{genre}' 가이드라인을 불러오는 중…")
    result = assistant.get_genre_guidelines(genre)
    _fmt_guidelines(result)


def _run_style_simulation(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("6  작가 스타일 시뮬레이션")

    authors = assistant.get_available_authors()
    display_names = [a.replace("_", " ").title() for a in authors]
    choice_name = _choose_from_list("스타일을 흉내낼 작가를 선택하세요:", display_names)
    if choice_name is None:
        return

    idx = display_names.index(choice_name)
    author = authors[idx]

    profile = StyleAnalyzer.AUTHOR_PROFILES.get(author, {})
    if profile:
        print()
        print(f"  {choice_name}  —  {profile.get('description', '')[:120]}…")
        chars = ", ".join(profile.get("characteristics", []))
        print(f"  특성: {chars}")

    print()
    print("  시뮬레이션에 사용할 참조 텍스트를 입력하세요.")
    text = _input_text()
    if not text:
        return

    print()
    print("  생성할 텍스트 길이를 선택하세요:")
    print("  [1]  짧게  (~150 단어)")
    print("  [2]  보통  (~300 단어)")
    print("  [3]  길게  (~500 단어)")
    print("  [0]  취소")
    print()

    length_map = {"1": 150, "2": 300, "3": 500}
    output_length = 300
    while True:
        try:
            raw = input("  선택: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if raw == "0":
            return
        if raw in length_map:
            output_length = length_map[raw]
            break
        print("  ⚠  1, 2, 3 중 하나를 입력하세요.")

    languages = ["English", "Korean", "Japanese", "Chinese", "Spanish", "French", "German"]
    lang_display = [
        "English",
        "Korean (한국어)",
        "Japanese (日本語)",
        "Chinese (中文)",
        "Spanish (Español)",
        "French (Français)",
        "German (Deutsch)",
    ]
    lang_choice = _choose_from_list("생성 언어를 선택하세요:", lang_display)
    if lang_choice is None:
        return
    lang_idx = lang_display.index(lang_choice)
    language = languages[lang_idx]

    print(f"\n  {choice_name} 스타일로 텍스트를 생성하는 중… ({language})")
    result = assistant.generate_style_simulation(author, text, output_length, language)

    _section(f"✍️  {choice_name} 스타일 시레이션 결과")
    print(_wrap(result, 2))


def _run_plot_suggestions(
    assistant: CreativeWritingAssistant, sm: SettingsManager
) -> None:
    _section("7  플롯 개발 제안")

    story_elements = _input_story_elements()
    if not story_elements:
        return

    print("\n  플롯 아이디어를 생성하는 중…")
    result = assistant.suggest_plot_development(story_elements)
    _fmt_plot(result)


# ══════════════════════════════════════════════════════════════════════════════
# Settings menu  (option 8)
# ══════════════════════════════════════════════════════════════════════════════


def _show_current_settings(sm: SettingsManager) -> None:
    """현재 설정값을 요약해 출력한다."""
    print()
    print("  ┌─ 현재 설정 ────────────────────────────────────────────────────")
    for line in sm.summary_lines():
        print(f"  │  {line}")
    if sm.has_unsaved_changes:
        print("  │")
        print("  │  ⚠  저장되지 않은 변경 사항이 있습니다.")
    print("  └────────────────────────────────────────────────────────────────")


def _settings_change_model(sm: SettingsManager, current_model: str) -> Optional[str]:
    """모델 선택 UI. 선택된 모델 이름을 반환하고 sm에 기록한다."""
    available = MODEL_CONFIG["available_models"]
    all_models: List[Tuple[str, str]] = []
    for provider, models in available.items():
        for m in models:
            all_models.append((provider, m))

    display = [
        f"{m:<35}  ({p}){'  ← 현재' if m == current_model else ''}"
        for p, m in all_models
    ]

    print()
    print(f"  현재 모델: {current_model}")
    choice = _choose_from_list("변경할 모델을 선택하세요:", display)
    if choice is None:
        return None

    idx = display.index(choice)
    new_model = all_models[idx][1]
    if new_model == current_model:
        print("  (현재 모델과 동일합니다.)")
        return None

    sm.set("model", new_model)
    print(f"\n  ✓  모델을 '{new_model}'으로 변경했습니다. (미저장)")
    return new_model


def _settings_model_params(sm: SettingsManager) -> None:
    """생성 파라미터 조정 UI."""
    _section("생성 파라미터 설정")
    print("  Enter 만 누르면 현재 값을 그대로 유지합니다.\n")

    params = [
        (
            "model_params.max_tokens",
            "최대 토큰 수         ",
            50,
            32000,
            int,
            _input_int,
        ),
        (
            "model_params.temperature",
            "Temperature (창의성) ",
            0.0,
            2.0,
            float,
            _input_float,
        ),
        ("model_params.top_p", "Top-p (다양성)       ", 0.0, 1.0, float, _input_float),
        (
            "model_params.frequency_penalty",
            "반복 패널티          ",
            0.0,
            2.0,
            float,
            _input_float,
        ),
        (
            "model_params.presence_penalty",
            "존재 패널티          ",
            0.0,
            2.0,
            float,
            _input_float,
        ),
    ]

    # Collect all changes first; apply atomically only when every field is confirmed.
    # This prevents partial commits when the user cancels mid-way (e.g. Ctrl+C).
    pending: List[Tuple[str, Any, str]] = []  # (key, new_value, label)

    for key, label, lo, hi, cast, fn in params:
        current = cast(
            sm.get(key, DEFAULT_SETTINGS["model_params"].get(key.split(".")[-1]))
        )
        new_val = fn(label, lo, hi, current)
        if new_val is None:
            print("  ⚠  입력 중단 – 변경 사항이 적용되지 않습니다.")
            return
        coerced = cast(new_val)
        if coerced != current:
            pending.append((key, coerced, label.strip()))

    # Apply all at once
    for key, val, label in pending:
        sm.set(key, val)
        print(f"  ✓  {label} → {val}")

    if pending:
        print("\n  ✓  파라미터 업데이트 완료. (미저장)")
    else:
        print("\n  변경된 내용이 없습니다.")


def _settings_ui(sm: SettingsManager) -> None:
    """UI 설정 조정."""
    _section("UI 설정")
    current = sm.get("ui.clear_screen", True)
    print(f"  현재 화면 초기화: {_tick(current)}")
    print()
    print("  [1]  화면 초기화 켜기")
    print("  [2]  화면 초기화 끄기")
    print("  [0]  취소")
    print()

    while True:
        try:
            raw = input("  선택: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if raw == "0":
            return
        if raw == "1":
            sm.set("ui.clear_screen", True)
            print("  ✓  화면 초기화 켜기로 설정했습니다. (미저장)")
            return
        if raw == "2":
            sm.set("ui.clear_screen", False)
            print("  ✓  화면 초기화 끄기로 설정했습니다. (미저장)")
            return
        print("  ⚠  0, 1, 2 중 하나를 입력하세요.")


def _settings_analysis(sm: SettingsManager) -> None:
    """기본 분석 항목(전체 분석에서 사용) 설정."""
    _section("기본 분석 항목 설정")
    flags = {
        "analysis.style": ("스타일 분석", sm.get("analysis.style", True)),
        "analysis.depth": ("문학적 깊이 분석", sm.get("analysis.depth", True)),
        "analysis.genre": ("장르 분류", sm.get("analysis.genre", True)),
    }

    print("  전체 분석 [1]에서 실행할 항목을 선택하세요.\n")
    while True:
        items = list(flags.items())
        for i, (key, (label, val)) in enumerate(items, start=1):
            print(f"  [{i}]  {label:<20}  {_tick(val)}")
        print("  [0]  돌아가기")
        print()

        try:
            raw = input("  토글할 번호 입력: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return

        if raw == "0":
            return
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(items):
                key, (label, val) = items[idx]
                new_val = not val
                flags[key] = (label, new_val)
                sm.set(key, new_val)
                state = "켬" if new_val else "끔"
                print(f"  ✓  {label} → {state}\n")
                continue
        print("  ⚠  올바른 번호를 입력하세요.\n")


def _settings_reset(sm: SettingsManager) -> None:
    """기본값으로 초기화."""
    _section("기본값으로 초기화")
    print("  ⚠  모든 설정이 기본값으로 되돌아갑니다.")
    print()
    try:
        raw = input("  계속하시겠습니까? (y/N): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return

    if raw == "y":
        sm.reset_to_defaults()
        print("  ✓  기본값으로 초기화했습니다. (미저장)")
    else:
        print("  (취소됨)")


def _run_settings(
    sm: SettingsManager,
    assistant: CreativeWritingAssistant,
) -> Tuple[Optional[CreativeWritingAssistant], bool]:
    """
    설정 서브메뉴를 실행한다.

    Returns
    -------
    (new_assistant_or_None, use_clear)
        모델이 변경되어 어시스턴트를 재생성한 경우 새 인스턴스를 반환한다.
        그 외에는 None을 반환한다.
        use_clear 는 현재 화면 초기화 설정값이다.
    """
    _section("8  설정 관리")

    pending_model: Optional[str] = None  # 미적용 모델 변경
    settings_saved: bool = False  # True when sm.save() succeeded

    sub_items = [
        ("1", "AI 모델 변경           │ OpenAI / Anthropic 모델 전환"),
        ("2", "생성 파라미터 조정     │ temperature, max_tokens 등"),
        ("3", "UI 설정               │ 화면 초기화 여부"),
        ("4", "기본 분석 항목        │ 전체 분석에서 실행할 항목 선택"),
        ("5", "기본값으로 초기화     │ 모든 설정을 공장 초기화"),
        ("s", "저장하고 돌아가기"),
        ("0", "저장하지 않고 돌아가기"),
    ]

    while True:
        _show_current_settings(sm)
        if pending_model:
            print(f"\n  ⚠  모델 변경 대기 중: '{pending_model}'  (저장 후 적용)")
        print()
        print("  ┌─ 설정 서브메뉴 ─────────────────────────────────────────────")
        for num, desc in sub_items:
            print(f"  │  [{num}]  {desc}")
        print("  └────────────────────────────────────────────────────────────────")
        print()

        try:
            raw = input("  선택 ▶  ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if raw == "1":
            current = pending_model or assistant.model_name
            new = _settings_change_model(sm, current)
            if new:
                pending_model = new

        elif raw == "2":
            _settings_model_params(sm)

        elif raw == "3":
            _settings_ui(sm)

        elif raw == "4":
            _settings_analysis(sm)

        elif raw == "5":
            _settings_reset(sm)
            pending_model = None  # 초기화 시 모델도 기본값으로

        elif raw == "s":
            try:
                sm.save()
                settings_saved = True
                print(f"\n  ✓  설정을 '{sm.path}'에 저장했습니다.")
            except RuntimeError as exc:
                print(f"\n  ✗  저장 실패: {exc}")
            break

        elif raw == "0":
            if sm.has_unsaved_changes:
                print("\n  ⚠  저장되지 않은 변경 사항이 있습니다.")
                try:
                    confirm = (
                        input("  정말로 저장하지 않고 돌아가시겠습니까? (y/N): ")
                        .strip()
                        .lower()
                    )
                except (EOFError, KeyboardInterrupt):
                    print()
                    confirm = "y"
                if confirm != "y":
                    continue
                # 변경 사항 롤백: 공개 메서드로 파일에서 다시 로드
                sm.reload()
                pending_model = None
            break

        else:
            print("  ⚠  올바른 항목을 선택하세요.")

    # ── 어시스턴트 재생성 결정 ────────────────────────────────────────────
    # • 설정이 저장됐으면 항상 재생성 → temperature/max_tokens 등이 즉시 반영됨
    # • 저장 없이 모델만 바뀐 경우도 재생성 (비정상 경로지만 안전하게 처리)
    new_assistant = None
    if settings_saved:
        target_model = sm.get("model", assistant.model_name)
        print(f"\n  설정을 적용하는 중…  (model={target_model})")
        new_assistant = CreativeWritingAssistant(
            target_model, model_params=sm.get_model_params()
        )
        print("  ✓  설정 적용 완료!")
    elif pending_model and pending_model != assistant.model_name:
        # 저장하지 않고 모델만 변경된 경우 (model rollback은 이미 sm.reload()로 처리됨)
        print(f"\n  '{pending_model}'으로 전환 중… (미저장)")
        new_assistant = CreativeWritingAssistant(
            pending_model, model_params=sm.get_model_params()
        )
        print("  ✓  모델 전환 완료!")

    use_clear = sm.get("ui.clear_screen", True)
    return new_assistant, use_clear


# ══════════════════════════════════════════════════════════════════════════════
# Help
# ══════════════════════════════════════════════════════════════════════════════


def _run_help(sm: SettingsManager) -> None:
    _section("9  도움말")
    help_text = f"""
  ┌─ 기능 안내 ──────────────────────────────────────────────────────────────┐
  │                                                                          │
  │  [1] 전체 분석                                                           │
  │      텍스트를 입력하면 설정에 따라 스타일·깊이·장르를 동시에 분석합니다. │
  │      실행 항목은 [8] 설정 → [4] 기본 분석 항목에서 선택할 수 있습니다.  │
  │                                                                          │
  │  [2] 스타일 분석                                                         │
  │      문장 길이, 어휘 다양성, 복잡도 등 작문 스타일 지표를 측정하고      │
  │      헤밍웨이·크리스티·킹·아시모프와의 유사도를 AI가 비교합니다.        │
  │                                                                          │
  │  [3] 문학적 깊이 분석                                                    │
  │      캐릭터 발전, 주제 탐구, 상징성, 서사 구조, 감정적 깊이를           │
  │      분석하고 강점·약점·개선 권고사항을 제공합니다.                     │
  │                                                                          │
  │  [4] 장르 분류                                                           │
  │      SF·미스터리·심리 스릴러·판타지·문학소설·로맨스 중                  │
  │      텍스트가 속할 가능성이 높은 장르를 감지합니다.                     │
  │                                                                          │
  │  [5] 장르 가이드라인                                                     │
  │      원하는 장르를 선택하면 특성·핵심 요소·집필 팁·AI 심화 조언을       │
  │      상세히 안내합니다.                                                  │
  │                                                                          │
  │  [6] 작가 스타일 시뮬레이션                                              │
  │      참조 텍스트와 원하는 작가를 선택하면 해당 작가 스타일로             │
  │      새로운 텍스트를 AI가 생성합니다. (AI 모델 필수)                    │
  │                                                                          │
  │  [7] 플롯 개발 제안                                                      │
  │      등장인물·배경·테마·갈등 유형을 입력하면 AI와 구조적 알고리즘이     │
  │      플롯 아이디어·구조 추천·갈등 전략을 제안합니다.                    │
  │                                                                          │
  │  [8] 설정 관리                                                           │
  │      AI 모델 전환, temperature·max_tokens 등 파라미터 조정,             │
  │      UI 및 분석 항목을 설정합니다. 변경 후 [s]로 settings.json에 저장.  │
  │                                                                          │
  ├─ 텍스트 입력 팁 ─────────────────────────────────────────────────────────┤
  │  • 긴 텍스트를 붙여넣어도 됩니다 (빈 줄에서 Enter 두 번으로 완료)      │
  │  • [s] + Enter → 내장 샘플 텍스트 자동 사용                            │
  │  • [q] + Enter → 현재 작업을 취소하고 메뉴로 복귀                      │
  │                                                                          │
  ├─ 설정 파일 ──────────────────────────────────────────────────────────────┤
  │  현재 설정 파일: {sm.path:<55} │
  │  직접 편집하거나 메뉴 [8]에서 수정한 뒤 [s]로 저장하세요.              │
  │                                                                          │
  ├─ API 키 설정 ────────────────────────────────────────────────────────────┤
  │  프로젝트 루트에 .env 파일을 만들고 아래 내용을 추가하세요:             │
  │                                                                          │
  │      OPENAI_API_KEY=sk-...                                               │
  │      ANTHROPIC_API_KEY=sk-ant-...                                        │
  │                                                                          │
  │  키 없이도 전통적 분석(오프라인 지표)은 정상 작동합니다.                │
  │                                                                          │
  └──────────────────────────────────────────────────────────────────────────┘
"""
    print(help_text)


# ══════════════════════════════════════════════════════════════════════════════
# Feature handler dispatch table
# ══════════════════════════════════════════════════════════════════════════════

_HANDLERS = {
    "1": _run_full_analysis,
    "2": _run_style_analysis,
    "3": _run_depth_analysis,
    "4": _run_genre_classify,
    "5": _run_genre_guidelines,
    "6": _run_style_simulation,
    "7": _run_plot_suggestions,
}


# ══════════════════════════════════════════════════════════════════════════════
# CLI argument parser
# ══════════════════════════════════════════════════════════════════════════════


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Creative Writing Assistant – Interactive CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            Examples:
              python main.py
              python main.py --model gpt-4
              python main.py --model claude-3-sonnet-20240229
              python main.py --settings /path/to/my_settings.json
              python main.py --no-clear
        """),
    )
    parser.add_argument(
        "--model",
        "-m",
        default=None,
        metavar="MODEL",
        help=(
            "AI model to use for this session. "
            "Overrides the value in settings.json without modifying the file. "
            f"(default from settings: {MODEL_CONFIG['default_model']})"
        ),
    )
    parser.add_argument(
        "--no-clear",
        action="store_true",
        help="Disable terminal clearing between interactions (overrides settings.json).",
    )
    parser.add_argument(
        "--settings",
        default=None,
        metavar="PATH",
        help="Path to a custom settings file (default: settings.json in project root).",
    )
    return parser.parse_args()


# ══════════════════════════════════════════════════════════════════════════════
# Main entry point
# ══════════════════════════════════════════════════════════════════════════════


def main() -> None:
    args = _parse_args()

    # ── 1. 설정 파일 로드 ───────────────────────────────────────────────────
    from src.settings_manager import DEFAULT_SETTINGS_PATH

    settings_path = args.settings or DEFAULT_SETTINGS_PATH
    sm = SettingsManager(settings_path)
    created = sm.create_if_missing()

    if created:
        print(f"\n  ℹ  설정 파일이 없어 기본값으로 생성했습니다: {sm.path}")

    # ── 2. CLI 인수로 설정 오버라이드 (파일은 수정하지 않음) ────────────────
    model_name = args.model or sm.get("model", MODEL_CONFIG["default_model"])
    use_clear = (not args.no_clear) and sm.get("ui.clear_screen", True)

    # ── 3. 어시스턴트 초기화 (설정 파일의 model_params 적용) ───────────────
    print(f"\n  Creative Writing Assistant를 초기화하는 중…  (설정: {sm.path})")
    assistant = CreativeWritingAssistant(model_name, model_params=sm.get_model_params())

    # ── 4. 메인 루프 ─────────────────────────────────────────────────────────
    while True:
        if use_clear:
            _clear()

        _print_banner(assistant, sm)
        _print_menu()

        try:
            choice = input("  번호 선택 ▶  ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  프로그램을 종료합니다. 안녕히 가세요! 👋\n")
            break

        # ── 종료 ─────────────────────────────────────────────────────────────
        if choice == "0":
            if sm.has_unsaved_changes:
                print("\n  ⚠  저장되지 않은 설정 변경 사항이 있습니다.")
                try:
                    ans = input("  저장하고 종료하시겠습니까? (Y/n): ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    ans = "y"
                if ans != "n":
                    try:
                        sm.save()
                        print(f"  ✓  설정 저장 완료: {sm.path}")
                    except RuntimeError as exc:
                        print(f"  ✗  저장 실패: {exc}")
            print("\n  프로그램을 종료합니다. 안녕히 가세요! 👋\n")
            break

        # ── 설정 관리 ─────────────────────────────────────────────────────────
        elif choice == "8":
            new_assistant, use_clear = _run_settings(sm, assistant)
            # CLI --no-clear 플래그가 있으면 설정 파일 값보다 우선
            if args.no_clear:
                use_clear = False
            if new_assistant is not None:
                assistant = new_assistant
            _pause()

        # ── 도움말 ───────────────────────────────────────────────────────────
        elif choice == "9":
            _run_help(sm)
            _pause()

        # ── 기능 핸들러 (1–7) ─────────────────────────────────────────────────
        elif choice in _HANDLERS:
            try:
                _HANDLERS[choice](assistant, sm)
            except KeyboardInterrupt:
                print("\n\n  ⚠  작업이 취소되었습니다.")
            except Exception as exc:  # noqa: BLE001
                print(f"\n  ✗  오류 발생: {exc}")
            _pause()

        # ── 잘못된 입력 ───────────────────────────────────────────────────────
        else:
            print("  ⚠  메뉴에 있는 번호를 입력하세요 (0–9).")
            _pause()


if __name__ == "__main__":
    main()
