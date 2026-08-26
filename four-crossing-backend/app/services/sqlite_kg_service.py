"""基于SQLite的知识图谱服务

替代Neo4j，实现持久化的五元组图谱存储。
"""
import sqlite3
from typing import Optional, Any
from pathlib import Path
from datetime import datetime, timezone
import json

from app.config import get_settings
from app.core.exceptions import EntityNotFoundError, RelationNotFoundError, KGException
from app.models.graph import (
    Entity, Relation, GraphData, EntityType,
    EvidenceLevel, PathQuery, SubGraphQuery, RelationType
)


class KGService:
    """知识图谱服务 - SQLite实现"""
    
    def __init__(self):
        self._settings = get_settings()
        self._db_path = self._settings.data_dir / "knowledge_graph.db"
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(str(self._db_path))
        conn.row_factory = sqlite3.Row
        return conn
    
    def _init_db(self):
        """初始化数据库表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 实体表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS entities (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                properties TEXT,
                description TEXT,
                confidence REAL DEFAULT 1.0,
                evidence_level TEXT DEFAULT 'E',
                created_at TEXT,
                updated_at TEXT
            )
        """)
        
        # 关系表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS relations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                type TEXT NOT NULL,
                properties TEXT,
                confidence REAL DEFAULT 1.0,
                evidence_level TEXT DEFAULT 'E',
                created_at TEXT,
                FOREIGN KEY (source_id) REFERENCES entities(id),
                FOREIGN KEY (target_id) REFERENCES entities(id)
            )
        """)
        
        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(name)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relations_source ON relations(source_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_relations_target ON relations(target_id)")
        
        conn.commit()
        conn.close()
    
    def close(self):
        """关闭连接（SQLite无需显式关闭）"""
        pass
    
    def execute_query(self, query: str, params: dict = None) -> list[dict]:
        """执行查询（简化实现）"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params or {})
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def execute_write(self, query: str, params: dict = None) -> dict:
        """执行写操作"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params or {})
        conn.commit()
        counters = {
            "nodes_created": cursor.rowcount,
            "properties_set": cursor.rowcount
        }
        conn.close()
        return counters
    
    # ========== 实体操作 ==========
    
    def create_entity(self, entity: Entity) -> Entity:
        """创建实体"""
        query = """
        INSERT OR REPLACE INTO entities 
        (id, name, type, properties, description, confidence, evidence_level, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        now = datetime.now(timezone.utc).isoformat()
        self.execute_write(query, (
            entity.id,
            entity.name,
            entity.type.value if hasattr(entity.type, 'value') else entity.type,
            json.dumps(entity.properties, ensure_ascii=False),
            entity.description,
            entity.confidence,
            entity.evidence_level.value if hasattr(entity.evidence_level, 'value') else entity.evidence_level,
            now,
            now
        ))
        return entity
    
    def get_entity(self, entity_id: str) -> Entity:
        """获取实体"""
        query = "SELECT * FROM entities WHERE id = ?"
        results = self.execute_query(query, (entity_id,))
        
        if not results:
            raise EntityNotFoundError(entity_id)
        
        return self._parse_entity(results[0])
    
    def _parse_entity(self, row: dict) -> Entity:
        """解析实体数据"""
        properties = json.loads(row["properties"]) if row["properties"] else {}
        return Entity(
            id=row["id"],
            name=row["name"],
            type=EntityType(row["type"]),
            properties=properties,
            description=row["description"],
            confidence=row["confidence"] or 1.0,
            evidence_level=EvidenceLevel(row["evidence_level"] or "E")
        )
    
    def update_entity(self, entity_id: str, updates: dict) -> Entity:
        """更新实体"""
        query = """
        UPDATE entities 
        SET properties = COALESCE(?, properties),
            description = COALESCE(?, description),
            confidence = COALESCE(?, confidence),
            updated_at = ?
        WHERE id = ?
        """
        now = datetime.now(timezone.utc).isoformat()
        
        props = updates.pop("properties", None)
        if props:
            props = json.dumps(props, ensure_ascii=False)
        
        self.execute_write(query, (
            props,
            updates.get("description"),
            updates.get("confidence"),
            now,
            entity_id
        ))
        
        return self.get_entity(entity_id)
    
    def delete_entity(self, entity_id: str) -> bool:
        """删除实体及其关系"""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM relations WHERE source_id = ? OR target_id = ?", (entity_id, entity_id))
        cursor.execute("DELETE FROM entities WHERE id = ?", (entity_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted
    
    def search_entities(
        self,
        query: str = None,
        entity_type: EntityType = None,
        limit: int = 20
    ) -> list[Entity]:
        """搜索实体"""
        sql = "SELECT * FROM entities WHERE 1=1"
        params = {}
        
        if query:
            sql += " AND (name LIKE :query OR description LIKE :query)"
            params["query"] = f"%{query}%"
        
        if entity_type:
            sql += " AND type = :type"
            params["type"] = entity_type.value if hasattr(entity_type, 'value') else entity_type
        
        sql += " LIMIT :limit"
        params["limit"] = limit
        
        results = self.execute_query(sql, params)
        return [self._parse_entity(row) for row in results]
    
    def get_entities_by_type(self, entity_type: EntityType) -> list[Entity]:
        """按类型获取实体"""
        return self.search_entities(entity_type=entity_type, limit=100)
    
    # ========== 关系操作 ==========
    
    def create_relation(self, relation: Relation) -> Relation:
        """创建关系"""
        query = """
        INSERT INTO relations 
        (source_id, target_id, type, properties, confidence, evidence_level, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        now = datetime.now(timezone.utc).isoformat()
        params = (
            relation.source_id,
            relation.target_id,
            relation.type.value if hasattr(relation.type, 'value') else relation.type,
            json.dumps(relation.properties, ensure_ascii=False),
            relation.confidence,
            relation.evidence_level.value if hasattr(relation.evidence_level, 'value') else relation.evidence_level,
            now
        )
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        relation.id = str(cursor.lastrowid)
        conn.close()
        return relation
    
    def get_relations(self, entity_id: str) -> list[Relation]:
        """获取实体的所有关系"""
        query = """
        SELECT * FROM relations 
        WHERE source_id = :id OR target_id = :id
        """
        results = self.execute_query(query, {"id": entity_id})
        return [self._parse_relation(row) for row in results]
    
    def _parse_relation(self, row: dict) -> Relation:
        """解析关系数据"""
        return Relation(
            id=str(row["id"]),
            source_id=row["source_id"],
            target_id=row["target_id"],
            type=RelationType(row["type"]),
            properties=json.loads(row["properties"]) if row["properties"] else {},
            confidence=row["confidence"] or 1.0,
            evidence_level=EvidenceLevel(row["evidence_level"] or "E")
        )
    
    def get_relation_between(self, source_id: str, target_id: str) -> Optional[Relation]:
        """获取两个实体间的关系"""
        query = """
        SELECT * FROM relations
        WHERE source_id = ? AND target_id = ?
        LIMIT 1
        """
        results = self.execute_query(query, (source_id, target_id))
        if results:
            return self._parse_relation(results[0])
        return None

    def get_all_relations(self) -> list[Relation]:
        """获取所有关系"""
        query = "SELECT * FROM relations"
        results = self.execute_query(query)
        return [self._parse_relation(row) for row in results]
    
    def delete_relation(self, relation_id: str) -> bool:
        """删除关系"""
        query = "DELETE FROM relations WHERE id = ?"
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (relation_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        return deleted
    
    # ========== 图查询 ==========
    
    def get_graph_data(self, limit: int = 100) -> GraphData:
        """获取完整图数据"""
        entities = self.search_entities(limit=limit)
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM relations LIMIT ?", (limit,))
        relations = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return GraphData(
            entities=entities,
            relations=[self._parse_relation(row) for row in relations],
            total_entities=len(entities),
            total_relations=len(relations)
        )
    
    def find_paths(self, source_id: str, target_id: str, max_depth: int = 3) -> list[list[str]]:
        """查找两点间的路径（BFS）"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        visited = {source_id}
        queue = [(source_id, [source_id])]
        paths = []
        
        while queue and len(paths) < 10:
            current, path = queue.pop(0)
            
            if len(path) > max_depth:
                continue
            
            if current == target_id:
                paths.append(path)
                continue
            
            cursor.execute(
                "SELECT target_id FROM relations WHERE source_id = ?",
                (current,)
            )
            for row in cursor.fetchall():
                nid = row["target_id"]
                if nid not in visited:
                    visited.add(nid)
                    queue.append((nid, path + [nid]))
            
            cursor.execute(
                "SELECT source_id FROM relations WHERE target_id = ?",
                (current,)
            )
            for row in cursor.fetchall():
                nid = row["source_id"]
                if nid not in visited:
                    visited.add(nid)
                    queue.append((nid, path + [nid]))
        
        conn.close()
        return paths
    
    def get_subgraph(self, entity_ids: list[str], depth: int = 1) -> GraphData:
        """获取子图"""
        entities = []
        relations = []
        
        for eid in entity_ids:
            try:
                entities.append(self.get_entity(eid))
            except:
                pass
        
        for eid in entity_ids:
            try:
                rels = self.get_relations(eid)
                for rel in rels:
                    if rel not in relations:
                        relations.append(rel)
                    try:
                        other = self.get_entity(rel.target_id if rel.source_id == eid else rel.source_id)
                        if other not in entities:
                            entities.append(other)
                    except:
                        pass
            except:
                pass
        
        return GraphData(
            entities=entities,
            relations=relations,
            total_entities=len(entities),
            total_relations=len(relations)
        )
    
    def get_stats(self) -> dict[str, Any]:
        """获取统计信息"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) as count FROM entities")
        entity_count = cursor.fetchone()["count"]
        
        cursor.execute("SELECT COUNT(*) as count FROM relations")
        relation_count = cursor.fetchone()["count"]
        
        cursor.execute("SELECT type, COUNT(*) as count FROM entities GROUP BY type")
        by_type = {row["type"]: row["count"] for row in cursor.fetchall()}
        
        conn.close()
        
        return {
            "total_entities": entity_count,
            "total_relations": relation_count,
            "by_type": by_type
        }


# 全局服务实例
_kg_service: Optional[KGService] = None


def get_kg_service() -> KGService:
    """获取知识图谱服务实例"""
    global _kg_service
    if _kg_service is None:
        _kg_service = KGService()
    return _kg_service
