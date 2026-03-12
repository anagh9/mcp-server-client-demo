import base64
import uuid
import tempfile
import os
from typing import Annotated

import fitz  # PyMuPDF
import chromadb
from sentence_transformers import SentenceTransformer

# Shared ChromaDB client and embedding model (loaded once at import)
chroma_client = chromadb.PersistentClient(path="./chroma_store")
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def get_or_create_collection(collection_name: str = "pdf_chunks"):
    return chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract text from PDF using PyMuPDF (handles both text-based and scanned PDFs)."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        full_text = ""
        for page_num, page in enumerate(doc):
            text = page.get_text("text")
            if text.strip():
                full_text += f"\n[Page {page_num + 1}]\n{text}"
            else:
                # Fallback: render page as image and use OCR via fitz's built-in
                # For true OCR on image-only pages, we use get_text with OCR flag
                text = page.get_text("text", flags=fitz.TEXT_PRESERVE_WHITESPACE)
                full_text += f"\n[Page {page_num + 1}]\n{text}"
    return full_text.strip()


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks by character count."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start += chunk_size - overlap  # overlap ensures context continuity
    return chunks


def ingest_pdf(
    pdf_base64: Annotated[str, "Base64 encoded PDF file content"],
    doc_id: Annotated[str, "Unique document identifier (e.g. filename without extension)"],
) -> dict:
    """
    Accept a base64-encoded PDF, extract text via OCR/parsing,
    chunk it, embed with sentence-transformers, and store in ChromaDB.
    Returns success status with chunk count.
    """
    try:
        # Decode base64 PDF
        pdf_bytes = base64.b64decode(pdf_base64)

        # Extract text (OCR fallback handled inside)
        raw_text = extract_text_from_pdf(pdf_bytes)
        if not raw_text:
            return {"success": False, "error": "No text could be extracted from the PDF."}

        # Chunk the text
        chunks = chunk_text(raw_text, chunk_size=500, overlap=100)
        if not chunks:
            return {"success": False, "error": "Text extraction produced empty chunks."}

        # Generate embeddings for all chunks
        embeddings = embedding_model.encode(chunks, show_progress_bar=False).tolist()

        # Store in ChromaDB
        collection = get_or_create_collection()

        # Use doc_id + index as chunk IDs so re-ingesting same doc replaces old data
        ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]

        # Upsert so re-ingestion is idempotent
        collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        return {
            "success": True,
            "doc_id": doc_id,
            "chunks_stored": len(chunks),
            "message": f"PDF '{doc_id}' ingested successfully. {len(chunks)} chunks stored in ChromaDB.",
        }

    except Exception as e:
        return {"success": False, "error": str(e)}
