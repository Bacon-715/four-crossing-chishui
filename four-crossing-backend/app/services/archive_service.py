"""Unified archive catalog backed by the repository corpus and persisted uploads."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.config import get_settings
from app.models.evidence import Archive, ArchiveStatus, SourceType
from app.services.state_service import AppStateStore, get_state_store
from app.services.document_text_service import extract_document_text


_CATEGORY_MAP = {
    "1": ("国民党档案", "kmt", "B", SourceType.OFFICIAL),
    "2": ("红军电报", "rma", "A", SourceType.TELEGRAM),
    "3": ("蒋介石日记", "jiang", "C", SourceType.DIARY),
    "4": ("共产国际档案", "research", "B", SourceType.OFFICIAL),
    "5": ("纪念馆", "museum", "B", SourceType.OFFICIAL),
    "6": ("学术研究", "research", "E", SourceType.RESEARCH),
    "7": ("回忆录", "memoir", "D", SourceType.MEMOIR),
    "8": ("综合参考", "research", "E", SourceType.RESEARCH),
}


class ArchiveCatalogService:
    """Expose one archive catalog to the API, UI, and file download routes."""

    allowed_extensions = {".md", ".txt", ".pdf", ".docx"}

    def __init__(self, state_store: Optional[AppStateStore] = None):
        self._settings = get_settings()
        self._state = state_store or get_state_store()
        self._catalog: dict[str, Archive] = {}
        self.refresh()

    @property
    def source_root(self) -> Path:
        return self._settings.source_archives_path.resolve()

    def refresh(self) -> None:
        catalog: dict[str, Archive] = {}
        root = self.source_root
        if root.exists():
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.suffix.lower() in self.allowed_extensions:
                    archive = self._from_corpus_file(path)
                    catalog[archive.id] = archive

        for payload in self._state.list("archives"):
            try:
                archive = Archive.model_validate(payload)
                if archive.file_path and Path(archive.file_path).exists():
                    catalog[archive.id] = archive
            except Exception:
                continue
        self._catalog = catalog

    def _from_corpus_file(self, path: Path) -> Archive:
        relative = path.resolve().relative_to(self.source_root)
        archive_id = "arc_" + hashlib.sha1(
            relative.as_posix().encode("utf-8")
        ).hexdigest()[:12]
        folder = relative.parts[0] if len(relative.parts) > 1 else ""
        category, category_value, grade, source_type = _CATEGORY_MAP.get(
            folder[:1], ("综合参考", "research", "E", SourceType.RESEARCH)
        )

        content = None
        if path.suffix.lower() in {".md", ".txt"}:
            content = path.read_text(encoding="utf-8", errors="replace")
        title = self._clean_title(path.stem)
        summary = self._summarize(content) if content else f"{path.suffix[1:].upper()} 档案文件"
        modified = datetime.fromtimestamp(path.stat().st_mtime)
        return Archive(
            id=archive_id,
            title=title,
            source=folder or "四渡赤水史料库",
            source_type=source_type,
            date=modified,
            original_date=modified.date().isoformat(),
            file_path=str(path.resolve()),
            content=content,
            summary=summary,
            status=ArchiveStatus.PROCESSED,
            metadata={
                "grade": grade,
                "category": category,
                "category_value": category_value,
                "relative_path": relative.as_posix(),
                "related_events": [],
                "related_persons": [],
            },
        )

    @staticmethod
    def _clean_title(value: str) -> str:
        value = re.sub(r"^SSID-\d+_", "", value)
        return value.replace("_", " ").strip()

    @staticmethod
    def _summarize(content: str) -> str:
        for line in content.splitlines():
            text = re.sub(r"^[#>*\-\s]+", "", line).strip()
            if len(text) >= 20 and not text.startswith(("http://", "https://")):
                return text[:180]
        return "四渡赤水史料库收录文献"

    def list(
        self,
        source_type: Optional[SourceType] = None,
        status: Optional[ArchiveStatus] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[Archive]:
        self.refresh()
        archives = list(self._catalog.values())
        if source_type:
            expected = source_type.value if hasattr(source_type, "value") else source_type
            archives = [
                item for item in archives
                if (item.source_type.value if hasattr(item.source_type, "value") else item.source_type)
                == expected
            ]
        if status:
            expected_status = status.value if hasattr(status, "value") else status
            archives = [
                item for item in archives
                if (item.status.value if hasattr(item.status, "value") else item.status)
                == expected_status
            ]
        archives.sort(key=lambda item: (item.date or datetime.min, item.title), reverse=True)
        return archives[offset:offset + limit]

    def get(self, archive_id: str) -> Optional[Archive]:
        self.refresh()
        return self._catalog.get(archive_id)

    def read_content(self, archive_id: str) -> str:
        """Read content on demand so list APIs never return full PDF/DOCX text."""
        archive = self.get(archive_id)
        if not archive or not archive.file_path:
            return archive.content or "" if archive else ""
        path = Path(archive.file_path)
        return extract_document_text(path) if path.is_file() else archive.content or ""

    def save_upload(self, archive: Archive) -> Archive:
        self._state.put("archives", archive.id, archive.model_dump(mode="json"))
        self._catalog[archive.id] = archive
        return archive

    def resolve_file(self, archive_id: str) -> Optional[Path]:
        archive = self.get(archive_id)
        if not archive or not archive.file_path:
            return None
        path = Path(archive.file_path).resolve()
        allowed_roots = [
            self.source_root,
            self._settings.archives_path.resolve(),
        ]
        if not any(path == root or root in path.parents for root in allowed_roots):
            return None
        return path if path.is_file() else None


_archive_catalog: Optional[ArchiveCatalogService] = None


def get_archive_catalog() -> ArchiveCatalogService:
    global _archive_catalog
    if _archive_catalog is None:
        _archive_catalog = ArchiveCatalogService()
    return _archive_catalog
