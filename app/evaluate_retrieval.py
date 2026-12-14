import json

from app import config
from app.rag_service import prepare_rag
from app.retrieval import search_documents


DATASET_PATH = (
    config.PROJECT_ROOT
    / "reports"
    / "questions_core_v1.json"
)

OUTPUT_PATH = (
    config.PROJECT_ROOT
    / "reports"
    / "retrieval_results_v1.json"
)

TOP_K = 3


def check_evidence(cases: list[dict], chunks: list[dict]) -> None:
    chunk_map = {
        chunk["chunk_id"]: chunk
        for chunk in chunks
    }

    for case in cases:
        for ref in case["gold_refs"]:
            chunk = chunk_map.get(ref["chunk_id"])

            if (
                chunk is None
                or chunk["resource"] != ref["resource"]
                or ref["quote"] not in chunk["text"]
            ):
                raise RuntimeError(
                    f"{case['id']} 的预期依据与当前文本块不一致，"
                    "请核对资料、切块配置和依据标注"
                )


def main():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    cases = dataset["cases"]

    print("开始准备模型、文本块和索引……")

    resources = prepare_rag(config.DOCS_DIR)

    check_evidence(
        cases,
        resources["chunks"],
    )

    rows = []

    for case in cases:
        results = search_documents(
            model=resources["model"],
            index=resources["index"],
            chunks=resources["chunks"],
            question=case["question"],
            top_k=TOP_K,
        )

        gold_ids = {
            ref["chunk_id"]
            for ref in case["gold_refs"]
        }

        retrieved_ids = [
            item["chunk_id"]
            for item in results
        ]

        matched_ids = sorted(
            gold_ids.intersection(retrieved_ids)
        )

        if gold_ids:
            recall = len(matched_ids) / len(gold_ids)
            hit = int(bool(matched_ids))
        else:
            recall = None
            hit = None

        rows.append({
            "id": case["id"],
            "question": case["question"],
            "expected_status": case["expected_status"],
            "gold_chunk_ids": sorted(gold_ids),
            "retrieved_chunk_ids": retrieved_ids,
            "matched_chunk_ids": matched_ids,
            "recall_at_3": recall,
            "hit_at_3": hit,
            "retrieved_chunks": results,
        })

        print(
            case["id"],
            "标注块：", sorted(gold_ids),
            "检索块：", retrieved_ids,
            "Recall@3：", recall,
            "Hit@3：", hit,
        )

    scored = [
        row
        for row in rows
        if row["recall_at_3"] is not None
    ]

    summary = {
        "question_count": len(cases),
        "scored_question_count": len(scored),
        "mean_recall_at_3": (
            sum(row["recall_at_3"] for row in scored)
            / len(scored)
            if scored else None
        ),
        "hit_rate_at_3": (
            sum(row["hit_at_3"] for row in scored)
            / len(scored)
            if scored else None
        ),
    }

    payload = {
        "dataset_version": dataset["dataset_version"],
        "top_k": TOP_K,
        "docs_dir": str(config.DOCS_DIR),
        "chunk_count": len(resources["chunks"]),
        "chunks_snapshot": resources["chunks"],
        "results": rows,
        "summary": summary,
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_PATH.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n检索汇总：")
    print(
        json.dumps(
            summary,
            ensure_ascii=False,
            indent=2,
        )
    )

    print("完整结果已保存：", OUTPUT_PATH)


if __name__ == "__main__":
    main()