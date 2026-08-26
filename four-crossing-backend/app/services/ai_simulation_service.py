"""AI驱动的历史推演服务

使用MiMo模型生成决策方案和推演结果。
"""
from typing import Optional, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import json

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.config import get_settings
from app.core.exceptions import SimulationError
from app.services.sqlite_kg_service import KGService
from app.services.rag_service import RAGService
from app.services.state_service import get_state_store
from app.models.graph import EntityType


SCENARIO_EVENT_NAMES = {
    "zunyi": "遵义会议",
    "tucheng": "土城战役",
    "erciguoshui": "二渡赤水",
    "sanciguoshui": "三渡赤水",
    "siciguoshui": "四渡赤水",
    "nandugu": "南渡乌江",
}

EVIDENCE_LEVEL_BY_SOURCE_TYPE = {
    "ARCHIVE": "A",
    "TELEGRAM": "A",
    "OFFICIAL": "B",
    "DIARY": "C",
    "MEMOIR": "D",
    "RESEARCH": "E",
}


def _enum_value(value: Any) -> str:
    """Support both Pydantic enum values and legacy string model values."""
    return value.value if hasattr(value, "value") else str(value)


class SimulationAIResult(BaseModel):
    """Validated contract for model-generated simulation results."""

    model_config = ConfigDict(extra="ignore")

    analysis: str = ""
    outcome: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    reference: str = ""
    variables: dict[str, Any] = Field(default_factory=dict)


