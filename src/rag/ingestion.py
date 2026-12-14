import json
from pathlib import Path

from pypdf import PdfReader
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from src.database.connection import get_connection
from src.rag.embeddings import embed_documents


def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(path)

        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    if path.suffix.lower() in {".txt", ".md"}:
        return path.read_text(encoding="utf-8")

    raise ValueError(
        f"Unsupported document type: {path.suffix}"
    )


def chunk_document(text: str) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=80
    )

    return [
        chunk for chunk in splitter.split_text(text)
        if chunk.strip()
    ]


def ingest_document(path: Path) -> int:
    text = read_document(path)
    chunks = chunk_document(text)

    if not chunks:
        raise ValueError(f"Empty document: {path}")

    vectors = embed_documents(chunks)

    source = path.name

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                "DELETE FROM document_chunks "
                "WHERE source = %s",
                (source,)
            )

            cur.executemany("""
                INSERT INTO document_chunks
                (
                    source,
                    chunk_number,
                    content,
                    embedding
                )
                VALUES (%s, %s, %s, %s::vector)
            """, [
                (
                    source,
                    i,
                    chunk,
                    json.dumps(vector)
                )
                for i, (chunk, vector)
                in enumerate(zip(chunks, vectors))
            ])

    return len(chunks)


def main():
    total = 0

    for path in sorted(Path("data/policies").iterdir()):
        if path.suffix.lower() not in {
            ".txt", ".md", ".pdf"
        }:
            continue

        count = ingest_document(path)
        total += count

        print(f"{path.name}: {count} chunks")

    print(f"Total indexed chunks: {total}")


if __name__ == "__main__":
    main()
