"""
Creative Writing Assistant – Flask Web Application
===================================================
Run with:
    python web_app.py

Or:
    flask --app web_app run --debug
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from flask import Flask, Response, jsonify, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import MODEL_CONFIG, MODEL_PARAMS
from src.settings_manager import DEFAULT_SETTINGS_PATH, SettingsManager
from src.style_analyzer import StyleAnalyzer
from src.writer_assistant import CreativeWritingAssistant

app = Flask(__name__)


@app.template_filter("nl2br")
def nl2br(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return value.replace("\n", "<br>\n")


# ---------------------------------------------------------------------------
# Lazy assistant initialisation – created on first request so that .env is
# fully loaded before any API keys are read.
# ---------------------------------------------------------------------------
_assistant: Optional[CreativeWritingAssistant] = None
_settings: Optional[SettingsManager] = None


def _get_assistant() -> CreativeWritingAssistant:
    global _assistant
    if _assistant is None:
        model_name = _get_settings().get("model", MODEL_CONFIG["default_model"])
        _assistant = CreativeWritingAssistant(
            model_name, model_params=_get_settings().get_model_params()
        )
    return _assistant


def _get_settings() -> SettingsManager:
    global _settings
    if _settings is None:
        _settings = SettingsManager(DEFAULT_SETTINGS_PATH)
        _settings.create_if_missing()
    return _settings


# ══════════════════════════════════════════════════════════════════════════════
# Page routes
# ══════════════════════════════════════════════════════════════════════════════


@app.route("/")
def index() -> str:
    assistant = _get_assistant()
    settings = _get_settings()
    provider = assistant.model_client.provider if assistant.model_client else "offline"
    status = "online" if assistant.model_client else "offline"

    return render_template(
        "index.html",
        model_name=assistant.model_name,
        provider=provider,
        status=status,
        settings=settings,
    )


@app.route("/analyze", methods=["GET", "POST"])
def analyze() -> str:
    result = None
    error = None
    text = ""
    do_style = True
    do_depth = True
    do_genre = True

    if request.method == "POST":
        text = request.form.get("text", "").strip()
        do_style = "style" in request.form
        do_depth = "depth" in request.form
        do_genre = "genre" in request.form

        if not text:
            error = "Please enter some text to analyze."
        else:
            assistant = _get_assistant()
            result = assistant.analyze_text(
                text,
                style_analysis=do_style,
                depth_analysis=do_depth,
                genre_analysis=do_genre,
            )
            if "error" in result:
                error = result["error"]
                result = None

    return render_template(
        "analyze.html",
        result=result,
        error=error,
        text=text,
        do_style=do_style,
        do_depth=do_depth,
        do_genre=do_genre,
    )


@app.route("/simulate", methods=["GET", "POST"])
def simulate() -> str:
    result = None
    error = None
    sample_text = ""
    selected_author = ""
    output_length = 300
    language = "English"

    assistant = _get_assistant()
    authors = assistant.get_available_authors()
    author_profiles = StyleAnalyzer.AUTHOR_PROFILES

    if request.method == "POST":
        sample_text = request.form.get("sample_text", "").strip()
        selected_author = request.form.get("author", "")
        output_length = int(request.form.get("output_length", 300))
        language = request.form.get("language", "English")

        print(f"[DEBUG] sample_text len={len(sample_text)} author={selected_author} form_keys={list(request.form.keys())}")

        if not sample_text:
            error = "Please enter reference text."
        elif not selected_author:
            error = "Please select an author."
        else:
            result = assistant.generate_style_simulation(
                selected_author, sample_text, output_length, language
            )
            if result.startswith("Error") or result.startswith("Offline"):
                error = result
                result = None

    return render_template(
        "simulate.html",
        result=result,
        error=error,
        sample_text=sample_text,
        selected_author=selected_author,
        output_length=output_length,
        language=language,
        authors=authors,
        author_profiles=author_profiles,
    )


@app.route("/novel", methods=["GET", "POST"])
def novel() -> str:
    result = None
    error = None
    background = ""
    selected_author = ""
    num_chapters = 5
    chapter_length = 800
    language = "English"

    assistant = _get_assistant()
    authors = assistant.get_available_authors()
    author_profiles = StyleAnalyzer.AUTHOR_PROFILES

    if request.method == "POST":
        background = request.form.get("background", "").strip()
        selected_author = request.form.get("author", "")
        num_chapters = int(request.form.get("num_chapters", 5))
        chapter_length = int(request.form.get("chapter_length", 800))
        language = request.form.get("language", "English")

        print(f"[DEBUG NOVEL] background len={len(background)} author={selected_author} form_keys={list(request.form.keys())}")

        if not background:
            error = "Please enter a background / premise."
        elif not selected_author:
            error = "Please select an author."
        else:
            result = assistant.generate_novel(
                selected_author, background, num_chapters, chapter_length, language
            )
            if "error" in result:
                error = result["error"]
                result = None

    return render_template(
        "novel.html",
        result=result,
        error=error,
        background=background,
        selected_author=selected_author,
        num_chapters=num_chapters,
        chapter_length=chapter_length,
        language=language,
        authors=authors,
        author_profiles=author_profiles,
    )


@app.route("/plot", methods=["GET", "POST"])
def plot() -> str:
    result = None
    error = None
    characters = ""
    setting = ""
    theme = ""
    conflict = ""

    if request.method == "POST":
        characters = request.form.get("characters", "").strip()
        setting = request.form.get("setting", "").strip()
        theme = request.form.get("theme", "").strip()
        conflict = request.form.get("conflict", "").strip()

        elements: Dict[str, Any] = {}
        if characters:
            elements["characters"] = [
                c.strip() for c in characters.split(",") if c.strip()
            ]
        if setting:
            elements["setting"] = [s.strip() for s in setting.split(",") if s.strip()]
        if theme:
            elements["theme"] = [t.strip() for t in theme.split(",") if t.strip()]
        if conflict:
            elements["conflict"] = [
                c.strip() for c in conflict.split(",") if c.strip()
            ]

        if not elements:
            error = "Please enter at least one story element."
        else:
            assistant = _get_assistant()
            result = assistant.suggest_plot_development(elements)
            if "error" in result:
                error = result["error"]
                result = None

    return render_template(
        "plot.html",
        result=result,
        error=error,
        characters=characters,
        setting=setting,
        theme=theme,
        conflict=conflict,
    )


@app.route("/guidelines", methods=["GET", "POST"])
def guidelines() -> str:
    result = None
    error = None
    selected_genre = ""

    assistant = _get_assistant()
    genres = assistant.get_available_genres()
    genre_data = assistant.genre_engine.GENRES

    if request.method == "POST":
        selected_genre = request.form.get("genre", "")
        if not selected_genre:
            error = "Please select a genre."
        else:
            result = assistant.get_genre_guidelines(selected_genre)
            if "error" in result:
                error = result["error"]
                result = None

    return render_template(
        "guidelines.html",
        result=result,
        error=error,
        selected_genre=selected_genre,
        genres=genres,
        genre_data=genre_data,
    )


@app.route("/settings", methods=["GET", "POST"])
def settings_page() -> str:
    sm = _get_settings()
    message = None
    message_type = "success"

    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "update_model":
            new_model = request.form.get("model", "")
            if new_model:
                sm.set("model", new_model)
                message = f"Model changed to '{new_model}'."

        elif action == "update_params":
            try:
                sm.set(
                    "model_params.max_tokens",
                    int(request.form.get("max_tokens", 1000)),
                )
                sm.set(
                    "model_params.temperature",
                    float(request.form.get("temperature", 0.7)),
                )
                sm.set(
                    "model_params.top_p",
                    float(request.form.get("top_p", 1.0)),
                )
                message = "Generation parameters updated."
            except (ValueError, TypeError) as exc:
                message = f"Parameter error: {exc}"
                message_type = "error"

        elif action == "update_ui":
            clear_screen = request.form.get("clear_screen") == "on"
            sm.set("ui.clear_screen", clear_screen)
            message = "UI settings updated."

        elif action == "update_analysis":
            sm.set("analysis.style", "analysis_style" in request.form)
            sm.set("analysis.depth", "analysis_depth" in request.form)
            sm.set("analysis.genre", "analysis_genre" in request.form)
            message = "Analysis options updated."

        elif action == "save":
            try:
                sm.save()
                global _assistant
                _assistant = None
                message = "Settings saved and applied."
            except RuntimeError as exc:
                message = f"Save failed: {exc}"
                message_type = "error"

        elif action == "reset":
            sm.reset_to_defaults()
            _assistant = None
            message = "Settings reset to defaults."

    available_models = MODEL_CONFIG["available_models"]
    provider_labels = MODEL_CONFIG["provider_labels"]

    return render_template(
        "settings.html",
        sm=sm,
        message=message,
        message_type=message_type,
        available_models=available_models,
        provider_labels=provider_labels,
    )


@app.route("/library")
def library() -> str:
    outputs = _load_outputs()
    return render_template("library.html", outputs=outputs)


# ══════════════════════════════════════════════════════════════════════════════
# REST API endpoints
# ══════════════════════════════════════════════════════════════════════════════


@app.route("/api/analyze", methods=["POST"])
def api_analyze() -> Any:
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    if not text:
        return jsonify({"error": "No text provided."}), 400

    assistant = _get_assistant()
    result = assistant.analyze_text(
        text,
        style_analysis=data.get("style_analysis", True),
        depth_analysis=data.get("depth_analysis", True),
        genre_analysis=data.get("genre_analysis", True),
    )
    return jsonify(result)


@app.route("/api/simulate-style", methods=["POST"])
def api_simulate_style() -> Any:
    data = request.get_json(silent=True) or {}
    author = data.get("author_name", "")
    sample = data.get("sample_text", "")
    length = data.get("output_length", 500)
    lang = data.get("language", "English")

    if not author or not sample:
        return jsonify({"error": "author_name and sample_text required."}), 400

    assistant = _get_assistant()
    result = assistant.generate_style_simulation(author, sample, length, lang)
    return jsonify({"text": result})


@app.route("/api/generate-novel", methods=["POST"])
def api_generate_novel() -> Any:
    data = request.get_json(silent=True) or {}
    author = data.get("author_name", "")
    bg = data.get("background", "")
    chapters = data.get("num_chapters", 5)
    ch_len = data.get("chapter_length", 800)
    lang = data.get("language", "English")

    if not author or not bg:
        return jsonify({"error": "author_name and background required."}), 400

    assistant = _get_assistant()
    result = assistant.generate_novel(author, bg, chapters, ch_len, lang)
    return jsonify(result)


@app.route("/api/generate-novel-stream", methods=["POST"])
def api_generate_novel_stream() -> Response:
    data = request.get_json(silent=True) or {}
    author = data.get("author_name", "")
    bg = data.get("background", "")
    chapters = data.get("num_chapters", 5)
    ch_len = data.get("chapter_length", 800)
    lang = data.get("language", "English")

    if not author or not bg:
        return Response(
            f"data: {json.dumps({'type': 'error', 'message': 'author_name and background required.', 'progress': 0})}\n\n",
            mimetype="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    assistant = _get_assistant()

    def event_stream():
        for event in assistant.novel_generator.generate_novel_stream(
            author, bg, chapters, ch_len, lang
        ):
            yield f"data: {event}\n\n"
            yield ":\n\n"

    return Response(
        event_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


OUTPUTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)


def _save_output(output_type: str, data: Dict[str, Any]) -> str:
    output_id = str(uuid.uuid4())[:8]
    record = {
        "id": output_id,
        "type": output_type,
        "created_at": datetime.now().isoformat(),
        "data": data,
    }
    path = os.path.join(OUTPUTS_DIR, f"{output_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return output_id


def _load_outputs() -> list:
    outputs = []
    if not os.path.isdir(OUTPUTS_DIR):
        return outputs
    for fname in sorted(os.listdir(OUTPUTS_DIR), reverse=True):
        if fname.endswith(".json"):
            path = os.path.join(OUTPUTS_DIR, fname)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    outputs.append(json.load(f))
            except (json.JSONDecodeError, IOError):
                pass
    return outputs


@app.route("/api/save-novel", methods=["POST"])
def api_save_novel() -> Any:
    data = request.get_json(silent=True) or {}
    if not data.get("title") or not data.get("chapters"):
        return jsonify({"error": "Novel data required."}), 400
    output_id = _save_output("novel", data)
    return jsonify({"id": output_id, "status": "saved"})


@app.route("/api/save-simulation", methods=["POST"])
def api_save_simulation() -> Any:
    data = request.get_json(silent=True) or {}
    if not data.get("author") or not data.get("result"):
        return jsonify({"error": "Simulation data required."}), 400
    output_id = _save_output("simulation", data)
    return jsonify({"id": output_id, "status": "saved"})


@app.route("/api/outputs", methods=["GET"])
def api_outputs() -> Any:
    return jsonify({"outputs": _load_outputs()})


@app.route("/api/outputs/<output_id>", methods=["GET"])
def api_output_get(output_id: str) -> Any:
    path = os.path.join(OUTPUTS_DIR, f"{output_id}.json")
    if not os.path.isfile(path):
        return jsonify({"error": "Output not found."}), 404
    with open(path, "r", encoding="utf-8") as f:
        return jsonify(json.load(f))


@app.route("/api/outputs/<output_id>", methods=["DELETE"])
def api_output_delete(output_id: str) -> Any:
    path = os.path.join(OUTPUTS_DIR, f"{output_id}.json")
    if not os.path.isfile(path):
        return jsonify({"error": "Output not found."}), 404
    os.remove(path)
    return jsonify({"status": "deleted"})


@app.route("/api/outputs/<output_id>/download", methods=["GET"])
def api_output_download(output_id: str) -> Any:
    path = os.path.join(OUTPUTS_DIR, f"{output_id}.json")
    if not os.path.isfile(path):
        return jsonify({"error": "Output not found."}), 404
    with open(path, "r", encoding="utf-8") as f:
        record = json.load(f)
    fmt = request.args.get("format", "txt")
    data = record.get("data", {})

    if record["type"] == "novel":
        content = ""
        title = data.get("title", "Untitled")
        author = data.get("author", "")
        chapters = data.get("chapters", [])
        if fmt == "md":
            content += f"# {title}\n\n*by {author}*\n\n---\n\n"
            content += "## Table of Contents\n\n"
            for ch in chapters:
                content += f"- [Chapter {ch['chapter_num']}: {ch['title']}](#chapter-{ch['chapter_num']})\n"
            content += "\n---\n\n"
            for ch in chapters:
                content += f"## Chapter {ch['chapter_num']}: {ch['title']}\n\n{ch['content']}\n\n---\n\n"
        else:
            content += f"{title}\nby {author}\n{'=' * 60}\n\n"
            for ch in chapters:
                content += f"Chapter {ch['chapter_num']}: {ch['title']}\n{'-' * 40}\n\n{ch['content']}\n\n"
    elif record["type"] == "simulation":
        author_name = data.get("author", "").replace("_", " ").title()
        result_text = data.get("result", "")
        if fmt == "md":
            content = f"# Style Simulation – {author_name}\n\n{result_text}\n"
        else:
            content = f"Style Simulation – {author_name}\n{'=' * 60}\n\n{result_text}\n"

    safe_title = title if record["type"] == "novel" else data.get("author", "output")
    safe_title = "".join(c for c in safe_title if c.isalnum() or c in (" ", "_", "-")).strip()
    ext = "md" if fmt == "md" else "txt"
    return Response(
        content,
        mimetype="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={safe_title}.{ext}"},
    )


@app.route("/api/plot-suggest", methods=["POST"])
def api_plot_suggest() -> Any:
    data = request.get_json(silent=True) or {}
    elements = data.get("story_elements", {})
    if not elements:
        return jsonify({"error": "story_elements required."}), 400

    assistant = _get_assistant()
    result = assistant.suggest_plot_development(elements)
    return jsonify(result)


@app.route("/api/genre-guidelines", methods=["POST"])
def api_genre_guidelines() -> Any:
    data = request.get_json(silent=True) or {}
    genre = data.get("genre", "")
    if not genre:
        return jsonify({"error": "genre required."}), 400

    assistant = _get_assistant()
    result = assistant.get_genre_guidelines(genre)
    return jsonify(result)


@app.route("/api/models", methods=["GET"])
def api_models() -> Any:
    assistant = _get_assistant()
    return jsonify(
        {
            "current_model": assistant.model_name,
            "provider": (
                assistant.model_client.provider if assistant.model_client else "none"
            ),
            "available_models": MODEL_CONFIG["available_models"],
            "provider_labels": MODEL_CONFIG["provider_labels"],
        }
    )


@app.route("/api/authors", methods=["GET"])
def api_authors() -> Any:
    assistant = _get_assistant()
    authors = assistant.get_available_authors()
    profiles = {
        k: {"description": v.get("description", ""), "characteristics": v.get("characteristics", [])}
        for k, v in StyleAnalyzer.AUTHOR_PROFILES.items()
    }
    return jsonify({"authors": authors, "profiles": profiles})


@app.route("/api/genres", methods=["GET"])
def api_genres() -> Any:
    assistant = _get_assistant()
    genres = assistant.get_available_genres()
    return jsonify({"genres": genres})


@app.route("/api/settings", methods=["GET"])
def api_settings_get() -> Any:
    sm = _get_settings()
    return jsonify(sm.all())


@app.route("/api/settings", methods=["PUT"])
def api_settings_update() -> Any:
    data = request.get_json(silent=True) or {}
    sm = _get_settings()
    for key, value in data.items():
        sm.set(key, value)
    return jsonify(sm.all())


@app.route("/api/settings/save", methods=["POST"])
def api_settings_save() -> Any:
    sm = _get_settings()
    try:
        sm.save()
        global _assistant
        _assistant = None
        return jsonify({"status": "saved"})
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500


if __name__ == "__main__":
    print("  Creative Writing Assistant – Web Server")
    print("  http://127.0.0.1:5000")
    print()
    app.run(debug=True, host="127.0.0.1", port=5000, threaded=True)
