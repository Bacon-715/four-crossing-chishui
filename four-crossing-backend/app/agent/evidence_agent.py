"""证据约束 Agent：检索、可信度分析与回答生成流程。"""
import re
from typing import Optional, Any
from dataclasses import dataclass, field
from starlette.concurrency import run_in_threadpool

from app.config import get_settings
from app.core.exceptions import AgentError
from app.models.chat import AgentThought, AgentResponse
from app.models.evidence import EvidenceTrace, EvidenceWithSource
from app.models.graph import EvidenceLevel
from app.services.sqlite_kg_service import KGService
from app.services.rag_service import RAGService
from app.models.evidence import SearchQuery


@dataclass
class EvidenceState:
    """Agent状态"""
    question: str = ""
    context: str = ""
    retrieved_evidence: list[dict] = field(default_factory=list)
    analyzed_evidence: list[dict] = field(default_factory=list)
    current_answer: str = ""
    confidence: float = 0.0
    thoughts: list[AgentThought] = field(default_factory=list)
    step: int = 0
    
    def add_thought(self, action: str, observation: str, reasoning: Optional[str] = None):
        self.step += 1
        self.thoughts.append(AgentThought(
            step=self.step,
            action=action,
            observation=observation,
            reasoning=reasoning
        ))


class EvidenceAgent:
    """证据约束型问答Agent"""
    
    def __init__(
        self,
        kg_service: KGService,
        rag_service: RAGService
    ):
        self._kg_service = kg_service
        self._rag_service = rag_service
        self._settings = get_settings()
        self._llm_client = None
    
    def _init_llm(self):
        """初始化LLM客户端"""
        if self._llm_client is None:
            try:
                from openai import AsyncOpenAI
                import httpx

                if self._settings.ai_provider == "xiaomi":
                    api_key = self._settings.mimo_api_key
                    base_url = self._settings.mimo_base_url
                else:
                    api_key = self._settings.openai_api_key
                    base_url = self._settings.openai_base_url

                if not api_key:
                    raise AgentError("未配置AI API Key")

                self._llm_client = AsyncOpenAI(
                    api_key=api_key,
                    base_url=base_url,
                    timeout=30.0,
                    http_client=httpx.AsyncClient(timeout=30.0),
                )
            except ImportError:
                raise AgentError("未安装openai包")
            except AgentError:
                raise
            except Exception as e:
                raise AgentError(f"LLM初始化失败: {str(e)}")
        return self._llm_client
    
    def _get_model_name(self) -> str:
        """获取当前使用的模型名称"""
        if self._settings.ai_provider == "xiaomi":
            return self._settings.mimo_model
        return self._settings.openai_model
    
    async def ask(
        self,
        question: str,
        session_id: Optional[str] = None,
        enable_trace: bool = True,
        max_evidence: int = 5,
        min_confidence: float = 0.3
    ) -> AgentResponse:
        """
        处理问答请求
        
        Args:
            question: 用户问题
            session_id: 会话ID
            enable_trace: 是否启用追溯
            max_evidence: 最大证据数量
            min_confidence: 最小可信度阈值
        """
        state = EvidenceState(question=question)
        
        state.add_thought(
            action="理解问题",
            observation=f"问题: {question}",
            reasoning="解析问题的关键实体和意图"
        )
        
        state = await self._retrieve_evidence(state, max_evidence)
        
        state = await self._analyze_evidence(state, min_confidence)
        
        state = await self._generate_answer(state)
        
        if enable_trace:
            trace = self._build_trace(state)
        else:
            trace = None
        
        return AgentResponse(
            answer=state.current_answer,
            thoughts=state.thoughts,
            evidence=state.analyzed_evidence,
            trace=trace,
            confidence=state.confidence,
            metadata={
                "session_id": session_id,
                "evidence_count": len(state.analyzed_evidence)
            }
        )
    
    async def _retrieve_evidence(self, state: EvidenceState, max_evidence: int) -> EvidenceState:
        """检索相关证据"""
        entities = self._extract_entities(state.question)
        
        state.add_thought(
            action="实体提取",
            observation=f"提取到实体: {entities}",
            reasoning="识别问题中的人物、事件、地点等关键实体"
        )
        
        all_evidence = []
        
        for entity_name in entities[:5]:
            try:
                entity_id = self._find_entity_id(entity_name)
                if entity_id:
                    evidence = await run_in_threadpool(
                        self._rag_service.get_evidence_for_entity,
                        entity_id,
                        entity_name,
                        3,
                    )
                    all_evidence.extend(evidence)
            except Exception:
                pass
        
        query_evidence = await run_in_threadpool(
            self._rag_service.search,
            SearchQuery(query=state.question, limit=max_evidence),
        )
        for result in query_evidence:
            all_evidence.append({
                "archive_id": result.archive.id,
                "title": result.archive.title,
                "source": result.archive.source,
                "content": result.matched_chunks[0] if result.matched_chunks else "",
                "relevance": result.relevance_score
            })
        
        state.retrieved_evidence = self._deduplicate_evidence(all_evidence)[:max_evidence]
        
        state.add_thought(
            action="证据检索",
            observation=f"检索到 {len(state.retrieved_evidence)} 条相关证据",
            reasoning="通过知识图谱和向量检索获取相关证据"
        )
        
        return state
    
    async def _analyze_evidence(
        self,
        state: EvidenceState,
        min_confidence: float
    ) -> EvidenceState:
        """分析证据可信度"""
        analyzed = []
        total_weight = 0.0
        weighted_sum = 0.0
        
        for evidence in state.retrieved_evidence:
            content = evidence.get("content", "")
            source_type = evidence.get("source_type", "E")
            
            confidence = self._calculate_confidence(content, source_type)
            
            if confidence >= min_confidence:
                evidence["analyzed_confidence"] = confidence
                analyzed.append(evidence)
                weighted_sum += confidence * self._get_source_weight(source_type)
                total_weight += self._get_source_weight(source_type)
        
        state.analyzed_evidence = analyzed
        
        if total_weight > 0:
            state.confidence = weighted_sum / total_weight
        else:
            state.confidence = 0.0
        
        state.add_thought(
            action="证据分析",
            observation=f"分析完成，可信度: {state.confidence:.2f}",
            reasoning="根据史料等级和内容质量评估证据可信度"
        )
        
        return state
    
    async def _generate_answer(self, state: EvidenceState) -> EvidenceState:
        """生成答案"""
        api_key = self._settings.mimo_api_key if self._settings.ai_provider == "xiaomi" else self._settings.openai_api_key
        if not api_key:
            state.current_answer = self._generate_fallback_answer(state)
            return state
        
        try:
            client = self._init_llm()
            model_name = self._get_model_name()
            context = self._build_context(state)
            
            system_prompt = """你是一个专业的历史研究助手，专门回答关于四渡赤水战役的问题。
你的回答必须：
1. 基于提供的证据进行回答
2. 明确标注信息来源
3. 对于不确定的内容，诚实说明局限性
4. 区分史实和推测
5. 按三级追溯格式组织：结论 -> 证据 -> 原文"""
            
            response = await client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"问题: {state.question}\n\n上下文:\n{context}"}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            state.current_answer = response.choices[0].message.content
            
        except Exception as e:
            state.current_answer = self._generate_fallback_answer(state)
        
        state.add_thought(
            action="答案生成",
            observation=f"生成答案完成",
            reasoning="基于证据和分析生成最终答案"
        )
        
        return state
    
    def _extract_entities(self, text: str) -> list[str]:
        """提取实体"""
        entities = []
        
        patterns = [
            r"(毛泽东|周恩来|朱德|彭德怀|林彪|刘伯承|贺龙|张国焘|蒋介石)",
            r"(红军|中央军|黔军|滇军|川军)",
            r"(遵义|赤水|土城|茅台|会理|皎平渡)",
            r"(一渡|二渡|三渡|四渡|渡河|撤退|包围|追击)",
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            entities.extend(matches)
        
        if not entities:
            words = text.split()
            entities = [w for w in words if len(w) >= 2][:5]
        
        return list(set(entities))
    
    def _find_entity_id(self, name: str) -> Optional[str]:
        """查找实体ID"""
        try:
            entities = self._kg_service.search_entities(query=name, limit=1)
            if entities:
                return entities[0].id
        except Exception:
            pass
        return None
    
    def _deduplicate_evidence(self, evidence_list: list[dict]) -> list[dict]:
        """去重证据"""
        seen = set()
        result = []
        
        for e in evidence_list:
            key = e.get("content", "")[:100]
            if key and key not in seen:
                seen.add(key)
                result.append(e)
        
        return result
    
    def _calculate_confidence(self, content: str, source_type: str) -> float:
        """计算置信度"""
        base_confidence = 0.5
        
        if len(content) > 200:
            base_confidence += 0.1
        if len(content) > 500:
            base_confidence += 0.1
        
        if any(kw in content for kw in ["命令", "指示", "电报", "电报内容"]):
            base_confidence += 0.15
        
        if any(kw in content for kw in ["据", "回忆", "认为", "估计"]):
            base_confidence -= 0.1
        
        return min(1.0, max(0.0, base_confidence))
    
    def _get_source_weight(self, source_type: str) -> float:
        """获取来源权重"""
        weights = {
            "A": 1.0,
            "B": 0.9,
            "C": 0.8,
            "D": 0.6,
            "E": 0.4,
            "ARCHIVE": 1.0,
            "OFFICIAL": 0.9,
            "DIARY": 0.8,
            "MEMOIR": 0.6,
            "RESEARCH": 0.4
        }
        return weights.get(source_type, 0.5)
    
    def _build_context(self, state: EvidenceState) -> str:
        """构建上下文"""
        context_parts = []
        
        context_parts.append("## 相关证据:\n")
        for i, e in enumerate(state.analyzed_evidence, 1):
            context_parts.append(f"{i}. [{e.get('title', '未知来源')}]")
            context_parts.append(f"   内容: {e.get('content', '')[:300]}...")
            context_parts.append(f"   可信度: {e.get('analyzed_confidence', 0):.2f}")
            context_parts.append("")
        
        return "\n".join(context_parts)
    
    def _build_trace(self, state: EvidenceState) -> dict:
        """构建追溯信息"""
        conclusion = state.current_answer[:200] + "..." if len(state.current_answer) > 200 else state.current_answer
        
        evidence_chain = []
        for e in state.analyzed_evidence[:3]:
            evidence_chain.append({
                "source": e.get("title", "未知来源"),
                "content": e.get("content", "")[:150],
                "confidence": e.get("analyzed_confidence", 0)
            })
        
        return {
            "conclusion": conclusion,
            "evidence_chain": evidence_chain,
            "confidence": state.confidence,
            "limitations": "本答案基于现有档案和研究成果，特定细节可能因史料缺失存在不确定性。"
        }
    
    def _generate_fallback_answer(self, state: EvidenceState) -> str:
        """生成后备答案（无LLM时）"""
        if not state.analyzed_evidence:
            return "抱歉，未找到相关证据来回答您的问题。"
        
        answer_parts = [
            "根据现有档案资料，回答如下：\n",
            f"找到 {len(state.analyzed_evidence)} 条相关证据。\n"
        ]
        
        answer_parts.append("\n主要证据：")
        for i, e in enumerate(state.analyzed_evidence[:3], 1):
            answer_parts.append(f"\n{i}. {e.get('title', '未知来源')}")
            answer_parts.append(f"   {e.get('content', '')[:200]}...")
        
        answer_parts.append(f"\n\n综合可信度: {state.confidence:.2f}")
        
        return "".join(answer_parts)



_evidence_agent: Optional[EvidenceAgent] = None


def get_evidence_agent() -> EvidenceAgent:
    """获取Agent实例"""
    global _evidence_agent
    if _evidence_agent is None:
        from app.services.sqlite_kg_service import get_kg_service
        from app.services.rag_service import get_rag_service
        kg_service = get_kg_service()
        rag_service = get_rag_service()
        _evidence_agent = EvidenceAgent(kg_service, rag_service)
    return _evidence_agent
