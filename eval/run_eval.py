"""Evaluation harness for Affidava's RAG pipeline."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from statistics import mean
from typing import Any, Iterable

from affidava.config import settings

try:
    from affidava.db.models import DocumentChunk
    from affidava.rag.generator import GeneratorService
    from affidava.rag.retriever import RetrieverService
except ModuleNotFoundError:  # pragma: no cover - optional during packaging
    GeneratorService = None  # type: ignore[assignment]
    RetrieverService = None  # type: ignore[assignment]
    DocumentChunk = Any  # type: ignore[assignment]


@dataclass
class SampleResult:
    """Evaluation result for a single sample."""

    sample_id: str
    answer_correctness: float
    faithfulness: float
    retrieval_precision: float
    detail: dict[str, Any]


def _load_dataset(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _similarity(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _score_faithfulness(citations: Iterable[str], references: Iterable[str]) -> float:
    refs = {ref.strip() for ref in references if ref}
    cites = [cite.strip() for cite in citations if cite]
    if not cites:
        return 0.0
    if not refs:
        return 1.0
    matches = sum(1 for cite in cites if cite in refs)
    return matches / len(cites)


def _score_retrieval(retrieved: Iterable[str], references: Iterable[str], top_k: int) -> float:
    retrieved_list = [item.strip() for item in retrieved if item][:top_k]
    refs = {ref.strip() for ref in references if ref}
    if not retrieved_list:
        return 0.0
    matches = sum(1 for item in retrieved_list if item in refs)
    return matches / len(retrieved_list)


def _chunk_doc_id(chunk: DocumentChunk) -> str:
    metadata = getattr(chunk, "metadata", {}) or {}
    return str(metadata.get("doc_id") or metadata.get("source") or getattr(chunk, "document_id", "unknown"))


async def _evaluate_live_sample(
    retriever: RetrieverService,
    generator: GeneratorService,
    item: dict[str, Any],
    top_k: int,
) -> tuple[str, list[str], list[str]]:
    chunks = await retriever.retrieve(item["question"], top_k=top_k)
    payload = await generator.generate(item["question"], chunks)
    answer = str(payload.get("answer") or "")
    citations = [str(source.get("doc_id")) for source in payload.get("sources", []) if source.get("doc_id")]
    retrieved_ids = [_chunk_doc_id(chunk) for chunk in chunks]
    return answer, citations, retrieved_ids


def _evaluate_stub_sample(item: dict[str, Any], top_k: int) -> tuple[str, list[str], list[str]]:
    expected_answer = str(item.get("expected_answer") or "")
    references = [str(ref) for ref in item.get("reference_ids", [])]
    return expected_answer, references[:top_k], references[:top_k]


async def evaluate_dataset(dataset: list[dict[str, Any]], mode: str, top_k: int) -> list[SampleResult]:
    results: list[SampleResult] = []
    if mode == "live":
        if GeneratorService is None or RetrieverService is None:
            raise RuntimeError("RAG services unavailable in this environment")
        retriever = RetrieverService()
        generator = GeneratorService()
    else:
        retriever = generator = None

    for item in dataset:
        sample_id = str(item.get("id") or item.get("question")[:20])
        if mode == "live":
            answer, citations, retrieved = await _evaluate_live_sample(retriever, generator, item, top_k)  # type: ignore[arg-type]
        else:
            answer, citations, retrieved = _evaluate_stub_sample(item, top_k)
        references = item.get("reference_ids", [])
        expected_answer = item.get("expected_answer", "")
        correctness = _similarity(answer, expected_answer)
        faithfulness = _score_faithfulness(citations, references)
        retrieval_precision = _score_retrieval(retrieved, references, top_k)
        results.append(
            SampleResult(
                sample_id=sample_id,
                answer_correctness=correctness,
                faithfulness=faithfulness,
                retrieval_precision=retrieval_precision,
                detail={
                    "citations": citations,
                    "retrieved": retrieved,
                    "references": references,
                    "expected_answer": expected_answer,
                    "answer": answer,
                },
            )
        )
    return results


def summarise_results(results: list[SampleResult]) -> dict[str, Any]:
    return {
        "answer_correctness": mean(result.answer_correctness for result in results) if results else 0.0,
        "faithfulness": mean(result.faithfulness for result in results) if results else 0.0,
        "retrieval_precision": mean(result.retrieval_precision for result in results) if results else 0.0,
        "samples": [result.detail | {"id": result.sample_id} for result in results],
    }


async def main() -> int:
    parser = argparse.ArgumentParser(description="Run Affidava RAG evaluation")
    parser.add_argument("--data", default=os.environ.get("EVAL_DATA_PATH", "eval/data/legal_qa.jsonl"))
    parser.add_argument("--output", default=os.environ.get("EVAL_OUTPUT_PATH", "eval/report.json"))
    parser.add_argument("--mode", choices=["stub", "live"], default=os.environ.get("EVAL_MODE", "stub"))
    parser.add_argument("--top-k", type=int, default=int(os.environ.get("EVAL_TOP_K", settings.top_k)))
    args = parser.parse_args()

    dataset = _load_dataset(Path(args.data))
    results = await evaluate_dataset(dataset, mode=args.mode, top_k=args.top_k)
    summary = summarise_results(results)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    eval_settings = settings.evaluations()
    min_correctness = float(os.environ.get("EVAL_MIN_CORRECTNESS", 0.7))
    min_faithfulness = float(os.environ.get("EVAL_MIN_FAITHFULNESS", eval_settings.min_faithfulness))
    min_retrieval = float(os.environ.get("EVAL_MIN_RETRIEVAL_PRECISION", eval_settings.min_retrieval_precision))

    metrics = {
        "answer_correctness": summary["answer_correctness"],
        "faithfulness": summary["faithfulness"],
        "retrieval_precision": summary["retrieval_precision"],
    }

    print(json.dumps({"metrics": metrics, "output": str(output_path)}, indent=2))

    if metrics["faithfulness"] < min_faithfulness or metrics["retrieval_precision"] < min_retrieval or metrics["answer_correctness"] < min_correctness:
        print(
            f"Evaluation failed thresholds: metrics={metrics}, required={{'correctness': {min_correctness}, 'faithfulness': {min_faithfulness}, 'retrieval': {min_retrieval}}}",
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

