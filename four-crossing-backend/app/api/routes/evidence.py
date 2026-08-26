"""Archive evidence API routes."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import uuid

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.config import get_settings
from app.core.exceptions import (
    ArchiveNotFoundError,
    KGException,
    raise_http_exception,
)
from app.core.security import require_admin_api_key
from app.models.evidence import (
    Archive,
    ArchiveStatus,
    EvidenceWithSource,
    SearchQuery,
    SearchResult,
    SourceType,
)
from app.services.archive_service import (
    ArchiveCatalogService,
    get_archive_catalog,
)
from app.services.rag_service import RAGService, get_rag_service
from app.services.document_text_service import extract_document_text

router = APIRouter(prefix="/api/evidence", tags=["档案证据"])


def _public_archive(archive: Archive) -> Archive:
    """Hide local paths and expose the stable API content URL."""
    return archive.model_copy(
        update={
            "file_path": (
                f"/api/evidence/archive/{archive.id}/content"
                if archive.file_path
                else None
            )
        }
    )


@router.post("/search", response_model=list[SearchResult])
async def search_archives(
    query: SearchQuery,
    rag_service: RAGService = Depends(get_rag_service),
):
    try:
        return rag_service.search(query)
    except KGException as exc:
        raise raise_http_exception(exc)


@router.post(
    "/archive",
    response_model=Archive,
    dependencies=[Depends(require_admin_api_key)],
)
async def create_archive(
    archive: Archive,
    catalog: ArchiveCatalogService = Depends(get_archive_catalog),
):
    archive.id = archive.id or str(uuid.uuid4())
    archive.status = ArchiveStatus.PENDING
    archive.created_at = datetime.now(timezone.utc)
    return _public_archive(catalog.save_upload(archive))


@router.post(
    "/archive/upload",
    response_model=Archive,
    dependencies=[Depends(require_admin_api_key)],
)
async def upload_archive(
    title: str = Query(..., min_length=1, max_length=200),
    source: str = Query(..., min_length=1, max_length=200),
    source_type: SourceType = Query(SourceType.ARCHIVE),
    file: UploadFile = File(...),
    rag_service: RAGService = Depends(get_rag_service),
    catalog: ArchiveCatalogService = Depends(get_archive_catalog),
):
    settings = get_settings()
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in catalog.allowed_extensions:
        raise HTTPException(
            status_code=415,
            detail=f"不支持的文件类型；允许：{', '.join(sorted(catalog.allowed_extensions))}",
        )

    archive_id = str(uuid.uuid4())
    settings.archives_path.mkdir(parents=True, exist_ok=True)
    file_path = (settings.archives_path / f"{archive_id}{suffix}").resolve()
    maximum = settings.max_upload_size_mb * 1024 * 1024
    total = 0

    try:
        async with aiofiles.open(file_path, "wb") as output:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > maximum:
                    raise HTTPException(
                        status_code=413,
                        detail=f"文件超过 {settings.max_upload_size_mb}MB 限制",
                    )
                await output.write(chunk)
    except Exception:
        file_path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    content = None
    if suffix in catalog.allowed_extensions:
        content = extract_document_text(file_path)

    archive = Archive(
        id=archive_id,
        title=title,
        source=source,
        source_type=source_type,
        file_path=str(file_path),
        content=content,
        summary=f"用户上传的 {suffix[1:].upper()} 档案",
        status=ArchiveStatus.PROCESSING,
        created_at=datetime.now(timezone.utc),
        metadata={
            "grade": (
                "A"
                if source_type.value
                in {SourceType.ARCHIVE.value, SourceType.TELEGRAM.value}
                else "E"
            ),
            "category": source,
            "category_value": "research",
            "size_bytes": total,
        },
    )

    try:
        indexed = rag_service.add_archive(archive)
        if indexed:
            archive.status = ArchiveStatus.PROCESSED
            archive.processed_at = datetime.now(timezone.utc)
        else:
            archive.status = ArchiveStatus.ERROR
            archive.metadata["index_error"] = "文档没有可检索文本，可能是扫描件 PDF"
    except Exception as exc:
        archive.status = ArchiveStatus.ERROR
        archive.metadata["index_error"] = str(exc)

    stored_archive = archive
    if suffix in {".pdf", ".docx"}:
        stored_archive = archive.model_copy(update={"content": None})
    catalog.save_upload(stored_archive)
    return _public_archive(stored_archive)


@router.get("/archive/{archive_id}", response_model=Archive)
async def get_archive(
    archive_id: str,
    catalog: ArchiveCatalogService = Depends(get_archive_catalog),
):
    archive = catalog.get(archive_id)
    if not archive:
        raise raise_http_exception(ArchiveNotFoundError(archive_id))
    return _public_archive(archive)


@router.get("/archive/{archive_id}/content")
async def get_archive_content(
    archive_id: str,
    catalog: ArchiveCatalogService = Depends(get_archive_catalog),
):
    archive = catalog.get(archive_id)
    if not archive:
        raise raise_http_exception(ArchiveNotFoundError(archive_id))
    path = catalog.resolve_file(archive_id)
    if path:
        return FileResponse(path=path, filename=path.name)
    return {"content": archive.content or ""}


@router.get("/archives", response_model=list[Archive])
async def list_archives(
    source_type: Optional[SourceType] = None,
    status: Optional[ArchiveStatus] = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    catalog: ArchiveCatalogService = Depends(get_archive_catalog),
):
    return [
        _public_archive(item)
        for item in catalog.list(source_type, status, limit, offset)
    ]


@router.get("/statistics")
async def get_evidence_statistics(
    rag_service: RAGService = Depends(get_rag_service),
    catalog: ArchiveCatalogService = Depends(get_archive_catalog),
):
    archives = catalog.list(limit=500)
    by_type: dict[str, int] = {}
    for archive in archives:
        value = (
            archive.source_type.value
            if hasattr(archive.source_type, "value")
            else str(archive.source_type)
        )
        by_type[value] = by_type.get(value, 0) + 1
    return {
        "vector_store": rag_service.get_stats(),
        "archives_by_type": by_type,
        "total_archives": len(archives),
    }


# Single-segment dynamic route must remain after /archives and /statistics.
@router.get("/{entity_id}", response_model=list[EvidenceWithSource])
async def get_entity_evidence(
    entity_id: str,
    max_results: int = Query(default=10, ge=1, le=50),
    min_confidence: float = Query(default=0.3, ge=0.0, le=1.0),
    rag_service: RAGService = Depends(get_rag_service),
):
    try:
        entity = None
        try:
            from app.services.sqlite_kg_service import get_kg_service

            entity = get_kg_service().get_entity(entity_id)
        except Exception:
            pass
        entity_name = entity.name if entity else entity_id
        evidence = rag_service.get_evidence_for_entity(
            entity_id, entity_name, max_results
        )
        return [
            EvidenceWithSource(
                id=str(uuid.uuid4()),
                subject=entity_name,
                predicate="关联",
                object=item.get("title", ""),
                content=item.get("content", ""),
                source=item.get("source", ""),
                source_type=item.get("source_type", "ARCHIVE"),
                source_archive_id=item.get("archive_id"),
                quote=item.get("highlights", [None])[0],
                confidence=item.get("relevance", 0),
                trace_levels=1,
            )
            for item in evidence
            if item.get("relevance", 0) >= min_confidence
        ]
    except KGException as exc:
        raise raise_http_exception(exc)