def _parse_json_object(content: str) -> dict[str, Any]:
    """Parse the first complete JSON object, including fenced model output."""
    decoder = json.JSONDecoder()
    for index, char in enumerate(content):
        if char != "{":
            continue
        try:
            value, _end = decoder.raw_decode(content[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    raise ValueError("AI 返回内容不是有效 JSON 对象")


def _validate_ai_result(content: str) -> dict[str, Any]:
    payload = _parse_json_object(content)
    try:
        return SimulationAIResult.model_validate(payload).model_dump(mode="json")
    except ValidationError as exc:
        raise ValueError(f"AI 返回字段校验失败: {exc}") from exc


def calculate_evidence_confidence(
    evidence_chain: list[dict[str, Any]],
    kg_facts: list[dict[str, Any]],
) -> float:
    """Calculate backend confidence from retrieved evidence, not model opinion."""
    level_weight = {"A": 1.0, "B": 0.9, "C": 0.75, "D": 0.6, "E": 0.45}
    weighted_scores = []
    for item in evidence_chain:
        level = str(item.get("source_type", "E"))
        relevance = max(0.0, min(1.0, float(item.get("relevance", 0.0))))
        weighted_scores.append(relevance * level_weight.get(level, 0.45))

    evidence_score = (
        sum(weighted_scores) / len(weighted_scores)
        if weighted_scores
        else 0.0
    )
    kg_scores = [
        max(0.0, min(1.0, float(item.get("confidence", 0.0))))
        for item in kg_facts
        if item.get("confidence") is not None
    ]
    kg_score = sum(kg_scores) / len(kg_scores) if kg_scores else 0.0
    if weighted_scores and kg_scores:
        score = evidence_score * 0.75 + kg_score * 0.25
    else:
        score = evidence_score or kg_score
    return round(max(0.0, min(1.0, score)), 4)


class SimulationPhase(str, Enum):
    """推演阶段"""
    INITIAL = "INITIAL"
    PLANNING = "PLANNING"
    EXECUTION = "EXECUTION"
    EVALUATION = "EVALUATION"
    COMPLETED = "COMPLETED"


class Alternative(BaseModel):
    """备选方案"""
    id: str
    event_id: str
    description: str
    decision: str
    outcome: str
    confidence: float
    pros: list[str]
    cons: list[str]


class SimulationService:
    """AI驱动的历史推演服务"""
    
    def __init__(self, kg_service: KGService, rag_service: RAGService):
        self._kg_service = kg_service
        self._rag_service = rag_service
        self._settings = get_settings()
        self._state_store = get_state_store()
        self._simulations: dict[str, dict] = {
            item["id"]: item
            for item in self._state_store.list("simulations")
            if isinstance(item, dict) and item.get("id")
        }
        self._alternatives: dict[str, list[Alternative]] = {}
        self._llm_client = None

    def _save_simulation(self, simulation: dict) -> None:
        self._state_store.put("simulations", simulation["id"], simulation)
    
    def _init_llm(self):
        """初始化LLM客户端"""
        if self._llm_client is None:
            from openai import OpenAI
            import httpx
            if self._settings.ai_provider == "xiaomi":
                api_key = self._settings.mimo_api_key
                base_url = self._settings.mimo_base_url
            else:
                api_key = self._settings.openai_api_key
                base_url = self._settings.openai_base_url

            if not api_key:
                raise ValueError("未配置AI API Key")

            self._llm_client = OpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=30.0,
                http_client=httpx.Client(timeout=30.0),
            )
        return self._llm_client
    
    def create_simulation(
        self,
        scenario_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> dict[str, Any]:
        """创建新推演"""
        sim_id = f"sim_{uuid.uuid4().hex[:12]}"
        
        simulation = {
            "id": sim_id,
            "scenario_id": scenario_id,
            "phase": SimulationPhase.INITIAL.value,
            "current_step": 0,
            "events": [],
            "timeline": [],
            "variables": {
                "weather": "clear",
                "morale_red": 0.7,
                "morale_white": 0.6,
                "supplies_red": 0.8,
                "supplies_white": 0.9,
                "position": "advantageous"
            },
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        self._simulations[sim_id] = simulation
        self._save_simulation(simulation)
        return simulation
    
    def get_simulation(self, simulation_id: str) -> dict[str, Any]:
        """获取推演详情"""
        if simulation_id not in self._simulations:
            raise SimulationError(f"推演不存在: {simulation_id}")
        return self._simulations[simulation_id]

    def build_evidence_context(
        self,
        scenario_id: str,
        question: str,
        event_name: Optional[str] = None,
        date: Optional[str] = None,
        historical_fact: Optional[str] = None,
        source: Optional[str] = None,
    ) -> dict[str, Any]:
        """Build a grounded context from the knowledge graph and archive search."""
        resolved_name = event_name or SCENARIO_EVENT_NAMES.get(scenario_id, scenario_id)
        event = self._resolve_event(scenario_id, resolved_name)
        warnings: list[str] = []
        kg_facts: list[dict[str, Any]] = []
        evidence_chain: list[dict[str, Any]] = []

        if event:
            try:
                relations = self._kg_service.get_relations(event.id)
                for relation in relations[:12]:
                    target_id = (
                        relation.target_id
                        if relation.source_id == event.id
                        else relation.source_id
                    )
                    try:
                        target = self._kg_service.get_entity(target_id)
                    except Exception:
                        continue

                    if relation.source_id == event.id:
                        subject, obj = event.name, target.name
                    else:
                        subject, obj = target.name, event.name

                    kg_facts.append({
                        "subject": subject,
                        "predicate": _enum_value(relation.type),
                        "object": obj,
                        "confidence": relation.confidence,
                        "evidence_level": _enum_value(relation.evidence_level),
                    })
            except Exception as exc:
                warnings.append(f"知识图谱关系查询失败: {exc}")
        else:
            warnings.append(f"未找到场景对应的知识图谱事件: {resolved_name}")

        query_parts = [resolved_name, question]
        if date:
            query_parts.append(date)
        try:
            from app.models.evidence import SearchQuery

            search_results = self._rag_service.search(
                SearchQuery(
                    query=" ".join(part for part in query_parts if part),
                    limit=5,
                    min_confidence=0.3,
                )
            )
            for result in search_results:
                quote = result.matched_chunks[0] if result.matched_chunks else ""
                if not quote:
                    continue

                raw_level = result.archive.metadata.get("evidence_level", "")
                source_type = _enum_value(result.archive.source_type)
                evidence_level = raw_level if raw_level in "ABCDE" else EVIDENCE_LEVEL_BY_SOURCE_TYPE.get(source_type, "E")
                evidence_chain.append({
                    "archive_id": result.archive.id,
                    "title": result.archive.title,
                    "source": result.archive.source,
                    "source_type": evidence_level,
                    "quote": quote[:600],
                    "relevance": round(result.relevance_score, 4),
                })
        except Exception as exc:
            warnings.append(f"档案检索失败: {exc}")

        if not evidence_chain:
            warnings.append("未检索到足够的档案证据，推演可信度受限")

        context_parts = [
            f"场景ID: {scenario_id}",
            f"历史事件: {event.name if event else resolved_name}",
        ]
        if event and event.description:
            context_parts.append(f"事件描述: {event.description}")
        if date:
            context_parts.append(f"时间: {date}")
        if historical_fact:
            context_parts.append(f"前端提供的历史事实（仅作辅助，须以档案核对）: {historical_fact}")
        if source:
            context_parts.append(f"前端提供的来源提示（仅作检索线索）: {source}")

        if kg_facts:
            context_parts.append("知识图谱事实:")
            context_parts.extend(
                f"- {fact['subject']} --{fact['predicate']}--> {fact['object']} "
                f"（{fact['evidence_level']}级，可信度 {fact['confidence']:.2f}）"
                for fact in kg_facts
            )

        if evidence_chain:
            context_parts.append("档案证据（只能引用以下内容，不得补造来源）:")
            context_parts.extend(
                f"- [{item['source_type']}级] {item['title']} / {item['source']} "
                f"（相关度 {item['relevance']:.2f}）: {item['quote']}"
                for item in evidence_chain
            )

        return {
            "event": {
                "id": event.id if event else None,
                "name": event.name if event else resolved_name,
                "description": event.description if event else None,
            },
            "kg_facts": kg_facts,
            "evidence_chain": evidence_chain,
            "confidence": calculate_evidence_confidence(evidence_chain, kg_facts),
            "warnings": warnings,
            "context": "\n".join(context_parts),
        }

    def _resolve_event(self, scenario_id: str, event_name: str):
        """Resolve a UI scenario ID or event name to a graph event."""
        try:
            entity = self._kg_service.get_entity(scenario_id)
            if _enum_value(entity.type) == "EVENT":
                return entity
        except Exception:
            pass

        try:
            candidates = self._kg_service.search_entities(
                query=event_name,
                entity_type=EntityType.EVENT,
                limit=20,
            )
            for candidate in candidates:
                if candidate.name == event_name:
                    return candidate
            return candidates[0] if candidates else None
        except Exception:
            return None
    
    def get_alternatives(self, event_id: str) -> list[Alternative]:
        """获取事件的AI生成备选方案"""
        if event_id in self._alternatives:
            return self._alternatives[event_id]
        
        # 获取事件背景
        context = self._get_event_context(event_id)
        
        # 使用AI生成备选方案
        alternatives = self._generate_ai_alternatives(event_id, context)
        self._alternatives[event_id] = alternatives
        return alternatives
    
    def _get_event_context(self, event_id: str) -> str:
        """获取事件相关背景"""
        context_parts = []
        
        # 从知识图谱获取事件信息
        try:
            entity = self._kg_service.get_entity(event_id)
            context_parts.append(f"事件: {entity.name}")
            if entity.description:
                context_parts.append(f"描述: {entity.description}")
            
            # 获取相关关系
            relations = self._kg_service.get_relations(event_id)
            for rel in relations[:5]:
                try:
                    target = self._kg_service.get_entity(rel.target_id)
                    context_parts.append(f"相关: {target.name}")
                except:
                    pass
        except:
            context_parts.append(f"事件ID: {event_id}")
        
        # 从RAG获取档案证据
        try:
            from app.models.evidence import SearchQuery
            results = self._rag_service.search(
                SearchQuery(query=event_id.replace("_", " "), limit=3)
            )
            if results:
                context_parts.append("相关档案:")
                for r in results[:2]:
                    excerpt = r.matched_chunks[0] if r.matched_chunks else ""
                    if excerpt:
                        context_parts.append(f"- [{r.archive.title}] {excerpt[:200]}")
        except:
            pass
        
        return "\n".join(context_parts)
    
    def _generate_ai_alternatives(self, event_id: str, context: str) -> list[Alternative]:
        """使用AI生成备选方案"""
        try:
            client = self._init_llm()
            model_name = self._settings.mimo_model if self._settings.ai_provider == "xiaomi" else self._settings.openai_model
            
            prompt = f"""你是一个专业的军事历史学家，擅长分析四渡赤水战役中的决策。

请基于以下历史背景，为当前决策点生成3个备选方案：

{context}

要求：
1. 每个方案包含：决策描述、预期结果、可信度(0-1)、优缺点
2. 方案要符合当时的历史条件和军事常识
3. 可以提出与历史不同的假设性方案
4. 用JSON数组格式输出，不要其他内容

输出格式：
[{{"decision": "方案决策", "description": "方案描述", "outcome": "预期结果", "confidence": 0.8, "pros": ["优点1", "优点2"], "cons": ["缺点1"]}}]"""
            
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "你是一个专业的军事历史学家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=self._settings.ai_max_output_tokens
            )
            
            content = response.choices[0].message.content
            # 尝试解析JSON
            try:
                # 清理可能的markdown代码块
                if "```" in content:
                    import re
                    m = re.search(r'```(?:json)?\s*([\s\S]*?)```', content)
                    if m:
                        content = m.group(1).strip()
                
                alternatives_data = json.loads(content)
                alternatives = [
                    Alternative(
                        id=f"alt_{uuid.uuid4().hex[:8]}",
                        event_id=event_id,
                        description=a.get("description", ""),
                        decision=a.get("decision", ""),
                        outcome=a.get("outcome", ""),
                        confidence=a.get("confidence", 0.5),
                        pros=a.get("pros", []),
                        cons=a.get("cons", [])
                    )
                    for a in alternatives_data
                ]
                return alternatives
            except json.JSONDecodeError:
                pass
                
        except Exception as e:
            print(f"AI生成失败: {e}")
        
        # 回退到默认方案
        return self._fallback_alternatives(event_id)
    
    def _fallback_alternatives(self, event_id: str) -> list[Alternative]:
        """默认备选方案"""
        return [
            Alternative(
                id=f"alt_{uuid.uuid4().hex[:8]}",
                event_id=event_id,
                description="执行历史决策",
                decision="按照历史实际决策执行",
                outcome="符合历史结果",
                confidence=0.85,
                pros=["有充分史料支持", "经过历史检验"],
                cons=["缺乏灵活性"]
            ),
            Alternative(
                id=f"alt_{uuid.uuid4().hex[:8]}",
                event_id=event_id,
                description="稳健方案",
                decision="保守推进，避免风险",
                outcome="风险可控但进展较慢",
                confidence=0.6,
                pros=["风险可控", "保存实力"],
                cons=["可能错失战机"]
            ),
            Alternative(
                id=f"alt_{uuid.uuid4().hex[:8]}",
                event_id=event_id,
                description="激进方案",
                decision="主动出击，快速机动",
                outcome="高风险高回报",
                confidence=0.4,
                pros=["可能改变战局", "掌握主动权"],
                cons=["失败风险大"]
            )
        ]
    
    def execute_step(
        self,
        simulation_id: str,
        action: str,
        parameters: Optional[dict] = None
    ) -> dict[str, Any]:
        """执行推演步骤（使用AI分析）"""
        if simulation_id not in self._simulations:
            raise SimulationError(f"推演不存在: {simulation_id}")
        
        sim = self._simulations[simulation_id]
        result = self._simulate_with_ai(sim, action, parameters or {})
        
        self.add_event(
            simulation_id,
            event_type=action,
            description=f"执行动作: {action}",
            decision=action,
            outcome=result.get("outcome", ""),
            confidence=result.get("confidence", 0.5)
        )
        
        if "variables" in result:
            self.update_variables(simulation_id, result["variables"])
        
        sim["phase"] = SimulationPhase.EXECUTION.value
        self._save_simulation(sim)
        
        return result
    
    def _simulate_with_ai(
        self,
        simulation: dict,
        action: str,
        parameters: dict
    ) -> dict[str, Any]:
        """使用AI分析假设场景"""
        try:
            client = self._init_llm()
            model_name = self._settings.mimo_model if self._settings.ai_provider == "xiaomi" else self._settings.openai_model

            question = parameters.get("question", "")
            context = parameters.get("context", "")

            system_prompt = """你是一个专业的军事历史推演分析师，专注于中国工农红军四渡赤水的战史研究。
你的分析必须严格基于档案证据，区分"已证实史实"和"假设推演"。
每次回答必须包含：
1. 【史实对照】- 该时间节点的历史事实是什么
2. 【假设分析】- 如果执行用户假设，会发生什么
3. 【风险评估】- 假设方案可能的走向和风险
4. 【结论】- 综合可信度评估
注意：推演结论必须标注可信度，并说明与历史结果的差异。"""

            user_prompt = f"""【当前推演场景】
时间节点：{simulation.get("scenario_id", "")}
已执行步骤：{simulation.get("current_step", 0)}
当前状态：{json.dumps(simulation.get("variables", {}), ensure_ascii=False)}

【历史背景】
{context}

【用户假设】
{question}

请以JSON格式返回分析结果：
{{"analysis": "详细分析文本（包含史实对照、假设分析、风险评估等）",
  "outcome": "一句话推演结论",
  "confidence": 0.7,
  "reference": "相关档案依据（如有）",
  "variables": {{"morale_red": 0.75, "supplies_red": 0.7}}}}"""

            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.4,
                max_tokens=self._settings.ai_max_output_tokens,
            )

            choice = response.choices[0]
            print(f"[DEBUG] finish_reason={choice.finish_reason}")
            content = choice.message.content or ""
            if not content.strip():
                print(f"[DEBUG] 模型返回空内容, finish_reason={choice.finish_reason}")
                raise ValueError("模型返回空内容")
            import re
            content = content.strip()
            # 直接提取第一个完整 JSON 对象，不依赖代码块标记
            match = re.search(r'\{[\s\S]*\}', content)
            if match:
                try:
                    result = _validate_ai_result(content)
                    return result
                except json.JSONDecodeError as je:
                    print(f"[DEBUG] JSON解析失败: {je}, 原始内容前200字=[{repr(content[:200])}]")

        except Exception as e:
            print(f"AI模拟失败: {e}")

        result = self._rule_based_simulation(simulation, action, parameters)
        result["analysis"] = f"（AI服务不可用，采用规则推演）{result.get('outcome', '')}"
        return result
    
    def _rule_based_simulation(
        self,
        simulation: dict,
        action: str,
        parameters: dict
    ) -> dict[str, Any]:
        """基于规则的模拟（回退方案）"""
        variables = simulation.get("variables", {}).copy()
        
        outcomes = {
            "advance": {"outcome": "部队顺利推进", "confidence": 0.7, "morale_delta": 0.05, "supplies_delta": -0.1},
            "retreat": {"outcome": "战略转移成功", "confidence": 0.8, "morale_delta": -0.05, "supplies_delta": -0.05},
            "ambush": {"outcome": "伏击成功，歼敌一部", "confidence": 0.6, "morale_delta": 0.1, "supplies_delta": 0.05},
            "defend": {"outcome": "防守稳固", "confidence": 0.75, "morale_delta": 0.02, "supplies_delta": -0.05},
            "flank": {"outcome": "侧翼包抄", "confidence": 0.55, "morale_delta": 0.08, "supplies_delta": -0.15},
        }
        
        result = outcomes.get(action, outcomes["advance"])
        
        variables["morale_red"] = max(0, min(1, variables.get("morale_red", 0.7) + result["morale_delta"]))
        variables["supplies_red"] = max(0, min(1, variables.get("supplies_red", 0.8) + result["supplies_delta"]))
        
        return {
            "outcome": result["outcome"],
            "confidence": result["confidence"],
            "variables": variables
        }
    
    def add_event(
        self,
        simulation_id: str,
        event_type: str,
        description: str,
        decision: str,
        outcome: Optional[str] = None,
        confidence: float = 0.5
    ) -> dict[str, Any]:
        """添加推演事件"""
        if simulation_id not in self._simulations:
            raise SimulationError(f"推演不存在: {simulation_id}")
        
        sim = self._simulations[simulation_id]
        sim["current_step"] += 1
        
        event = {
            "step": sim["current_step"],
            "type": event_type,
            "description": description,
            "decision": decision,
            "outcome": outcome,
            "confidence": confidence,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        sim["events"].append(event)
        sim["timeline"].append({
            "step": sim["current_step"],
            "description": description,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        sim["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._save_simulation(sim)
        
        return event
    
    def update_variables(
        self,
        simulation_id: str,
        variables: dict[str, Any]
    ) -> dict[str, Any]:
        """更新推演变量"""
        if simulation_id not in self._simulations:
            raise SimulationError(f"推演不存在: {simulation_id}")
        
        sim = self._simulations[simulation_id]
        sim["variables"].update(variables)
        sim["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._save_simulation(sim)
        
        return sim["variables"]
    
    def evaluate_simulation(self, simulation_id: str) -> dict[str, Any]:
        """评估推演结果"""
        if simulation_id not in self._simulations:
            raise SimulationError(f"推演不存在: {simulation_id}")
        
        sim = self._simulations[simulation_id]
        
        # 统计
        total_events = len(sim["events"])
        avg_confidence = sum(e.get("confidence", 0) for e in sim["events"]) / total_events if total_events > 0 else 0
        
        return {
            "simulation_id": simulation_id,
            "total_steps": total_events,
            "average_confidence": avg_confidence,
            "final_phase": SimulationPhase.EVALUATION.value,
            "variables": sim.get("variables", {})
        }
    
    def list_simulations(self) -> list[dict]:
        """列出所有推演"""
        return list(self._simulations.values())
    
    def delete_simulation(self, simulation_id: str) -> bool:
        """删除推演"""
        if simulation_id in self._simulations:
            del self._simulations[simulation_id]
            self._state_store.delete("simulations", simulation_id)
            return True
        return False
