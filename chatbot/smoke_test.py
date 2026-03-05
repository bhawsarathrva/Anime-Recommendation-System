"""Quick smoke-test: build Pinecone/BM25 index and answer queries."""
import warnings, os, sys
import logging
warnings.filterwarnings("ignore")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from chatbot.rag_engine import get_engine

logging.basicConfig(level=logging.INFO)

def main():
    engine = get_engine()
    
    print("🚀 Initializing index...")
    count = engine.build_index()
    
    status = engine.status()
    print(f"\nBackend : {status.get('llm')}")
    print(f"Store   : {status.get('vector_store')}")
    print(f"Docs    : {count:,}")
    
    queries = [
        "recommend action anime",
        "tell me about Attack on Titan",
        "best romance anime with dark theme",
    ]
    
    for q in queries:
        print(f"\n  Q: {q}")
        try:
            r = engine.answer(q)
            preview = r["answer"].replace("\n", " ")[:150]
            nsources = len(r.get("sources", []))
            print(f"  A: {preview}...")
            print(f"     [{nsources} source(s)]")
            if nsources > 0:
                print(f"     Top Source: {r['sources'][0]['name']}")
        except Exception as e:
            print(f"  Error: {e}")

    print("\n=== Smoke test completed ===\n")

if __name__ == "__main__":
    main()

