"""证据与档案数据模型"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SourceType(str, Enum):
    """档案来源类型"""
    ARCHIVE = "ARCHIVE"           # 原始档案
    OFFICIAL = "OFFICIAL"         # 官方文件
    DIARY = "DIARY"               # 日记
    MEMOIR = "MEMOIR"            # 回忆录
    RESEARCH = "RESEARCH"        # 研究著作
    NEWSPAPER = "NEWSPAPER"       # 报纸
    TELEGRAM = "TELEGRAM"         # 电报


class ArchiveStatus(str, Enum):
    """档案状态"""
    PENDING = "PENDING"           # 待处理
    PROCESSING = "PROCESSING"     # 处理中
    PROCESSED = "PROCESSED"       # 已处理
    ERROR = "ERROR"               # 处理错误


class Archive(BaseModel):
    """档案模型"""
    id: str
    title: str
    source: str                    # 来源机构
    source_type: SourceType
    date: Optional[datetime] = None
    original_date: Optional[str] = None  # 原始日期格式
    file_path: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    keywords: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    status: ArchiveStatus = ArchiveStatus.PENDING
    created_at: datetime = Field(default_factory=utc_now)
    processed_at: Optional[datetime] = None
    
    model_config = ConfigDict(use_enum_values=True)


class ArchiveChunk(BaseModel):
    """档案片段（用于向量检索）"""
    id: str
    archive_id: str
    chunk_index: int
    content: str
    start_position: int
    end_position: int
    embedding: Optional[list[float]] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvidenceWithSource(BaseModel):
    """带来源信息的证据"""
    id: str
    subject: str
    predicate: str
    object: str
    content: str
    source: str
    source_type: str
    source_archive_id: Optional[str] = None
    page_number: Optional[int] = None
    quote: Optional[str] = None
    confidence: float
    trace_levels: int = Field(default=1, ge=1, le=3)
    original_text: Optional[str] = None


class EvidenceTrace(BaseModel):
    """三级追溯"""
    conclusion: str              # 结论
    evidence_chain: list[dict]   # 证据链
    original_text: Optional[str] = None
    confidence: float
    limitations: Optional[str] = None


class SearchQuery(BaseModel):
    """检索查询"""
    query: str
    source_types: list[SourceType] = Field(default_factory=list)
    date_range: Optional[tuple[datetime, datetime]] = None
    keywords: list[str] = Field(default_factory=list)
    min_confidence: float = Field(default=0.0)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class SearchResult(BaseModel):
    """检索结果"""
    archive: Archive
    relevance_score: float
    matched_chunks: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
