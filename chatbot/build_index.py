import argparse
import logging
import sys
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

from chatbot.rag_engine import AnimeRAGEngine

def main():
    parser = argparse.ArgumentParser(description="Build the anime RAG index.")
    parser.add_argument(
        "--rebuild", action="store_true",
        help="Force a full rebuild even if the index already exists."
    )
    args = parser.parse_args()

    engine = AnimeRAGEngine()
    
    print("🚀 Initializing RAG components and building index (Pinecone + BM25)...")
    count = engine.build_index(force_rebuild=args.rebuild)
    
    if count > 0:
        print(f"\n✅  Index ready — {count} documents processed.\n")
        
        print("Running a quick smoke test …")
        query = "recommend me a good action anime with a dark theme"
        result = engine.answer(query)
        
        print(f"\n❓ Query: {query}")
        print("\n🤖  AniBot Response:")
        print(result["answer"])
        print(f"\n📚  Sources ({len(result['sources'])}):")
        for s in result["sources"][:3]:
            print(f"    • [{s['id']}] {s['name']} (Source: {s['source']})")
    else:
        print("\n❌  No documents were indexed. Please check your data pipeline and API keys.")

if __name__ == "__main__":
    main()
