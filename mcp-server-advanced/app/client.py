import asyncio
import base64
import sys
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SERVER_URL = "http://localhost:8000/mcp"


def encode_pdf(pdf_path: str) -> str:
    """Read a PDF file and return its base64-encoded content."""
    with open(pdf_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


async def ingest(session: ClientSession, pdf_path: str, doc_id: str):
    print(f"\n📄 Ingesting PDF: {pdf_path}")
    pdf_base64 = encode_pdf(pdf_path)

    result = await session.call_tool(
        "ingest_pdf",
        {"pdf_base64": pdf_base64, "doc_id": doc_id},
    )

    response = result.structuredContent
    if response.get("success"):
        print(f"✅ {response['message']}")
    else:
        print(f"❌ Ingestion failed: {response.get('error')}")
        sys.exit(1)


async def ask(session: ClientSession, doc_id: str, question: str):
    print(f"\n❓ Question: {question}")

    result = await session.call_tool(
        "query_pdf",
        {"question": question, "doc_id": doc_id, "top_k": 5},
    )

    response = result.structuredContent
    if response.get("success"):
        print(f"\n🤖 Answer:\n{response['answer']}")
        print(f"\n   [Chunks used: {response['chunks_used']} | Top relevance: {response['top_chunk_relevance']}]")
    else:
        print(f"❌ Query failed: {response.get('error')}")


async def main():
    # --- Config ---
    # Pass PDF path as CLI arg, or hardcode for testing
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else "sample.pdf"
    doc_id = Path(pdf_path).stem  # use filename without extension as doc ID

    async with streamablehttp_client(SERVER_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Step 1: Ingest the PDF
            await ingest(session, pdf_path, doc_id)

            # Step 2: Interactive Q&A loop
            print("\n💬 Ask questions about your PDF (type 'exit' to quit):")
            while True:
                try:
                    question = input("\nYou: ").strip()
                    if not question or question.lower() in ("exit", "quit"):
                        print("Bye!")
                        break
                    await ask(session, doc_id, question)
                except (KeyboardInterrupt, EOFError):
                    print("\nBye!")
                    break


asyncio.run(main())
