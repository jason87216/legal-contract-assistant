"""Local RAG demo pipeline backed by statute markdown and SQLite vectors."""

from __future__ import annotations

import argparse
import json
import math
import re
import sqlite3
import urllib.error
import urllib.request
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .statute_cache import ContractStatuteCache
from .statute_tools import extract_contract_keywords
from .statutes import StatuteArticle

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE_DIR = PROJECT_ROOT / "demo_data" / "rag_sources" / "statutes"
DEFAULT_VECTOR_DB_PATH = PROJECT_ROOT / "demo_data" / "rag_demo.db"
DEFAULT_EMBEDDING_BASE_URL = "http://127.0.0.1:18083/v1"
DEFAULT_EMBEDDING_MODEL = "local-embedding"
DEFAULT_EMBEDDING_API_KEY = "sk-no-key-required"


@dataclass(frozen=True)
class RagDemoConfig:
    source_dir: Path = DEFAULT_SOURCE_DIR
    vector_db_path: Path = DEFAULT_VECTOR_DB_PATH
    embedding_base_url: str = DEFAULT_EMBEDDING_BASE_URL
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    embedding_api_key: str = DEFAULT_EMBEDDING_API_KEY


@dataclass(frozen=True)
class RagChunk:
    law_name: str
    article_no: str
    text: str
    source_url: str
    contract_types: tuple[str, ...]
    topics: tuple[str, ...]
    source_path: str
    embedding: tuple[float, ...]
    score: float = 0.0

    def to_candidate_article(self) -> dict[str, Any]:
        return {
            "law_name": self.law_name,
            "article_no": self.article_no,
            "citation": f"{self.law_name} 第{self.article_no}條",
            "text": self.text,
            "source_url": self.source_url,
            "contract_types": list(self.contract_types),
            "topics": list(self.topics),
            "score": round(self.score, 6),
            "match_reason": "rag_vector_similarity",
            "source_type": "statute",
            "source_path": self.source_path,
        }


