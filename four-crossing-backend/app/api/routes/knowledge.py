"""知识图谱API路由"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.exceptions import (
    KGException, EntityNotFoundError, raise_http_exception
)
from app.models.graph import (
    Entity, Relation, GraphData, EntityType,
    PathQuery, SubGraphQuery
)
from app.services.sqlite_kg_service import KGService, get_kg_service
from app.core.security import require_admin_api_key

router = APIRouter(prefix="/api/knowledge", tags=["知识图谱"])


@router.get("/graph")
async def get_full_graph(
    limit: int = Query(default=1000, ge=1, le=5000),
    kg_service: KGService = Depends(get_kg_service)
):
    """获取完整图谱"""
    try:
        result = kg_service.get_graph_data(limit=limit)
        entities = result.entities if hasattr(result, 'entities') else []
        relations = result.relations if hasattr(result, 'relations') else []

        nodes = []
        for e in entities:
            node_type = e.type.value if hasattr(e.type, 'value') else str(e.type)
            type_map = {'PERSON': 'person', 'LOCATION': 'location', 'EVENT': 'event', 'ORG': 'troop'}
            nodes.append({
                'id': e.id,
                'name': e.name,
                'type': type_map.get(node_type, 'document'),
                'description': e.description or '',
                'properties': e.properties or {},
                'camp': 'red' if node_type in ('PERSON', 'ORGANIZATION') else None
            })

        edges = []
        for r in relations:
            edges.append({
                'source': r.source_id,
                'target': r.target_id,
                'relation': r.type.value if hasattr(r.type, 'value') else str(r.type)
            })

        return {'nodes': nodes, 'edges': edges}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/entity/{entity_id}", response_model=Entity)
async def get_entity(
    entity_id: str,
    kg_service: KGService = Depends(get_kg_service)
):
    """获取实体详情"""
    try:
        return kg_service.get_entity(entity_id)
    except KGException as e:
        raise raise_http_exception(e)


@router.get("/entity/{entity_id}/relations", response_model=list[Relation])
async def get_entity_relations(
    entity_id: str,
    kg_service: KGService = Depends(get_kg_service)
):
    """获取实体的所有关系"""
    try:
        return kg_service.get_relations(entity_id)
    except KGException as e:
        raise raise_http_exception(e)


@router.post("/entity/search", response_model=list[Entity])
async def search_entities(
    query: str = Query(default="", min_length=0),
    entity_type: Optional[EntityType] = None,
    limit: int = Query(default=100, ge=1, le=500),
    kg_service: KGService = Depends(get_kg_service)
):
    """搜索实体"""
    try:
        return kg_service.search_entities(
            query=query,
            entity_type=entity_type,
            limit=limit
        )
    except KGException as e:
        raise raise_http_exception(e)


@router.post(
    "/entity",
    response_model=Entity,
    dependencies=[Depends(require_admin_api_key)],
)
async def create_entity(
    entity: Entity,
    kg_service: KGService = Depends(get_kg_service)
):
    """创建实体"""
    try:
        return kg_service.create_entity(entity)
    except KGException as e:
        raise raise_http_exception(e)


@router.put(
    "/entity/{entity_id}",
    response_model=Entity,
    dependencies=[Depends(require_admin_api_key)],
)
async def update_entity(
    entity_id: str,
    updates: dict,
    kg_service: KGService = Depends(get_kg_service)
):
    """更新实体"""
    try:
        return kg_service.update_entity(entity_id, updates)
    except KGException as e:
        raise raise_http_exception(e)


@router.delete(
    "/entity/{entity_id}",
    dependencies=[Depends(require_admin_api_key)],
)
async def delete_entity(
    entity_id: str,
    kg_service: KGService = Depends(get_kg_service)
):
    """删除实体"""
    try:
        kg_service.delete_entity(entity_id)
        return {"status": "deleted", "entity_id": entity_id}
    except KGException as e:
        raise raise_http_exception(e)


@router.post(
    "/relation",
    response_model=Relation,
    dependencies=[Depends(require_admin_api_key)],
)
async def create_relation(
    relation: Relation,
    kg_service: KGService = Depends(get_kg_service)
):
    """创建关系"""
    try:
        return kg_service.create_relation(relation)
    except KGException as e:
        raise raise_http_exception(e)


@router.delete(
    "/relation/{relation_id}",
    dependencies=[Depends(require_admin_api_key)],
)
async def delete_relation(
    relation_id: str,
    kg_service: KGService = Depends(get_kg_service)
):
    """删除关系"""
    try:
        kg_service.delete_relation(relation_id)
        return {"status": "deleted", "relation_id": relation_id}
    except KGException as e:
        raise raise_http_exception(e)


@router.post("/path")
async def find_path(
    path_query: PathQuery,
    kg_service: KGService = Depends(get_kg_service)
):
    """查找两实体间的最短路径"""
    try:
        paths = kg_service.find_paths(
            source_id=path_query.source_id,
            target_id=path_query.target_id,
            max_depth=path_query.max_depth
        )
        # 将路径ID列表转换为实体列表
        result = []
        for path in paths:
            entities = []
            for eid in path:
                try:
                    entities.append(kg_service.get_entity(eid))
                except Exception:
                    pass
            if entities:
                result.append(entities)
        return result
    except KGException as e:
        raise raise_http_exception(e)


@router.post("/subgraph", response_model=GraphData)
async def get_subgraph(
    subgraph_query: SubGraphQuery,
    kg_service: KGService = Depends(get_kg_service)
):
    """获取子图"""
    try:
        return kg_service.get_subgraph(
            entity_ids=[subgraph_query.center_id],
            depth=subgraph_query.depth
        )
    except KGException as e:
        raise raise_http_exception(e)


@router.get("/statistics")
async def get_statistics(
    kg_service: KGService = Depends(get_kg_service)
):
    """获取图谱统计信息"""
    try:
        stats = kg_service.get_stats()
        try:
            from app.services.archive_service import get_archive_catalog
            stats["by_type"]["DOCUMENT"] = len(
                get_archive_catalog().list(limit=500)
            )
        except Exception:
            # Knowledge graph statistics remain useful even if the optional
            # vector store is unavailable.
            stats["by_type"].setdefault("DOCUMENT", 0)
        return stats
    except KGException as e:
        raise raise_http_exception(e)


@router.get("/quintuples")
async def get_quintuples(
    kg_service: KGService = Depends(get_kg_service)
):
    """获取五元组列表"""
    try:
        entities = kg_service.search_entities(limit=500)
        entity_map = {e.id: e for e in entities}
        relations = kg_service.get_all_relations()

        quintuples = []
        seen = set()
        for r in relations:
            key = (r.source_id, r.target_id, r.type.value if hasattr(r.type, 'value') else str(r.type))
            if key in seen:
                continue
            seen.add(key)

            source_name = entity_map.get(r.source_id, None)
            target_name = entity_map.get(r.target_id, None)
            if not source_name or not target_name:
                continue

            quintuples.append({
                "subject": source_name.name,
                "predicate": r.type.value if hasattr(r.type, 'value') else str(r.type),
                "object": target_name.name,
                "evidence_level": r.evidence_level.value if hasattr(r.evidence_level, 'value') else str(r.evidence_level),
                "confidence": r.confidence
            })

        by_relation = {}
        by_evidence = {}
        for q in quintuples:
            by_relation[q["predicate"]] = by_relation.get(q["predicate"], 0) + 1
            by_evidence[q["evidence_level"]] = by_evidence.get(q["evidence_level"], 0) + 1

        return {
            "quintuples": quintuples,
            "summary": {
                "total_tuples": len(quintuples),
                "by_relation": by_relation,
                "by_evidence_level": by_evidence
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
