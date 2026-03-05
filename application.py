import logging
import threading
from flask import Flask, render_template, request, jsonify

from pipeline.prediction_pipeline import hybrid_recommendation
from chatbot.routes import chat_bp
from chatbot.rag_engine import get_engine

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)

app.register_blueprint(chat_bp)

def _init_rag():
    """Build the ChromaDB index in a background thread so the app starts fast."""
    try:
        engine = get_engine()
        engine.build_index()
        logger.info("RAG index initialised successfully.")
    except Exception as exc:
        logger.warning("RAG index build failed: %s — chatbot will still start.", exc)


threading.Thread(target=_init_rag, daemon=True, name="rag-init").start()


# ── Main recommendation route ─────────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def home():
    recommendations = None
    error = None

    if request.method == "POST":
        try:
            user_id = int(request.form["userID"])
            recommendations = hybrid_recommendation(user_id)
        except ValueError:
            error = "Please enter a valid numeric User ID."
        except Exception as exc:
            logger.error("Recommendation error: %s", exc)
            error = "Could not fetch recommendations. Please try a different User ID."

    return render_template("index.html",
                           recommendations=recommendations,
                           error=error)


# ── Health check ──────────────────────────────────────────────────────────────
@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)