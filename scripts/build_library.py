"""
One-off migration: move the old 'UG Syllabus 2022-25.pdf' collection into the shared Library.

The old per-session collection held the same syllabus three times (3 x 2748 identical chunks).
This copies ONE copy (embeddings included, no re-embedding) into the `library` collection,
which uses cosine distance like the rest of the app, then drops the old collection.

    python scripts/build_library.py            # dry run: report only
    python scripts/build_library.py --apply    # perform the migration
"""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chromadb  # noqa: E402
from chromadb.config import Settings  # noqa: E402

from backend.config import CHROMA_DIR, LIBRARY_COLLECTION  # noqa: E402

OLD = "user_db9e5390-3d59-4fc7-a9eb-f9d5b933b3c0_documents"
BATCH = 500


def main(apply: bool):
    client = chromadb.PersistentClient(path=str(CHROMA_DIR), settings=Settings(anonymized_telemetry=False))
    names = [c.name for c in client.list_collections()]
    if OLD not in names:
        print(f"{OLD} not found — nothing to migrate.")
        return
    old = client.get_collection(OLD)
    data = old.get(include=["metadatas", "documents", "embeddings"])

    copies = defaultdict(list)
    for i, (cid, meta, doc, emb) in enumerate(zip(data["ids"], data["metadatas"], data["documents"],
                                                   data["embeddings"])):
        copies[meta.get("document_id")].append((meta.get("chunk_index", i), meta, doc, emb))
    ordered = sorted(copies.items(), key=lambda kv: min(m.get("upload_timestamp", 0) for _, m, _, _ in kv[1]))
    keep_id, keep = ordered[0]
    keep.sort(key=lambda r: r[0])
    texts = [r[2] for r in keep]
    redundant = [k for k, rows in ordered[1:] if [r[2] for r in sorted(rows, key=lambda r: r[0])] == texts]

    print(f"{OLD}: {old.count()} chunks in {len(copies)} copies")
    print(f"keep   : {keep_id} ({len(keep)} chunks, {keep[0][1].get('source_file')})")
    print(f"remove : {len(redundant)} identical copies {redundant}")
    if len(redundant) != len(copies) - 1:
        print("Not every extra copy is identical — stopping without changes.")
        return
    if not apply:
        print("Dry run only. Re-run with --apply.")
        return

    if LIBRARY_COLLECTION in names:
        client.delete_collection(LIBRARY_COLLECTION)
    lib = client.create_collection(LIBRARY_COLLECTION, metadata={"hnsw:space": "cosine", "type": "shared_library"})
    for start in range(0, len(keep), BATCH):
        rows = keep[start:start + BATCH]
        lib.add(
            ids=[f"lib-{keep_id[:12]}-{r[0]}" for r in rows],
            documents=[r[2] for r in rows],
            embeddings=[r[3] for r in rows],
            metadatas=[{
                "source_file": r[1].get("source_file", "UG Syllabus 2022-25.pdf"),
                "document_id": keep_id,
                "chunk_index": int(r[0]),
                "page": 0,
                "uploaded_at": "2025-08-23T13:26:40",
                "shared": True,
            } for r in rows],
        )
    assert lib.count() == len(keep), "library copy incomplete — old collection left untouched"
    client.delete_collection(OLD)
    print(f"Library now holds {lib.count()} chunks; removed {OLD}.")


if __name__ == "__main__":
    main("--apply" in sys.argv)
