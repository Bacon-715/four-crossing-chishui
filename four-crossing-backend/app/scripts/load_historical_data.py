"""四渡赤水史料数据加载脚本

将历史档案加载到知识图谱，从内容中提取实体。
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

from pathlib import Path
from datetime import datetime
import uuid
import json
import re

from app.config import get_settings
from app.services.sqlite_kg_service import KGService
from app.models.graph import Entity, EntityType, EvidenceLevel, Relation, RelationType


# 史料分类映射
EVIDENCE_LEVEL_MAP = {
    "1-国民党追堵档案": EvidenceLevel.C,
    "2-红军电报与文献": EvidenceLevel.A,
    "3-蒋介石日记与国方视角": EvidenceLevel.B,
    "4-共产国际档案": EvidenceLevel.A,
    "5-地方纪念馆与实物": EvidenceLevel.C,
    "6-学术研究与论文": EvidenceLevel.D,
    "7-回忆录与亲历记": EvidenceLevel.D,
    "8-综合参考": EvidenceLevel.E,
}

# 预定义实体（核心实体）
CORE_ENTITIES = {
    # 事件
    "event_zunyi_conf": {"name": "遵义会议", "type": EntityType.EVENT, "date": "1935-01-15", "desc": "中共中央政治局扩大会议，确立毛泽东领导地位"},
    "event_first_cross": {"name": "一渡赤水", "type": EntityType.EVENT, "date": "1935-01-29", "desc": "红军一渡赤水，西进川南"},
    "event_tucheng": {"name": "土城战役", "type": EntityType.EVENT, "date": "1935-01-28", "desc": "青杠坡战斗，土城未克，转向西渡赤水"},
    "event_second_cross": {"name": "二渡赤水", "type": EntityType.EVENT, "date": "1935-02-18", "desc": "红军二渡赤水，回师黔北，取得娄山关大捷"},
    "event_loushan": {"name": "娄山关战役", "type": EntityType.EVENT, "date": "1935-02-25", "desc": "红军攻克娄山关，再占遵义"},
    "event_third_cross": {"name": "三渡赤水", "type": EntityType.EVENT, "date": "1935-03-16", "desc": "红军三渡赤水，摆出北渡长江姿态，诱敌向西"},
    "event_fourth_cross": {"name": "四渡赤水", "type": EntityType.EVENT, "date": "1935-03-21", "desc": "红军四渡赤水，跳出敌军包围圈"},
    "event_nandu_wujiang": {"name": "南渡乌江", "type": EntityType.EVENT, "date": "1935-03-29", "desc": "红军南渡乌江，直插贵阳，迫蒋调滇军入黔"},
    "event_xishui": {"name": "西渡赤水", "type": EntityType.EVENT, "date": "1935-01-29", "desc": "土城战役后红军西渡赤水"},
    "event_youxi": {"name": "佯攻贵阳", "type": EntityType.EVENT, "date": "1935-04-02", "desc": "红军佯攻贵阳，迫使蒋介石调滇军增援"},
    "event_guizhou": {"name": "进军云南", "type": EntityType.EVENT, "date": "1935-04-08", "desc": "红军跳出包围圈，进军云南"},
    # 人物
    "person_maozedong": {"name": "毛泽东", "type": EntityType.PERSON, "desc": "中共中央领导，红军总政治委员，四渡赤水主要指挥者"},
    "person_zhude": {"name": "朱德", "type": EntityType.PERSON, "desc": "中革军委主席，红军总司令"},
    "person_zhouenlai": {"name": "周恩来", "type": EntityType.PERSON, "desc": "中共中央副主席，军事三人组成员"},
    "person_bojun": {"name": "博古", "type": EntityType.PERSON, "desc": "中共中央总书记（遵义会议前）"},
    "person_lide": {"name": "李德", "type": EntityType.PERSON, "desc": "共产国际军事顾问，遵义会议前军事指挥"},
    "person_jiangjieshi": {"name": "蒋介石", "type": EntityType.PERSON, "desc": "国民党总司令，围剿红军"},
    "person_xuxiang": {"name": "徐向前", "type": EntityType.PERSON, "desc": "红四方面军总指挥"},
    "person_linbiao": {"name": "林彪", "type": EntityType.PERSON, "desc": "红一军团军团长"},
    "person_pengdehuai": {"name": "彭德怀", "type": EntityType.PERSON, "desc": "红三军团军团长"},
    "person_zhuhe": {"name": "朱鹤（郭勋祺）", "type": EntityType.PERSON, "desc": "川军教导师长，土城战役敌军指挥官"},
    # 地点
    "loc_zunyi": {"name": "遵义", "type": EntityType.LOCATION, "desc": "贵州省遵义市，黔北重镇"},
    "loc_tucheng": {"name": "土城", "type": EntityType.LOCATION, "desc": "贵州省习水县土城镇"},
    "loc_chishui": {"name": "赤水", "type": EntityType.LOCATION, "desc": "贵州省赤水市，长江上游支流"},
    "loc_taiping": {"name": "太平渡", "type": EntityType.LOCATION, "desc": "四川省古蔺县太平镇，赤水渡口"},
    "loc_erlangtan": {"name": "二郎滩", "type": EntityType.LOCATION, "desc": "四川省古蔺县二郎镇，赤水渡口"},
    "loc_wujiang": {"name": "乌江", "type": EntityType.LOCATION, "desc": "贵州省乌江天险"},
    "loc_maotai": {"name": "茅台", "type": EntityType.LOCATION, "desc": "贵州省仁怀市茅台镇，三渡赤水渡口"},
    "loc_yuexi": {"name": "越西", "type": EntityType.LOCATION, "desc": "四川省越西县"},
    "loc_dading": {"name": "大定", "type": EntityType.LOCATION, "desc": "贵州省大方县"},
    "loc_panzhou": {"name": "盘县", "type": EntityType.LOCATION, "desc": "贵州省盘县"},
    "loc_xifeng": {"name": "息烽", "type": EntityType.LOCATION, "desc": "贵州省息烽县"},
    "loc_guiyang": {"name": "贵阳", "type": EntityType.LOCATION, "desc": "贵州省省会"},
    "loc_kunming": {"name": "昆明", "type": EntityType.LOCATION, "desc": "云南省省会"},
    "loc_luzhou": {"name": "泸州", "type": EntityType.LOCATION, "desc": "四川省泸州市，长江沿岸"},
    "loc_jiangyou": {"name": "会理", "type": EntityType.LOCATION, "desc": "四川省会理县"},
    # 组织
    "org_redarmy": {"name": "红一方面军", "type": EntityType.ORGANIZATION, "desc": "中国工农红军第一方面军"},
    "org_kmt": {"name": "国民党军", "type": EntityType.ORGANIZATION, "desc": "国民党军队"},
    "org_ccp": {"name": "中国共产党", "type": EntityType.ORGANIZATION, "desc": "中国共产党"},
    "org_4tharmy": {"name": "红四方面军", "type": EntityType.ORGANIZATION, "desc": "中国工农红军第四方面军"},
    "org_xunjifeng": {"name": "川军", "type": EntityType.ORGANIZATION, "desc": "四川军阀部队"},
    "org_wujun": {"name": "吴忠纵队", "type": EntityType.ORGANIZATION, "desc": "国民党追剿部队"},
}


def load_archive_files(archives_dir: Path) -> list[dict]:
    """从目录加载所有档案文件"""
    archives = []
    
    for category_dir in archives_dir.iterdir():
        if not category_dir.is_dir() or category_dir.name.startswith("."):
            continue
        
        category_name = category_dir.name
        evidence_level = EVIDENCE_LEVEL_MAP.get(category_name, EvidenceLevel.E)
        
        for md_file in category_dir.glob("*.md"):
            try:
                content = md_file.read_text(encoding='utf-8')
                if len(content) < 100:
                    continue
                
                title = content.split('\n')[0].replace('#', '').strip()
                if not title:
                    title = md_file.stem
                
                archive = {
                    "id": f"archive_{uuid.uuid4().hex[:12]}",
                    "title": title,
                    "content": content,
                    "source": category_name,
                    "evidence_level": evidence_level.value if hasattr(evidence_level, 'value') else evidence_level,
                    "category": category_name,
                    "file": str(md_file.name)
                }
                archives.append(archive)
                print(f"  + {title[:50]}...")
                
            except Exception as e:
                print(f"  ! {md_file.name}: {e}")
    
    return archives


def extract_entities_from_content(archives: list[dict]) -> set:
    """从档案内容中提取额外实体"""
    extracted = set()
    
    for archive in archives:
        content = archive.get("content", "")
        
        # 提取日期格式：1935年X月X日
        dates = re.findall(r'1935年\d+月\d+日', content)
        for date in dates:
            match = re.match(r'(\d+)年(\d+)月(\d+)日', date)
            if match:
                year, month, day = match.groups()
                extracted.add(f"date_{year}_{month.zfill(2)}_{day.zfill(2)}")
        
        # 提取关键地点
        location_patterns = [
            r'渡过赤水', r'渡过乌江', r'茅台渡', r'太平渡', r'二郎滩',
            r'娄山关', r'遵义', r'贵阳', r'昆明', r'会理', r'土城',
            r'鲁班场', r'白腊坎', r'扎西', r'威信'
        ]
        for pattern in location_patterns:
            if re.search(pattern, content):
                extracted.add(pattern.replace(r'\d+', '').replace('渡过', '').replace('渡', ''))
    
    return extracted


def create_kg_entities(kg_service: KGService):
    """创建知识图谱实体"""
    
    print("\n创建核心知识图谱实体...")
    created = 0
    
    for entity_id, info in CORE_ENTITIES.items():
        try:
            entity = Entity(
                id=entity_id,
                name=info["name"],
                type=info["type"],
                properties={"date": info.get("date", "")},
                description=info.get("desc", ""),
                confidence=0.95,
                evidence_level=EvidenceLevel.B
            )
            kg_service.create_entity(entity)
            created += 1
        except Exception as ex:
            pass  # 已存在则跳过
    
    print(f"  已创建/更新 {created} 个核心实体")


def create_kg_relations(kg_service: KGService):
    """创建知识图谱关系"""
    
    relations = [
        # 人物领导关系
        ("rel_001", "person_maozedong", "LEAD", "event_zunyi_conf"),
        ("rel_002", "person_maozedong", "LEAD", "event_fourth_cross"),
        ("rel_003", "person_zhude", "COMMANDED", "event_fourth_cross"),
        ("rel_004", "person_zhouenlai", "MEMBER_OF", "event_zunyi_conf"),
        ("rel_005", "person_bojun", "MEMBER_OF", "event_zunyi_conf"),
        
        # 时间顺序关系
        ("rel_010", "event_zunyi_conf", "LEADS_TO", "event_tucheng"),
        ("rel_011", "event_tucheng", "LEADS_TO", "event_xishui"),
        ("rel_012", "event_xishui", "LEADS_TO", "event_second_cross"),
        ("rel_013", "event_second_cross", "LEADS_TO", "event_loushan"),
        ("rel_014", "event_loushan", "LEADS_TO", "event_third_cross"),
        ("rel_015", "event_third_cross", "LEADS_TO", "event_fourth_cross"),
        ("rel_016", "event_fourth_cross", "LEADS_TO", "event_nandu_wujiang"),
        ("rel_017", "event_nandu_wujiang", "LEADS_TO", "event_youxi"),
        ("rel_018", "event_youxi", "LEADS_TO", "event_guizhou"),
        
        # 地点关系
        ("rel_020", "event_zunyi_conf", "HAPPENED_AT", "loc_zunyi"),
        ("rel_021", "event_tucheng", "HAPPENED_AT", "loc_tucheng"),
        ("rel_022", "event_fourth_cross", "CROSSED", "loc_taiping"),
        ("rel_023", "event_fourth_cross", "CROSSED", "loc_erlangtan"),
        ("rel_024", "event_third_cross", "CROSSED", "loc_maotai"),
        ("rel_025", "event_nandu_wujiang", "CROSSED", "loc_wujiang"),
        ("rel_026", "event_youxi", "HAPPENED_AT", "loc_guiyang"),
        ("rel_027", "event_guizhou", "HAPPENED_AT", "loc_kunming"),
        
        # 军事组织关系
        ("rel_030", "org_redarmy", "EXECUTED", "event_fourth_cross"),
        ("rel_031", "org_kmt", "PURSUED", "event_fourth_cross"),
        ("rel_032", "person_maozedong", "MEMBER_OF", "org_ccp"),
        ("rel_033", "person_zhude", "MEMBER_OF", "org_ccp"),
        ("rel_034", "person_zhouenlai", "MEMBER_OF", "org_ccp"),
        ("rel_035", "person_jiangjieshi", "COMMANDED", "org_kmt"),
        
        # 关键战役指挥
        ("rel_040", "person_maozedong", "COMMANDED", "org_redarmy"),
        ("rel_041", "person_zhude", "COMMANDED", "org_redarmy"),
        ("rel_042", "person_pengdehuai", "COMMANDED", "org_redarmy"),
        ("rel_043", "person_linbiao", "COMMANDED", "org_redarmy"),
        
        # 敌军关系
        ("rel_050", "org_xunjifeng", "ATTACKED", "event_tucheng"),
        ("rel_051", "person_zhuhe", "COMMANDED", "org_xunjifeng"),
        
        # 四方面军关系
        ("rel_060", "org_4tharmy", "COORDINATED", "org_redarmy"),
        ("rel_061", "person_xuxiang", "COMMANDED", "org_4tharmy"),
    ]
    
    print("\n创建知识图谱关系...")
    created = 0
    for rel_id, source_id, rel_type, target_id in relations:
        try:
            relation = Relation(
                id=rel_id,
                source_id=source_id,
                target_id=target_id,
                type=RelationType(rel_type),
                properties={},
                confidence=0.9,
                evidence_level=EvidenceLevel.B
            )
            kg_service.create_relation(relation)
            created += 1
        except Exception as ex:
            pass  # 已存在则跳过
    
    print(f"  已创建/更新 {created} 个关系")


def main():
    print("=" * 60)
    print("四渡赤水史料数据加载")
    print("=" * 60)
    
    archives_dir = Path(__file__).parent.parent.parent.parent / "四渡赤水史料"
    
    if not archives_dir.exists():
        print(f"错误: 史料目录不存在: {archives_dir}")
        return
    
    # 加载档案文件
    print("\n[1/3] 加载档案文件...")
    archives = load_archive_files(archives_dir)
    print(f"\n共加载 {len(archives)} 个档案")
    
    # 创建知识图谱
    print("\n[2/3] 创建知识图谱...")
    try:
        kg_service = KGService()
        create_kg_entities(kg_service)
        create_kg_relations(kg_service)
        stats = kg_service.get_stats()
        print(f"\n知识图谱统计: {stats}")
    except Exception as e:
        print(f"  ! 知识图谱创建失败: {e}")
    
    print("\n[3/3] 从档案提取额外实体...")
    extra = extract_entities_from_content(archives)
    print(f"  从档案提取了 {len(extra)} 个额外实体标记")
    
    print("\n" + "=" * 60)
    print("数据加载完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
