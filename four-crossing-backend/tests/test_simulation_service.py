from types import SimpleNamespace

from app.services.ai_simulation_service import SimulationService


def test_event_context_uses_search_result_models():
    class MissingKnowledgeGraph:
        def get_entity(self, _event_id):
            raise LookupError

    class SearchResults:
        def search(self, _query):
            return [
                SimpleNamespace(
                    archive=SimpleNamespace(title="军委电报"),
                    matched_chunks=["红军决定从太平渡、二郎滩东渡赤水。"],
                )
            ]

    service = SimulationService.__new__(SimulationService)
    service._kg_service = MissingKnowledgeGraph()
    service._rag_service = SearchResults()

    context = service._get_event_context("二渡赤水")

    assert "军委电报" in context
    assert "太平渡" in context


def test_build_evidence_context_resolves_scenario_and_combines_kg_and_rag():
    class FakeEntity:
        def __init__(self, entity_id, name, entity_type="EVENT", description=""):
            self.id = entity_id
            self.name = name
            self.type = SimpleNamespace(value=entity_type)
            self.description = description

    class FakeRelation:
        source_id = "event_fourth_cross"
        target_id = "loc_taiping"
        type = SimpleNamespace(value="CROSSED")
        confidence = 0.9
        evidence_level = SimpleNamespace(value="B")

    class FakeKG:
        def get_entity(self, entity_id):
            if entity_id == "event_fourth_cross":
                return FakeEntity("event_fourth_cross", "四渡赤水", description="跳出敌军包围圈")
            if entity_id == "loc_taiping":
                return FakeEntity("loc_taiping", "太平渡", entity_type="LOCATION")
            raise LookupError(entity_id)

        def search_entities(self, query, entity_type, limit):
            assert query == "四渡赤水"
            return [self.get_entity("event_fourth_cross")]

        def get_relations(self, event_id):
            assert event_id == "event_fourth_cross"
            return [FakeRelation()]

    class FakeRAG:
        def search(self, query):
            assert "四渡赤水" in query.query
            return [
                SimpleNamespace(
                    archive=SimpleNamespace(
                        id="arc-a001",
                        title="朱德行动部署电报",
                        source="红军电报",
                        source_type=SimpleNamespace(value="TELEGRAM"),
                        metadata={"evidence_level": "A"},
                    ),
                    matched_chunks=["红军秘密、迅速、坚决出敌不备折而东向。"],
                    relevance_score=0.91,
                )
            ]

    service = SimulationService.__new__(SimulationService)
    service._kg_service = FakeKG()
    service._rag_service = FakeRAG()

    context = service.build_evidence_context(
        scenario_id="siciguoshui",
        question="如果不四渡赤水会怎样？",
        event_name="四渡赤水",
        date="1935-03-21",
    )

    assert context["event"]["id"] == "event_fourth_cross"
    assert context["kg_facts"][0]["object"] == "太平渡"
    assert context["evidence_chain"][0]["source_type"] == "A"
    assert "朱德行动部署电报" in context["context"]