class LocalEmbeddingClient:
    def __init__(
        self,
        *,
        base_url: str = DEFAULT_EMBEDDING_BASE_URL,
        model: str = DEFAULT_EMBEDDING_MODEL,
        api_key: str = DEFAULT_EMBEDDING_API_KEY,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    def embed(self, text: str) -> tuple[float, ...]:
        body = json.dumps(
            {"model": self.model, "input": [text]},
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/embeddings",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError("本地 embedding 模型連不上，請先確認模型服務已啟動。") from exc

        try:
            values = payload["data"][0]["embedding"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("本地 embedding 模型回傳格式無法解析。") from exc
        return tuple(float(value) for value in values)


def export_statute_markdown_sources(
    cache: ContractStatuteCache | None = None,
    source_dir: Path | str = DEFAULT_SOURCE_DIR,
) -> list[Path]:
    cache = cache or ContractStatuteCache()
    cache.initialize()
    target_dir = Path(source_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    articles_by_law: dict[str, list[StatuteArticle]] = {}
    for article in cache.list_articles():
        articles_by_law.setdefault(article.law_name, []).append(article)

    written: list[Path] = []
    for law_name, articles in sorted(articles_by_law.items()):
        path = target_dir / f"{_slug(law_name)}.md"
        lines = [
            f"# {law_name}法條展示來源",
            "",
            "本文件由現有法條快取產生，可查看、可重建，不作為手動維護資料。",
            "",
        ]
        for article in sorted(articles, key=lambda item: item.article_no):
            lines.extend(_article_to_markdown(article))
        path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        written.append(path)
    return written


def ingest_markdown_sources(
    *,
    config: RagDemoConfig = RagDemoConfig(),
    embedding_client: LocalEmbeddingClient | None = None,
) -> int:
    source_dir = Path(config.source_dir)
    chunks = list(_read_markdown_chunks(source_dir))
    if not chunks:
        raise RuntimeError("找不到可匯入的 RAG 法條來源，請先產生展示用 markdown。")

    client = embedding_client or LocalEmbeddingClient(
        base_url=config.embedding_base_url,
        model=config.embedding_model,
        api_key=config.embedding_api_key,
    )
    db_path = Path(config.vector_db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as conn:
        with conn:
            _initialize_vector_db(conn)
            conn.execute("DELETE FROM rag_chunks")
            for chunk in chunks:
                embedding = client.embed(chunk["embedding_text"])
                conn.execute(
                    """
                    INSERT INTO rag_chunks (
                        source_type, law_name, article_no, text, source_url,
                        contract_types_json, topics_json, source_path, embedding_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "statute",
                        chunk["law_name"],
                        chunk["article_no"],
                        chunk["text"],
                        chunk["source_url"],
                        json.dumps(chunk["contract_types"], ensure_ascii=False),
                        json.dumps(chunk["topics"], ensure_ascii=False),
                        chunk["source_path"],
                        json.dumps(list(embedding), ensure_ascii=False),
                    ),
                )
    return len(chunks)


def search_rag_statutes(
    query: str,
    *,
    config: RagDemoConfig = RagDemoConfig(),
    embedding_client: LocalEmbeddingClient | None = None,
    limit: int = 12,
) -> list[RagChunk]:
    db_path = Path(config.vector_db_path)
    if not db_path.exists():
        raise RuntimeError("RAG 向量庫尚未建立，請先執行展示資料匯入。")

    client = embedding_client or LocalEmbeddingClient(
        base_url=config.embedding_base_url,
        model=config.embedding_model,
        api_key=config.embedding_api_key,
    )
    query_embedding = client.embed(query)
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT law_name, article_no, text, source_url, contract_types_json,
                   topics_json, source_path, embedding_json
            FROM rag_chunks
            WHERE source_type = 'statute'
            """
        ).fetchall()

    ranked: list[RagChunk] = []
    for row in rows:
        embedding = tuple(float(value) for value in json.loads(row["embedding_json"]))
        score = _cosine_similarity(query_embedding, embedding)
        ranked.append(
            RagChunk(
                law_name=row["law_name"],
                article_no=row["article_no"],
                text=row["text"],
                source_url=row["source_url"],
                contract_types=tuple(json.loads(row["contract_types_json"])),
                topics=tuple(json.loads(row["topics_json"])),
                source_path=row["source_path"],
                embedding=embedding,
                score=score,
            )
        )
    ranked.sort(key=lambda chunk: (-chunk.score, chunk.law_name, chunk.article_no))
    return ranked[: max(1, min(limit, 30))]


@dataclass(frozen=True)
class RagDemoStatuteRetriever:
    config: RagDemoConfig = RagDemoConfig()
    embedding_client: LocalEmbeddingClient | None = None

    def retrieve_candidate_articles(
        self,
        contract_text: str,
        contract_mode: str | None = None,
        limit: int = 12,
    ) -> dict[str, Any]:
        keywords = extract_contract_keywords(contract_text)
        query_parts = [contract_mode or "", *keywords]
        query = " ".join(part for part in query_parts if part).strip() or contract_text
        chunks = search_rag_statutes(
            query,
            config=self.config,
            embedding_client=self.embedding_client,
            limit=limit,
        )
        return {
            "contract_mode": contract_mode or "unknown",
            "keywords": keywords,
            "articles": [chunk.to_candidate_article() for chunk in chunks],
            "retrieval_mode": "rag_demo",
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="本地法條 RAG 展示工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    export_parser = subparsers.add_parser("export-sources")
    export_parser.add_argument("--source-dir", default=str(DEFAULT_SOURCE_DIR))

    ingest_parser = subparsers.add_parser("ingest")
    ingest_parser.add_argument("--source-dir", default=str(DEFAULT_SOURCE_DIR))
    ingest_parser.add_argument("--db-path", default=str(DEFAULT_VECTOR_DB_PATH))
    ingest_parser.add_argument("--embedding-base-url", default=DEFAULT_EMBEDDING_BASE_URL)
    ingest_parser.add_argument("--embedding-model", default=DEFAULT_EMBEDDING_MODEL)
    ingest_parser.add_argument("--embedding-api-key", default=DEFAULT_EMBEDDING_API_KEY)

    args = parser.parse_args(argv)
    if args.command == "export-sources":
        paths = export_statute_markdown_sources(source_dir=args.source_dir)
        print(f"已產生 {len(paths)} 個 RAG 展示來源檔。")
        return 0

    if args.command == "ingest":
        count = ingest_markdown_sources(
            config=RagDemoConfig(
                source_dir=Path(args.source_dir),
                vector_db_path=Path(args.db_path),
                embedding_base_url=args.embedding_base_url,
                embedding_model=args.embedding_model,
                embedding_api_key=args.embedding_api_key,
            )
        )
        print(f"已匯入 {count} 個 RAG 法條 chunk。")
        return 0
    return 1


def _article_to_markdown(article: StatuteArticle) -> list[str]:
    return [
        f"## {article.law_name} 第{article.article_no}條",
        "",
        f"法規名稱：{article.law_name}",
        f"條號：{article.article_no}",
        f"來源網址：{article.source_url}",
        f"適用契約類型：{_join_or_dash(article.contract_types)}",
        f"主題：{_join_or_dash(article.topics)}",
        "",
        "條文內容：",
        article.text,
        "",
    ]


def _read_markdown_chunks(source_dir: Path) -> Iterable[dict[str, Any]]:
    if not source_dir.exists():
        return
    for path in sorted(source_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        sections = re.split(r"(?m)^##\s+", content)
        for section in sections[1:]:
            parsed = _parse_article_section(section, path)
            if parsed is not None:
                yield parsed


def _parse_article_section(section: str, path: Path) -> dict[str, Any] | None:
    title, _, body = section.partition("\n")
    law_name = _field(body, "法規名稱")
    article_no = _field(body, "條號")
    source_url = _field(body, "來源網址")
    contract_types = _split_field(_field(body, "適用契約類型"))
    topics = _split_field(_field(body, "主題"))
    text_match = re.search(r"條文內容：\s*(.*)", body, flags=re.S)
    text = text_match.group(1).strip() if text_match else ""
    if not law_name or not article_no or not text:
        return None
    embedding_text = "\n".join(
        [
            title.strip(),
            f"法規名稱：{law_name}",
            f"條號：{article_no}",
            f"適用契約類型：{_join_or_dash(contract_types)}",
            f"主題：{_join_or_dash(topics)}",
            text,
        ]
    )
    return {
        "law_name": law_name,
        "article_no": article_no,
        "source_url": source_url,
        "contract_types": contract_types,
        "topics": topics,
        "text": text,
        "source_path": str(path),
        "embedding_text": embedding_text,
    }


def _field(text: str, label: str) -> str:
    match = re.search(rf"(?m)^{re.escape(label)}：(.+)$", text)
    return match.group(1).strip() if match else ""


def _split_field(value: str) -> list[str]:
    if not value or value == "無":
        return []
    return [item.strip() for item in value.split("、") if item.strip()]


def _join_or_dash(values: Iterable[str]) -> str:
    items = [value for value in values if value]
    return "、".join(items) if items else "無"


def _initialize_vector_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rag_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_type TEXT NOT NULL,
            law_name TEXT NOT NULL,
            article_no TEXT NOT NULL,
            text TEXT NOT NULL,
            source_url TEXT NOT NULL,
            contract_types_json TEXT NOT NULL,
            topics_json TEXT NOT NULL,
            source_path TEXT NOT NULL,
            embedding_json TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_rag_chunks_source
        ON rag_chunks (source_type, law_name, article_no)
        """
    )


def _cosine_similarity(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return numerator / (left_norm * right_norm)


def _slug(text: str) -> str:
    slug = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", text.strip(), flags=re.UNICODE)
    return slug.strip("-") or "statutes"


if __name__ == "__main__":
    raise SystemExit(main())
