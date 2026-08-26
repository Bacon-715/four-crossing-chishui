"""推演API路由 - AI驱动版"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.core.exceptions import SimulationError, raise_http_exception
from app.models.graph import Entity, EntityType
from app.services.sqlite_kg_service import KGService, get_kg_service
from app.services.rag_service import RAGService, get_rag_service
from app.services.ai_simulation_service import SimulationService
from app.core.security import (
    enforce_daily_request_limit,
    enforce_rate_limit,
    reserve_ai_tokens,
)

router = APIRouter(prefix="/api/simulation", tags=["推演"])


_simulation_service: Optional[SimulationService] = None


class SimulationAskRequest(BaseModel):
    scenario_id: str
    question: str
    historical_fact: Optional[str] = None
    source: Optional[str] = None
    date: Optional[str] = None
    event: Optional[str] = None

def get_simulation_service() -> SimulationService:
    """获取推演服务实例"""
    global _simulation_service
    if _simulation_service is None:
        kg_service = get_kg_service()
        rag_service = get_rag_service()
        _simulation_service = SimulationService(kg_service, rag_service)
    return _simulation_service


@router.post("/simulate")
async def create_simulation(
    scenario_id: str = Query(..., description="场景ID"),
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None)
):
    """
    创建新推演（AI驱动）
    
    创建一个新的历史决策推演实例。
    """
    try:
        service = get_simulation_service()
        simulation = service.create_simulation(
            scenario_id=scenario_id,
            start_date=start_date,
            end_date=end_date
        )
        return simulation
    except SimulationError as e:
        raise raise_http_exception(e)


@router.post(
    "/ask",
    dependencies=[Depends(enforce_rate_limit), Depends(enforce_daily_request_limit)],
)
async def ask_simulation(
    request: SimulationAskRequest,
    http_request: Request,
):
    """基于假设场景进行推演问答"""
    try:
        service = get_simulation_service()
        simulation = service.create_simulation(scenario_id=request.scenario_id)

        question = request.question.strip()
        if not question:
            raise HTTPException(status_code=422, detail="问题不能为空")
        if len(question) > service._settings.ai_max_question_chars:
            raise HTTPException(
                status_code=413,
                detail=f"问题长度不能超过 {service._settings.ai_max_question_chars} 个字符",
            )
        evidence_context = await run_in_threadpool(
            service.build_evidence_context,
            request.scenario_id,
            question,
            request.event,
            request.date,
            request.historical_fact,
            request.source,
        )
        reserve_ai_tokens(
            http_request,
            evidence_context["context"] + "\n" + question,
            service._settings.ai_max_output_tokens,
        )
        result = await run_in_threadpool(
            service._simulate_with_ai,
            simulation,
            "advance",
            {
                "question": question,
                "context": evidence_context["context"],
                "evidence_chain": evidence_context["evidence_chain"],
            },
        )
        result["ai_confidence"] = result.get("confidence", 0.5)
        result["confidence"] = evidence_context["confidence"]
        service.add_event(
            simulation["id"],
            event_type="question",
            description=question,
            decision="advance",
            outcome=result.get("outcome"),
            confidence=result.get("confidence", 0.5),
        )

        result.setdefault("conclusion", result.get("outcome", "推演完成"))
        result["answer"] = result.get("analysis") or result.get("conclusion") or result.get("outcome", "推演完成")
        result["scenario_id"] = request.scenario_id
        result["question"] = question
        result["simulation_id"] = simulation["id"]
        result["history_fact"] = request.historical_fact
        result["source"] = request.source
        result["event"] = request.event
        result["date"] = request.date
        result["resolved_event"] = evidence_context["event"]
        result["knowledge_graph"] = evidence_context["kg_facts"]
        result["evidence_chain"] = evidence_context["evidence_chain"]
        result["warnings"] = [
            *evidence_context["warnings"],
            "该结果属于历史模拟，并非真实历史事实",
        ]
        return result
    except SimulationError as e:
        raise raise_http_exception(e)


@router.get("/{simulation_id}")
async def get_simulation(simulation_id: str):
    """获取推演详情"""
    try:
        service = get_simulation_service()
        return service.get_simulation(simulation_id)
    except SimulationError as e:
        raise raise_http_exception(e)


@router.post(
    "/{simulation_id}/step",
    dependencies=[Depends(enforce_rate_limit), Depends(enforce_daily_request_limit)],
)
async def execute_step(
    simulation_id: str,
    http_request: Request,
    action: str = Query(..., description="动作类型: advance/retreat/ambush/defend/flank"),
    parameters: Optional[dict] = None,
):
    """
    执行推演步骤（AI分析）
    
    在推演中执行一个动作步骤，AI分析结果。
    """
    try:
        service = get_simulation_service()
        reserve_ai_tokens(
            http_request,
            f"{action}\n{parameters or {}}",
            service._settings.ai_max_output_tokens,
        )
        return await run_in_threadpool(
            service.execute_step,
            simulation_id,
            action,
            parameters,
        )
    except SimulationError as e:
        raise raise_http_exception(e)


@router.post("/{simulation_id}/event")
async def add_event(
    simulation_id: str,
    event_type: str = Query(...),
    description: str = Query(...),
    decision: str = Query(...),
    outcome: Optional[str] = Query(default=None),
    confidence: float = Query(default=0.5, ge=0.0, le=1.0)
):
    """添加推演事件"""
    try:
        service = get_simulation_service()
        return service.add_event(
            simulation_id=simulation_id,
            event_type=event_type,
            description=description,
            decision=decision,
            outcome=outcome,
            confidence=confidence
        )
    except SimulationError as e:
        raise raise_http_exception(e)


@router.post("/{simulation_id}/variables")
async def update_variables(
    simulation_id: str,
    variables: dict
):
    """更新推演变量"""
    try:
        service = get_simulation_service()
        return service.update_variables(simulation_id, variables)
    except SimulationError as e:
        raise raise_http_exception(e)


@router.get(
    "/alternatives/{event_id}",
    dependencies=[Depends(enforce_rate_limit), Depends(enforce_daily_request_limit)],
)
async def get_alternatives(event_id: str, http_request: Request):
    """
    获取AI生成的备选方案
    
    基于历史背景和档案证据，AI生成多个决策备选方案。
    """
    try:
        service = get_simulation_service()
        reserve_ai_tokens(
            http_request,
            event_id,
            service._settings.ai_max_output_tokens,
        )
        return await run_in_threadpool(service.get_alternatives, event_id)
    except SimulationError as e:
        raise raise_http_exception(e)


@router.post("/{simulation_id}/evaluate")
async def evaluate_simulation(simulation_id: str):
    """
    评估推演结果
    
    对完成的推演进行评估和总结。
    """
    try:
        service = get_simulation_service()
        return service.evaluate_simulation(simulation_id)
    except SimulationError as e:
        raise raise_http_exception(e)


@router.get("/")
async def list_simulations():
    """列出所有推演"""
    service = get_simulation_service()
    return service.list_simulations()


@router.delete("/{simulation_id}")
async def delete_simulation(simulation_id: str):
    """删除推演"""
    service = get_simulation_service()
    success = service.delete_simulation(simulation_id)
    if success:
        return {"status": "deleted", "simulation_id": simulation_id}
    raise HTTPException(status_code=404, detail="推演不存在")


@router.get("/scenario/{scenario_id}")
async def get_scenario_entities(
    scenario_id: str,
    kg_service: KGService = Depends(get_kg_service)
):
    """获取场景相关实体"""
    try:
        entities = kg_service.search_entities(
            query=scenario_id,
            entity_type=EntityType.EVENT,
            limit=20
        )
        return {
            "scenario_id": scenario_id,
            "entities": entities
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
