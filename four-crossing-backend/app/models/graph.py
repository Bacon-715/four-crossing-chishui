"""知识图谱数据模型"""
from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EvidenceLevel(str, Enum):
    """史料等级"""
    A = "A"  # 原始档案
    B = "B"  # 官方汇编
    C = "C"  # 当事人日记
    D = "D"  # 回忆录
    E = "E"  # 二手研究


class EntityType(str, Enum):
    """实体类型"""
    PERSON = "PERSON"          # 人物
    ORGANIZATION = "ORG"       # 组织
    EVENT = "EVENT"           # 事件
    LOCATION = "LOCATION"      # 地点
    TIME = "TIME"             # 时间
    DOCUMENT = "DOCUMENT"     # 文献
    BATTLE = "BATTLE"         # 战役
    ARMY = "ARMY"             # 军队
    DECISION = "DECISION"     # 决策


class Entity(BaseModel):
    """实体模型"""
    id: str
    name: str
    type: EntityType
    properties: dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    evidence_level: EvidenceLevel = EvidenceLevel.E
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    
    model_config = ConfigDict(use_enum_values=True)


class RelationType(str, Enum):
    """关系类型"""
    # 人物关系
    MEMBER_OF = "MEMBER_OF"           # 成员
    LED_BY = "LED_BY"                 # 领导
    COMMANDED = "COMMANDED"           # 指挥
    PARTICIPATED = "PARTICIPATED"     # 参与
    
    # 事件关系
    LEADS_TO = "LEADS_TO"             # 导致
    HAPPENED_AT = "HAPPENED_AT"      # 发生于
    CROSSED = "CROSSED"               # 渡过
    EXECUTED = "EXECUTED"            # 执行
    PURSUED = "PURSUED"               # 追击
    OPPOSED = "OPPOSED"               # 对抗
    OCCUPIED = "OCCUPIED"             # 占领
    
    # 一般关系
    RELATED_TO = "RELATED_TO"         # 相关
    BEFORE = "BEFORE"                 # 之前
    AFTER = "AFTER"                   # 之后
    CAUSED = "CAUSED"                 # 引起
    SUCCEEDED = "SUCCEEDED"           # 继承
    REPLACED = "REPLACED"             # 取代
    
    # 决策关系
    DECIDED = "DECIDED"              # 决定
    LEAD = "LEAD"                    # 主导


class Relation(BaseModel):
    """关系模型"""
    id: str
    source_id: str
    target_id: str
    type: RelationType
    properties: dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    evidence_level: EvidenceLevel = EvidenceLevel.E
    created_at: datetime = Field(default_factory=utc_now)
    
    model_config = ConfigDict(use_enum_values=True)


class Evidence(BaseModel):
    """证据模型（五元组：主体-关系-客体-证据-可信度）"""
    id: str
    subject: str           # 主体
    predicate: str        # 关系
    object: str           # 客体
    content: str          # 证据内容
    source: str           # 来源
    source_type: EvidenceLevel
    page_number: Optional[int] = None
    document_id: Optional[str] = None
    quote: Optional[str] = None        # 直接引文
    paraphrase: Optional[str] = None  # 转述
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    
    model_config = ConfigDict(use_enum_values=True)


class GraphData(BaseModel):
    """图谱数据"""
    entities: list[Entity] = Field(default_factory=list)
    relations: list[Relation] = Field(default_factory=list)
    total_entities: int = 0
    total_relations: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphQuery(BaseModel):
    """图谱查询"""
    entity_types: list[EntityType] = Field(default_factory=list)
    relation_types: list[str] = Field(default_factory=list)
    time_range: Optional[tuple[datetime, datetime]] = None
    keywords: list[str] = Field(default_factory=list)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class PathQuery(BaseModel):
    """路径查询"""
    source_id: str
    target_id: str
    max_depth: int = Field(default=5, ge=1, le=10)


class SubGraphQuery(BaseModel):
    """子图查询"""
    center_id: str
    depth: int = Field(default=2, ge=1, le=5)
    include_evidence: bool = True
