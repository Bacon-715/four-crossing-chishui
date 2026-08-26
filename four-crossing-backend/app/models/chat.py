"""问答数据模型"""
from datetime import datetime, timezone
from typing import Optional, Any
from pydantic import BaseModel, Field
from app.models.graph import EvidenceLevel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ChatMessage(BaseModel):
    """对话消息"""
    id: str
    session_id: str
    role: str  # "user" | "assistant" | "system"
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class ChatSession(BaseModel):
    """对话会话"""
    id: str
    title: str
    messages: list[ChatMessage] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class AskRequest(BaseModel):
    """问答请求"""
    question: str
    session_id: Optional[str] = None
    enable_trace: bool = True
    max_evidence: int = Field(default=5, ge=1, le=20)
    min_confidence: float = Field(default=0.3, ge=0.0, le=1.0)


class AskResponse(BaseModel):
    """问答响应"""
    answer: str
    session_id: str
    evidence: list[dict] = Field(default_factory=list)
    trace: Optional[dict] = None
    confidence: float
    sources: list[str] = Field(default_factory=list)


class StreamAskRequest(BaseModel):
    """流式问答请求"""
    question: str
    session_id: Optional[str] = None
    enable_trace: bool = True


class AgentThought(BaseModel):
    """Agent思考过程"""
    step: int
    action: str
    observation: str
    reasoning: Optional[str] = None


class AgentResponse(BaseModel):
    """Agent响应"""
    answer: str
    thoughts: list[AgentThought] = Field(default_factory=list)
    evidence: list[dict] = Field(default_factory=list)
    trace: Optional[dict] = None
    confidence: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConversationContext(BaseModel):
    """对话上下文"""
    session_id: str
    history: list[ChatMessage] = Field(default_factory=list)
    current_entities: list[str] = Field(default_factory=list)
    current_events: list[str] = Field(default_factory=list)
    topic_stack: list[str] = Field(default_factory=list)
