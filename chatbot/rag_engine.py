# use pinecone vector DB for storing the chunks of the data
from __future__ import annotations
import os
import logging
import threading
from typing import Any, Dict, List, Optional
import pandas as pd
import numpy as np
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from pinecone import Pinecone, ServerlessSpec

from flashrank import Ranker, RerankRequest

load_dotenv()

logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "anime-recommendation")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

UNIFIED_DATA_CSV = os.path.join("artifacts", "processed", "unified_rag_data.csv")

class AnimeRAGEngine:
    def __init__(self):
        self._lock = threading.Lock()
        self._ready = False
        self.vectorstore = None
        self.bm25_retriever = None
        self.ensemble_retriever = None
        self.reranker = None
        self.llm = None
        self.embeddings = None
        
        self._init_components()

    def _init_components(self):
        """Initialize LLM and Embedding models."""
        try:
            if "text-embedding" in EMBEDDING_MODEL:
                self.embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
            else:
                self.embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
            if "gpt-4" in LLM_MODEL or "gpt-3.5" in LLM_MODEL:
                self.llm = ChatOpenAI(model=LLM_MODEL, temperature=0.1)
            else:
                self.llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.1)
            self.reranker = Ranker(model_name="ms-marco-TinyBERT-L-2-v2", cache_dir="/tmp")
            
            logger.info(f"Initialized LLM: {LLM_MODEL} and Embeddings: {EMBEDDING_MODEL}")
        except Exception as e:
            logger.error(f"Error initializing RAG components: {e}")

    def build_index(self, force_rebuild: bool = False):
        """Build/Load Pinecone index and BM25 retriever."""
        with self._lock:
            if not os.path.exists(UNIFIED_DATA_CSV):
                logger.error(f"Data file not found: {UNIFIED_DATA_CSV}. Run data pipeline first.")
                return 0

            df = pd.read_csv(UNIFIED_DATA_CSV).fillna("")
            initial_docs = [
                Document(
                    page_content=row["synopsis"],
                    metadata={
                        "name": row["name"],
                        "source": row["source"],
                        "link": row["link"]
                    }
                )
                for _, row in df.iterrows()
            ]

            # ── Chunking ────────────────────────────────────────────────────────
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000, 
                chunk_overlap=100
            )
            docs = text_splitter.split_documents(initial_docs)

            # 1. Pinecone Vector Store
            pc = Pinecone(api_key=PINECONE_API_KEY)
            
            if PINECONE_INDEX_NAME not in pc.list_indexes().names():
                logger.info(f"Creating Pinecone index: {PINECONE_INDEX_NAME}")
                pc.create_index(
                    name=PINECONE_INDEX_NAME,
                    dimension=1536 if "openai" in str(type(self.embeddings)).lower() else 768,
                    metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region="us-east-1")
                )

            self.vectorstore = PineconeVectorStore.from_documents(
                docs, self.embeddings, index_name=PINECONE_INDEX_NAME
            )

            # 2. BM25 Retriever
            self.bm25_retriever = BM25Retriever.from_documents(docs)
            self.bm25_retriever.k = 10

            # 3. Ensemble Retriever
            self.ensemble_retriever = EnsembleRetriever(
                retrievers=[self.bm25_retriever, self.vectorstore.as_retriever(search_kwargs={"k": 10})],
                weights=[0.4, 0.6]
            )

            self._ready = True
            logger.info(f"RAG Index built successfully with {len(docs)} documents.")
            return len(docs)

    def _rerank(self, query: str, docs: List[Document]) -> List[Document]:
        """Rerank retrieved documents using FlashRank."""
        if not self.reranker or not docs:
            return docs
        
        passages = [
            {"id": i, "text": doc.page_content, "meta": doc.metadata}
            for i, doc in enumerate(docs)
        ]
        
        rerank_request = RerankRequest(query=query, passages=passages)
        results = self.reranker.rerank(rerank_request)
        
        reranked_docs = [
            Document(page_content=r["text"], metadata=r["meta"])
            for r in results
        ]
        return reranked_docs

    def answer(self, query: str) -> Dict[str, Any]:
        if not self._ready:
            self.build_index()

        # 1. Retrieve
        initial_docs = self.ensemble_retriever.get_relevant_documents(query)
        
        # 2. Rerank
        final_docs = self._rerank(query, initial_docs)[:5] # Top 5 after reranking
        
        # 3. Prepare Context with Citations
        context_parts = []
        sources = []
        for i, doc in enumerate(final_docs, 1):
            name = doc.metadata.get("name", "Unknown")
            source_info = f"[{i}] {name} (Source: {doc.metadata.get('source')})"
            context_parts.append(f"{source_info}\nSynopsis: {doc.page_content}")
            sources.append({
                "id": i,
                "name": name,
                "link": doc.metadata.get("link"),
                "source": doc.metadata.get("source")
            })

        context_str = "\n\n".join(context_parts)

        # 4. Generate Answer
        system_prompt = (
            "You are an Anime Expert Assistant. Use the provided context to answer the user's question. "
            "IMPORTANT: You MUST cite your sources using the format [1], [2], etc., corresponding to the context items. "
            "If the information is not in the context, say you don't know based on the available data. "
            "Be conversational and helpful.\n\n"
            "CONTEXT:\n{context}"
        )
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{question}")
        ])

        chain = prompt | self.llm | StrOutputParser()
        answer_text = chain.invoke({"context": context_str, "question": query})

        return {
            "answer": answer_text,
            "sources": sources,
            "query": query,
            "backend": f"Pinecone + Hybrid + {LLM_MODEL}"
        }

    def status(self) -> Dict[str, Any]:
        return {
            "ready": self._ready,
            "llm": LLM_MODEL,
            "vector_store": "Pinecone",
            "hybrid_search": True,
            "reranker": "FlashRank"
        }

# Singleton accessor
_engine = None
def get_engine():
    global _engine
    if _engine is None:
        _engine = AnimeRAGEngine()
    return _engine
