"""
Chatbot Blueprint  —  /chat endpoints
======================================
POST   /chat          – Main Q&A  (JSON: {"message": "..."})
GET    /chat/status   – Engine health + backend info
POST   /chat/rebuild  – Force-rebuild the vector index (admin)
"""

import logging
from flask import Blueprint, request, jsonify
from chatbot.rag_engine import get_engine

logger = logging.getLogger(__name__)

chat_bp = Blueprint("chat", __name__, url_prefix="/chat")


# ── POST /chat ─────────────────────────────────────────────────────────────────
@chat_bp.route("", methods=["POST"])
def chat():
    """
    Body (JSON): {"message": "your question here"}
    Returns:
    {
        "answer":  "...",          # markdown string
        "sources": [{"name": "...", "score": 0.92}],
        "query":   "...",
        "backend": "gemini" | "tfidf" | "none"
    }
    """
    data    = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "No message provided."}), 400

    if len(message) > 600:
        return jsonify({"error": "Message too long (max 600 characters)."}), 400

    try:
        engine = get_engine()
        result = engine.answer(message)
        return jsonify(result), 200

    except Exception as exc:
        logger.exception("Chatbot error: %s", exc)
        return jsonify({
            "answer":  (
                "⚠️ An unexpected error occurred. "
                "Please try again in a moment."
            ),
            "sources": [],
            "query":   message,
            "backend": "error",
        }), 500


# ── GET /chat/status ───────────────────────────────────────────────────────────
@chat_bp.route("/status", methods=["GET"])
def status():
    """Returns engine health/metadata — used by the UI status bar."""
    try:
        return jsonify(get_engine().status()), 200
    except Exception as exc:
        logger.error("Status check error: %s", exc)
        return jsonify({"error": str(exc), "ready": False}), 500


# ── POST /chat/rebuild ─────────────────────────────────────────────────────────
@chat_bp.route("/rebuild", methods=["POST"])
def rebuild():
    """Force-rebuilds the vector index. Safe to call anytime."""
    try:
        engine = get_engine()
        count  = engine.build_index(force_rebuild=True)
        return jsonify({
            "status":    "ok",
            "doc_count": count,
            "backend":   engine._backend,
        }), 200
    except Exception as exc:
        logger.exception("Rebuild error: %s", exc)
        return jsonify({"error": str(exc)}), 500
