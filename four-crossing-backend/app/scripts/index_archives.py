"""Index repository and uploaded archives into the persistent RAG store."""
from __future__ import annotations

from app.services.archive_service import get_archive_catalog
from app.services.rag_service import get_rag_service


def main() -> int:
    catalog = get_archive_catalog()
    rag = get_rag_service()
    indexed = 0
    skipped = 0

    for archive in catalog.list(limit=500):
        content = catalog.read_content(archive.id)
        if not content:
            skipped += 1
            print(f"SKIP {archive.id}: no text layer ({archive.title})")
            continue

        prepared = archive.model_copy(update={"content": content})
        if rag.add_archive(prepared):
            indexed += 1
            print(f"INDEXED {archive.id}: {archive.title}")
        else:
            skipped += 1
            print(f"SKIP {archive.id}: vector store unavailable ({archive.title})")

    stats = rag.get_stats()
    print(f"Done: indexed={indexed}, skipped={skipped}, stats={stats}")
    return 0 if indexed or not skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())
