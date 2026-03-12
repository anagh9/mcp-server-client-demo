from typing import Annotated

import chromadb
from sentence_transformers import SentenceTransformer
from openai import OpenAI
from decouple import config

chroma_client = chromadb.PersistentClient(path="./chroma_store")
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
openai_client = OpenAI(api_key=config("OPENAI_API_KEY"))


def query_pdf(
    question: Annotated[str, "The question to answer based on the ingested PDF content"],
    doc_id: Annotated[str, "The document ID to search within (same as used during ingestion)"],
    top_k: Annotated[int, "Number of top chunks to retrieve for context"] = 5,
) -> dict:
    """
    Find the most relevant chunks from ChromaDB for the given question,
    then use OpenAI to generate a grounded answer based on those chunks.
    """
    try:
        collection = chroma_client.get_or_create_collection(
            name="pdf_chunks",
            metadata={"hnsw:space": "cosine"},
        )

        # Embed the question
        query_embedding = embedding_model.encode(
            [question], show_progress_bar=False).tolist()[0]

        # Query ChromaDB — filter by doc_id so we only search the right document
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"doc_id": doc_id},
            include=["documents", "metadatas", "distances"],
        )

        if not results["documents"] or not results["documents"][0]:
            return {
                "success": False,
                "error": f"No chunks found for doc_id='{doc_id}'. Make sure the PDF was ingested first.",
            }

        # Build context from retrieved chunks
        chunks = results["documents"][0]
        distances = results["distances"][0]

        context_parts = []
        for i, (chunk, distance) in enumerate(zip(chunks, distances)):
            # cosine: lower distance = higher similarity
            relevance = round(1 - distance, 3)
            context_parts.append(
                f"[Chunk {i+1} | relevance={relevance}]\n{chunk}")

        context = "\n\n---\n\n".join(context_parts)

        system_prompt = """You are a helpful assistant that answers questions strictly based on the provided PDF context.
- Only use information present in the context chunks below.
- If the answer is not found in the context, clearly say so.
- Be concise and precise. Cite which chunk the info came from when relevant."""

        user_prompt = f"""Context from PDF (doc_id: {doc_id}):

{context}

---

Question: {question}

Answer based only on the context above:"""

        # OpenAI: system prompt goes inside messages list, not as a separate param
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            max_tokens=1024,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        answer = response.choices[0].message.content
        print(answer)

        return {
            "success": True,
            "question": question,
            "answer": answer,
            "chunks_used": len(chunks),
            "top_chunk_relevance": round(1 - distances[0], 3),
        }

    except Exception as e:
        return {"success": False, "error": str(e)}
