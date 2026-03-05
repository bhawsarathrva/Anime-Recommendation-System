"""
verify_langchain.py
Run: python verify_langchain.py
Checks that all LangChain + Gemini imports work and the engine initialises.
"""
import warnings, os, sys
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASS = lambda msg: print(f"  \u2705  {msg}")
FAIL = lambda msg: print(f"  \u274c  {msg}")
INFO = lambda msg: print(f"  \u2139\ufe0f  {msg}")

print("\n========================================")
print("  LangChain + Gemini Integration Check")
print("========================================\n")

# 1. dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
    PASS("python-dotenv loaded")
except Exception as e:
    FAIL(f"python-dotenv: {e}")

# 2. LangChain core
try:
    import langchain
    PASS(f"langchain {langchain.__version__}")
except Exception as e:
    FAIL(f"langchain: {e}")

# 3. LangChain-Google-GenAI
try:
    from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
    PASS("langchain_google_genai  (ChatGoogleGenerativeAI + Embeddings)")
except Exception as e:
    FAIL(f"langchain_google_genai: {e}")

# 4. LangChain-Chroma
try:
    from langchain_chroma import Chroma
    PASS("langchain_chroma")
except Exception as e:
    FAIL(f"langchain_chroma: {e}")

# 5. chromadb
try:
    import chromadb
    PASS(f"chromadb {chromadb.__version__}")
except Exception as e:
    FAIL(f"chromadb: {e}")

# 6. Our RAG engine
try:
    from chatbot.rag_engine import AnimeRAGEngine, get_engine, GOOGLE_API_KEY
    PASS("chatbot.rag_engine imported")
except Exception as e:
    FAIL(f"chatbot.rag_engine: {e}")
    sys.exit(1)

# 7. API key check
has_key = bool(GOOGLE_API_KEY and GOOGLE_API_KEY != "your_gemini_api_key_here")
if has_key:
    PASS(f"GOOGLE_API_KEY is set (length={len(GOOGLE_API_KEY)})")
else:
    INFO("GOOGLE_API_KEY not set \u2014 TF-IDF fallback will be used")
    INFO("Add it to .env file: GOOGLE_API_KEY=your_key_here")

# 8. Engine instantiation
print("\n--- Engine status (before index build) ---")
engine = get_engine()
st = engine.status()
for k, v in st.items():
    print(f"  {k:<20}: {v}")

# 9. Greeting test (no index needed)
print("\n--- Greeting test ---")
r = engine.answer("hello")
print(f"  Answer preview: {r['answer'][:100]}...")
print(f"  Backend: {r['backend']}")

# 10. Build index
print("\n--- Building index ---")
count = engine.build_index()
print(f"  Backend : {engine._backend}")
print(f"  Docs    : {count:,}")
print(f"  Source  : {engine._data_src}")

if count > 0:
    # 11. Real queries
    print("\n--- Q&A tests ---")
    queries = [
        "recommend action anime",
        "best romance anime",
        "tell me about Naruto",
    ]
    for q in queries:
        r = engine.answer(q)
        preview  = r["answer"][:120].replace("\n", " ")
        nsources = len(r.get("sources", []))
        print(f"\n  Q: {q}")
        print(f"  A: {preview}...")
        print(f"     [{nsources} source(s) | backend={r['backend']}]")

print("\n========================================")
print("  All checks complete!")
print("  Next step: python application.py")
print("========================================\n")
