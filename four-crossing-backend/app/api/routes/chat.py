"""问答API路由"""
from typing import Optional
import asyncio
import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from app.core.exceptions import KGException, raise_http_exception
from app.models.chat import (
    ChatMessage, ChatSession, AskRequest, AskResponse,
    StreamAskRequest, AgentResponse
)
from app.agent.evidence_agent import EvidenceAgent, get_evidence_agent
from app.services.state_service import get_state_store
from app.core.security import (
    enforce_daily_request_limit,
    enforce_rate_limit,
    reserve_ai_tokens,
)

router = APIRouter(prefix="/api/chat", tags=["问答"])


_state_store = get_state_store()
_chat_sessions: dict[str, ChatSession] = {}
for _payload in _state_store.list("chat_sessions"):
    try:
        _session = ChatSession.model_validate(_payload)
        _chat_sessions[_session.id] = _session
    except Exception:
        continue


def _save_session(session: ChatSession) -> None:
    _state_store.put(
        "chat_sessions",
        session.id,
        session.model_dump(mode="json"),
    )


def _get_or_create_session(session_id: Optional[str]) -> ChatSession:
    """获取或创建会话"""
    if session_id and session_id in _chat_sessions:
        return _chat_sessions[session_id]
    
    new_id = session_id or str(uuid.uuid4())
    session = ChatSession(
        id=new_id,
        title="新对话",
        messages=[],
        context={},
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )
    _chat_sessions[new_id] = session
    _save_session(session)
    return session


@router.post(
    "/ask",
    response_model=AskResponse,
    dependencies=[Depends(enforce_rate_limit), Depends(enforce_daily_request_limit)],
)
async def ask_question(
    request: AskRequest,
    http_request: Request,
    agent: EvidenceAgent = Depends(get_evidence_agent),
):
    """
    问答接口（证据约束）
    
    基于档案证据进行问答，支持三级追溯。
    """
    try:
        reserve_ai_tokens(http_request, request.question)
        session = _get_or_create_session(request.session_id)
        
        user_message = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session.id,
            role="user",
            content=request.question,
            created_at=datetime.now(timezone.utc)
        )
        session.messages.append(user_message)
        
        agent_response = await agent.ask(
            question=request.question,
            session_id=session.id,
            enable_trace=request.enable_trace,
            max_evidence=request.max_evidence,
            min_confidence=request.min_confidence
        )
        
        assistant_message = ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session.id,
            role="assistant",
            content=agent_response.answer,
            metadata={
                "confidence": agent_response.confidence,
                "evidence_count": len(agent_response.evidence)
            },
            created_at=datetime.now(timezone.utc)
        )
        session.messages.append(assistant_message)
        
        session.updated_at = datetime.now(timezone.utc)
        
        if not session.title or session.title == "新对话":
            session.title = request.question[:30] + "..." if len(request.question) > 30 else request.question
        _save_session(session)
        
        sources = list(set([
            e.get("source", e.get("title", "")) 
            for e in agent_response.evidence 
            if e.get("source") or e.get("title")
        ]))
        
        return AskResponse(
            answer=agent_response.answer,
            session_id=session.id,
            evidence=agent_response.evidence,
            trace=agent_response.trace,
            confidence=agent_response.confidence,
            sources=sources
        )
        
    except KGException as e:
        raise raise_http_exception(e)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"问答处理失败: {str(e)}"
        )


@router.post(
    "/ask/stream",
    dependencies=[Depends(enforce_rate_limit), Depends(enforce_daily_request_limit)],
)
async def ask_question_stream(
    request: StreamAskRequest,
    http_request: Request,
    agent: EvidenceAgent = Depends(get_evidence_agent),
):
    """
    流式问答接口
    
    支持Server-Sent Events流式输出答案。
    """
    reserve_ai_tokens(http_request, request.question)

    async def generate():
        try:
            session = _get_or_create_session(request.session_id)

            user_message = ChatMessage(
                id=str(uuid.uuid4()),
                session_id=session.id,
                role="user",
                content=request.question,
                created_at=datetime.now(timezone.utc),
            )
            session.messages.append(user_message)

            yield "data: " + json.dumps(
                {"type": "session", "data": session.id}, ensure_ascii=False
            ) + "\n\n"
            
            agent_response = await agent.ask(
                question=request.question,
                session_id=session.id,
                enable_trace=request.enable_trace,
                max_evidence=5,
                min_confidence=0.3
            )

            assistant_message = ChatMessage(
                id=str(uuid.uuid4()),
                session_id=session.id,
                role="assistant",
                content=agent_response.answer,
                metadata={
                    "confidence": agent_response.confidence,
                    "evidence_count": len(agent_response.evidence),
                },
                created_at=datetime.now(timezone.utc),
            )
            session.messages.append(assistant_message)
            session.updated_at = datetime.now(timezone.utc)
            if not session.title or session.title == "新对话":
                session.title = (
                    request.question[:30] + "..."
                    if len(request.question) > 30
                    else request.question
                )
            _save_session(session)

            for thought in agent_response.thoughts:
                yield "data: " + json.dumps(
                    {"type": "thought", "data": thought.model_dump()},
                    ensure_ascii=False,
                    default=str,
                ) + "\n\n"
            
            for evidence in agent_response.evidence:
                yield "data: " + json.dumps(
                    {"type": "evidence", "data": evidence},
                    ensure_ascii=False,
                    default=str,
                ) + "\n\n"
            
            # 按字符流式输出，支持中文
            text = agent_response.answer
            for char in text:
                yield "data: " + json.dumps(
                    {"type": "token", "data": char}, ensure_ascii=False
                ) + "\n\n"
                await asyncio.sleep(0.02)
            
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            yield "data: " + json.dumps(
                {"type": "error", "message": str(e)}, ensure_ascii=False
            ) + "\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@router.get("/history", response_model=list[ChatSession])
async def get_chat_history(
    session_id: Optional[str] = None
):
    """获取对话历史"""
    if session_id:
        if session_id in _chat_sessions:
            return [_chat_sessions[session_id]]
        return []
    
    sessions = list(_chat_sessions.values())
    # Persisted sessions created by older releases may contain naive datetimes;
    # timestamps remain sortable across both legacy and timezone-aware values.
    sessions.sort(key=lambda x: x.updated_at.timestamp(), reverse=True)
    return sessions[:50]


@router.get("/history/{session_id}/messages", response_model=list[ChatMessage])
async def get_session_messages(
    session_id: str,
    limit: int = Query(default=50, ge=1, le=200)
):
    """获取会话消息"""
    if session_id not in _chat_sessions:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    messages = _chat_sessions[session_id].messages
    return messages[-limit:]


@router.delete("/history")
async def clear_chat_history(
    session_id: Optional[str] = None
):
    """清除对话历史"""
    if session_id:
        if session_id in _chat_sessions:
            del _chat_sessions[session_id]
            _state_store.delete("chat_sessions", session_id)
            return {"status": "deleted", "session_id": session_id}
        raise HTTPException(status_code=404, detail="会话不存在")
    
    _chat_sessions.clear()
    _state_store.clear("chat_sessions")
    return {"status": "deleted_all"}


@router.get("/sessions")
async def list_sessions():
    """列出所有会话"""
    ordered_sessions = sorted(
        _chat_sessions.values(),
        key=lambda session: session.updated_at.timestamp(),
        reverse=True,
    )
    sessions = [
        {
            "id": s.id,
            "title": s.title,
            "message_count": len(s.messages),
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat()
        }
        for s in ordered_sessions
    ]
    return sessions
