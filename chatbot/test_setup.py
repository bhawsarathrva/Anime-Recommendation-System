"""
chatbot/test_setup.py  —  RAG chatbot diagnostic script.
Run with:  python -m chatbot.test_setup
"""

import os, sys, warnings
warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SECTION = lambda t: print(f"\n{'='*55}\n  {t}\n{'='*55}")

# ── 1. Data paths ────────────────────────────────────────────────────────────
SECTION("1. Data file status")
paths = {
    "synopsis_df.csv"        : "artifacts/processed/synopsis_df.csv",
    "anime_df.csv"           : "artifacts/processed/anime_df.csv",
    "rating_df.csv"          : "artifacts/processed/rating_df.csv",
    "raw anime_with_synopsis": "data/anime_with_synopsis.csv",
    "raw anime.csv"          : "data/anime.csv",
}
for label, p in paths.items():
    full = os.path.join(ROOT, p)
    if os.path.exists(full):
        kb = os.path.getsize(full) // 1024
        print(f"  OK  {label:<28} ({kb:,} KB)")
    else:
        print(f"  --  {label:<28} NOT FOUND")

# ── 2. Import check ───────────────────────────────────────────────────────────
SECTION("2. Import checks")
try:
    import chromadb
    print(f"  OK  chromadb {chromadb.__version__}")
except Exception as e:
    print(f"  !!  chromadb FAILED: {e}")

try:
    import sklearn
    print(f"  OK  scikit-learn {sklearn.__version__}")
except Exception as e:
    print(f"  !!  scikit-learn FAILED: {e}")

try:
    from sentence_transformers import SentenceTransformer  # noqa
    print("  OK  sentence-transformers")
except Exception as e:
    print(f"  ~   sentence-transformers unavailable ({e.__class__.__name__}) — TF-IDF fallback active")

try:
    from chatbot.rag_engine import AnimeRAGEngine, CHROMA_AVAILABLE, ST_AVAILABLE
    print(f"  OK  rag_engine  (CHROMA={CHROMA_AVAILABLE}, ST={ST_AVAILABLE})")
except Exception as e:
    print(f"  !!  rag_engine FAILED: {e}")
    sys.exit(1)

try:
    from chatbot.routes import chat_bp
    print(f"  OK  chatbot.routes  (Blueprint='{chat_bp.name}')")
except Exception as e:
    print(f"  !!  chatbot.routes FAILED: {e}")
    sys.exit(1)

# ── 3. Engine instantiation ───────────────────────────────────────────────────
SECTION("3. RAG engine status")
engine = AnimeRAGEngine()
st = engine.status()
for k, v in st.items():
    print(f"  {k:<22}: {v}")

# ── 4. Build index ────────────────────────────────────────────────────────────
SECTION("4. Building index")
syn_path = os.path.join(ROOT, "artifacts", "processed", "synopsis_df.csv")
if not os.path.exists(syn_path):
    print("  synopsis_df.csv not found — skipping index build.")
    print("  The chatbot will work with rule-based responses until the")
    print("  training pipeline has been run (python -m pipeline.training_pipeline).")
else:
    count = engine.build_index()
    print(f"  Index ready  backend={engine._backend}  docs={count:,}")

# ── 5. Smoke test answers ─────────────────────────────────────────────────────
SECTION("5. Answer smoke tests")
QUERIES = [
    "hello",
    "recommend action anime",
    "tell me about Attack on Titan",
    "best romance anime",
]
for q in QUERIES:
    result = engine.answer(q)
    answer_preview = result["answer"][:120].replace("\n", " ")
    sources_count  = len(result.get("sources", []))
    print(f"\n  Q: {q}")
    print(f"  A: {answer_preview}…")
    print(f"     ({sources_count} source(s))")

SECTION("All checks complete")
print("  The chatbot service is ready.\n")
print("  To start the app:   python application.py")
print("  Or pre-build index: python -m chatbot.build_index\n")
