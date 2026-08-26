// 四渡赤水知识图谱 - Neo4j Schema
// 用于初始化图数据库

// ========== 约束和索引 ==========

// 实体唯一性约束
CREATE CONSTRAINT entity_id_unique IF NOT EXISTS
FOR (e:Entity) REQUIRE e.id IS UNIQUE;

CREATE CONSTRAINT entity_name_idx IF NOT EXISTS
FOR (e:Entity) REQUIRE e.name IS UNIQUE;

// 关系唯一性约束
CREATE CONSTRAINT relation_id_unique IF NOT EXISTS
FOR ()-[r:RELATES]-() REQUIRE r.id IS UNIQUE;

// 属性索引
CREATE INDEX entity_type_idx IF NOT EXISTS
FOR (e:Entity) ON (e.type);

CREATE INDEX entity_confidence_idx IF NOT EXISTS
FOR (e:Entity) ON (e.confidence);

CREATE INDEX entity_evidence_level_idx IF NOT EXISTS
FOR (e:Entity) ON (e.evidence_level);

CREATE INDEX relation_type_idx IF NOT EXISTS
FOR ()-[r:RELATES]-() ON (r.relation_type);


// ========== 实体类型定义 ==========

// :Entity {id, name, type, properties, description, confidence, evidence_level, created_at, updated_at}

// Entity Type 枚举值:
// PERSON - 人物
// ORG - 组织
// EVENT - 事件
// LOCATION - 地点
// TIME - 时间
// DOCUMENT - 文献
// BATTLE - 战役
// ARMY - 军队
// DECISION - 决策


// ========== 关系类型定义 ==========

// :RELATES {id, relation_type, properties, description, confidence, evidence_level, evidence_ids, created_at}

// Relation Types:
// BELONGS_TO - 属于
// PARTICIPATED_IN - 参与
// LED_BY - 领导
// LOCATED_AT - 位于
// OCCURRED_AT - 发生于
// PRECEDED_BY - 先于
// FOLLOWED_BY - 紧随
// CAUSED - 导致
// TARGETED - 针对
// SUPPORTED - 支持
// OPPOSED - 反对
// COORDINATED - 协调
// COMMUNICATED - 通讯
// COMMANDED - 指挥
// DEPLOYED - 部署
// BATTLED - 交战


// ========== 示例数据 ==========

