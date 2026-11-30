from pathlib import Path

from src.legal_contract_assistant.rag_demo import (
    RagDemoConfig,
    RagDemoStatuteRetriever,
    export_statute_markdown_sources,
    ingest_markdown_sources,
    search_rag_statutes,
)
from src.legal_contract_assistant.statute_cache import ContractStatuteCache
from src.legal_contract_assistant.statutes import StatuteArticle


class FakeEmbeddingClient:
    def embed(self, text: str) -> tuple[float, ...]:
        if "修繕" in text:
            return (1.0, 0.0)
        if "工資" in text:
            return (0.0, 1.0)
        return (0.5, 0.5)


def test_export_ingest_and_search_rag_statutes(tmp_path: Path) -> None:
    cache = ContractStatuteCache(tmp_path / "statutes.db")
    cache.initialize(seed=False)
    cache.upsert_many(
        [
            StatuteArticle(
                law_name="民法",
                pcode="B0000001",
                article_no="1",
                text="出租人應負責租賃物修繕。",
                source_url="https://example.test/civil/1",
                contract_types=("lease",),
                topics=("repair",),
            ),
            StatuteArticle(
                law_name="勞動基準法",
                pcode="N0030001",
                article_no="2",
                text="雇主應依法給付工資。",
                source_url="https://example.test/labor/2",
                contract_types=("labor",),
                topics=("wage",),
            ),
        ]
    )

    source_dir = tmp_path / "rag_sources" / "statutes"
    paths = export_statute_markdown_sources(cache=cache, source_dir=source_dir)

    assert len(paths) >= 2
    assert any("修繕" in path.read_text(encoding="utf-8") for path in paths)

    config = RagDemoConfig(source_dir=source_dir, vector_db_path=tmp_path / "rag.db")
    count = ingest_markdown_sources(config=config, embedding_client=FakeEmbeddingClient())

    assert count >= 2

    results = search_rag_statutes(
        "租賃修繕",
        config=config,
        embedding_client=FakeEmbeddingClient(),
        limit=1,
    )

    assert len(results) == 1
    assert results[0].law_name == "民法"
    assert results[0].article_no == "1"


def test_rag_demo_retriever_returns_candidate_article_shape(tmp_path: Path) -> None:
    cache = ContractStatuteCache(tmp_path / "statutes.db")
    cache.initialize(seed=False)
    cache.upsert(
        StatuteArticle(
            law_name="民法",
            pcode="B0000001",
            article_no="1",
            text="出租人應負責租賃物修繕。",
            source_url="https://example.test/civil/1",
            contract_types=("lease",),
            topics=("repair",),
        )
    )
    source_dir = tmp_path / "rag_sources" / "statutes"
    export_statute_markdown_sources(cache=cache, source_dir=source_dir)
    config = RagDemoConfig(source_dir=source_dir, vector_db_path=tmp_path / "rag.db")
    ingest_markdown_sources(config=config, embedding_client=FakeEmbeddingClient())

    retriever = RagDemoStatuteRetriever(
        config=config,
        embedding_client=FakeEmbeddingClient(),
    )
    result = retriever.retrieve_candidate_articles(
        "房屋租賃契約約定修繕責任。",
        contract_mode="lease",
        limit=3,
    )

    assert result["retrieval_mode"] == "rag_demo"
    assert result["articles"][0]["law_name"] == "民法"
    assert result["articles"][0]["source_type"] == "statute"
    assert result["articles"][0]["match_reason"] == "rag_vector_similarity"
