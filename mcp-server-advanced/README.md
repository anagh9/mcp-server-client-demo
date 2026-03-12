# MCP Quickstart — PDF RAG Server

A Model Context Protocol (MCP) server that lets clients:
1. **Ingest a PDF** → extract text (OCR-capable via PyMuPDF) → chunk → embed → store in ChromaDB
2. **Query the PDF** → semantic search → retrieve top chunks → Claude generates a grounded answer

---

## Stack

| Layer | Library |
|---|---|
| MCP transport | `streamable_http` (MCP 1.x) |
| PDF parsing | `PyMuPDF` (fitz) |
| Embeddings | `sentence-transformers` (all-MiniLM-L6-v2) |
| Vector store | `ChromaDB` (persistent, local) |
| LLM | `Claude claude-sonnet-4-20250514` via Anthropic API |

---

## Setup

### Server
```bash
cd server
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key_here
python -m app.main
```

### Client
```bash
cd client
pip install -r requirements.txt

# Pass PDF path as argument
python client.py /path/to/your.pdf
```

---

## Flow

```
Client                          Server
  |                               |
  |-- ingest_pdf(base64, doc_id)->|
  |                          PyMuPDF extracts text
  |                          chunk (500 chars, 100 overlap)
  |                          sentence-transformers embeds
  |                          ChromaDB upsert
  |<-- {success, chunks_stored} --|
  |                               |
  |-- query_pdf(question, doc_id)->|
  |                          embed question
  |                          ChromaDB cosine similarity search (top 5)
  |                          Claude answers from chunks
  |<-- {answer, relevance} -------|
```

---

## Notes

- ChromaDB persists to `./chroma_store` relative to where you run the server
- Re-ingesting the same `doc_id` upserts (replaces) old chunks — idempotent
- `doc_id` is automatically derived from the PDF filename in the client
- Works on both text-based and image-heavy PDFs (PyMuPDF handles both)