// 创建示例人物
CREATE (mao:Entity {
    id: 'person_001',
    name: '毛泽东',
    type: 'PERSON',
    properties: {
        birth_year: 1893,
        death_year: 1976,
        title: '中共中央总书记',
        military_rank: '最高军事指挥'
    },
    description: '中国共产党、中国人民解放军和中华人民共和国的主要缔造者和领导人',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

CREATE (zhou:Entity {
    id: 'person_002',
    name: '周恩来',
    type: 'PERSON',
    properties: {
        birth_year: 1898,
        death_year: 1976,
        title: '中央军委副主席'
    },
    description: '中国共产党和中华人民共和国主要领导人之一',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

CREATE (zhu:Entity {
    id: 'person_003',
    name: '朱德',
    type: 'PERSON',
    properties: {
        birth_year: 1886,
        death_year: 1976,
        title: '中央军委主席',
        military_rank: '元帅'
    },
    description: '中国共产党、中国人民解放军和中华人民共和国的主要缔造者和领导人之一',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

// 创建示例组织
CREATE (ccp:Entity {
    id: 'org_001',
    name: '中国工农红军',
    type: 'ARMY',
    properties: {
        established: 1930,
        disbanded: 1937
    },
    description: '中国共产党创建和领导的人民军队',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

CREATE (kmt:Entity {
    id: 'org_002',
    name: '国民党军',
    type: 'ARMY',
    properties: {
        type: 'National Revolutionary Army'
    },
    description: '中华民国国军',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

// 创建示例战役
CREATE (zunyi:Entity {
    id: 'battle_001',
    name: '遵义会议',
    type: 'EVENT',
    properties: {
        start_date: '1935-01-15',
        end_date: '1935-01-17',
        location: '贵州遵义'
    },
    description: '中国共产党历史上生死攸关的转折点',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

CREATE (four_crossing:Entity {
    id: 'battle_002',
    name: '四渡赤水',
    type: 'EVENT',
    properties: {
        start_date: '1935-01-19',
        end_date: '1935-05-09',
        duration: 111
    },
    description: '中央红军在长征途中四次渡过赤水河的战略性机动',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

// 创建示例地点
CREATE (chishui:Entity {
    id: 'loc_001',
    name: '赤水',
    type: 'LOCATION',
    properties: {
        river_length: 524,
        provinces: ['云南', '贵州', '四川']
    },
    description: '长江上游支流，红军四次渡过的河流',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

CREATE (zunyi_city:Entity {
    id: 'loc_002',
    name: '遵义',
    type: 'LOCATION',
    properties: {
        location: '贵州北部',
        coordinates: [106.9, 27.5]
    },
    description: '贵州省地级市，遵义会议召开地',
    confidence: 1.0,
    evidence_level: 'A',
    created_at: datetime(),
    updated_at: datetime()
})

// ========== 创建关系 ==========

// 人物关系
CREATE (mao)-[:RELATES {
    id: 'rel_001',
    relation_type: 'LEAD',
    properties: {role: '主要决策者'},
    description: '毛泽东是四渡赤水的主要策划者和指挥者',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(four_crossing)

CREATE (zunyi)-[:RELATES {
    id: 'rel_002',
    relation_type: 'PRECEDED_BY',
    properties: {},
    description: '遵义会议确立了毛泽东的领导地位',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(four_crossing)

CREATE (mao)-[:RELATES {
    id: 'rel_003',
    relation_type: 'ATTENDED',
    properties: {role: '参与者'},
    description: '毛泽东参加遵义会议',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(zunyi)

CREATE (zhou)-[:RELATES {
    id: 'rel_004',
    relation_type: 'ATTENDED',
    properties: {role: '参与者'},
    description: '周恩来参加遵义会议',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(zunyi)

CREATE (zhu)-[:RELATES {
    id: 'rel_005',
    relation_type: 'ATTENDED',
    properties: {role: '参与者'},
    description: '朱德参加遵义会议',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(zunyi)

// 组织关系
CREATE (ccp)-[:RELATES {
    id: 'rel_006',
    relation_type: 'COMMANDED',
    properties: {},
    description: '中国工农红军执行四渡赤水',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(four_crossing)

CREATE (four_crossing)-[:RELATES {
    id: 'rel_007',
    relation_type: 'OPPUSED',
    properties: {},
    description: '四渡赤水期间与国民党军交战',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(kmt)

// 地点关系
CREATE (four_crossing)-[:RELATES {
    id: 'rel_008',
    relation_type: 'LOCATED_AT',
    properties: {times: 4},
    description: '四渡赤水发生在赤水河流域',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(chishui)

CREATE (zunyi)-[:RELATES {
    id: 'rel_009',
    relation_type: 'LOCATED_AT',
    properties: {},
    description: '遵义会议在遵义市召开',
    confidence: 1.0,
    evidence_level: 'A',
    evidence_ids: [],
    created_at: datetime()
}]->(zunyi_city)


// ========== 查询示例 ==========

// 查看所有人物
// MATCH (e:Entity {type: 'PERSON'}) RETURN e;

// 查看所有战役
// MATCH (e:Entity {type: 'EVENT'}) RETURN e;

// 查看实体关系
// MATCH (e:Entity {name: '毛泽东'})-[r]-(related) RETURN e, r, related;

// 查找两实体间的最短路径
// MATCH path = shortestPath((a:Entity {name: '毛泽东'})-[*]-(b:Entity {name: '蒋介石'})) RETURN path;
