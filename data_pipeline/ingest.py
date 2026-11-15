
"""
Idempotent CLI Corpus Ingestion Pipeline (D2, L1).

Usage:
python -m data_pipeline.ingest --corpus-dir ./corpus/raw --db-dir ./chroma_db
"""

import os
import argparse
import json
import hashlib
import time

from datetime import datetime, timezone

import chromadb

from data_pipeline.embeddings import LocalEmbeddingFunction
from data_pipeline.table_extractor import extract_pdf_content


def get_file_hash(filepath: str) -> str:

    hasher = hashlib.sha256()

    with open(filepath, "rb") as f:

        while chunk := f.read(8192):
            hasher.update(chunk)

    return hasher.hexdigest()


def ingest_corpus(
    corpus_dir: str,
    db_dir: str,
    collection_name: str = "bangalore_byelaws"
):

    start_time = time.time()

    if not os.path.isdir(corpus_dir):
        raise FileNotFoundError(f"Corpus directory not found: {corpus_dir}")

    pdf_files = sorted(
        f for f in os.listdir(corpus_dir)
        if f.lower().endswith(".pdf")
    )

    if not pdf_files:
        print(f"[WARN] No PDF documents found in {corpus_dir}")
        return

    os.makedirs(db_dir, exist_ok=True)

    client = chromadb.PersistentClient(path=db_dir)

    embedder = LocalEmbeddingFunction()

    # Rebuild the collection only after confirming PDFs exist
    try:
        client.delete_collection(name=collection_name)
    except Exception:
        pass

    collection = client.create_collection(name=collection_name)

    total_chunks = 0

    manifest = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "files_indexed": []
    }

    for pdf_file in pdf_files:

        pdf_path = os.path.join(corpus_dir, pdf_file)

        f_hash = get_file_hash(pdf_path)

        print(f"[INFO] Processing {pdf_file} (SHA256: {f_hash[:8]})...")

        extracted_chunks = extract_pdf_content(pdf_path, pdf_file)

        if not extracted_chunks:
            print(f"[WARN] No extractable content in {pdf_file}")
            continue

        ids = [
            f"{pdf_file}_{idx}"
            for idx in range(len(extracted_chunks))
        ]

        documents = [
            c["text"] for c in extracted_chunks
        ]

        metadatas = [
            c["metadata"] for c in extracted_chunks
        ]

        embeddings = embedder.embed_documents(documents)

        # Batch write into ChromaDB
        collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )

        total_chunks += len(extracted_chunks)

        manifest["files_indexed"].append({
            "filename": pdf_file,
            "sha256": f_hash,
            "chunk_count": len(extracted_chunks)
        })

    duration = max(time.time() - start_time, 0.001)

    manifest["total_chunks"] = total_chunks

    manifest["throughput_chunks_per_sec"] = round(
        total_chunks / duration, 2
    )

    # Save freshness manifest in corpus/
    manifest_path = os.path.join(
        os.path.dirname(corpus_dir),
        "metadata.json"
    )

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(
        f"[SUCCESS] Ingested {total_chunks} chunks in {duration:.2f}s "
        f"({manifest['throughput_chunks_per_sec']} chunks/sec)."
    )

    print(f"[INFO] Freshness manifest saved to {manifest_path}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Ingest bye-law PDFs into ChromaDB."
    )

    parser.add_argument(
        "--corpus-dir",
        default="./corpus/raw",
        help="Path to PDF directory"
    )

    parser.add_argument(
        "--db-dir",
        default="./chroma_db",
        help="Chroma persistence folder"
    )

    args = parser.parse_args()

    ingest_corpus(args.corpus_dir, args.db_dir)
