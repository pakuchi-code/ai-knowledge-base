"""用已入库的文档验证混合检索和问答。"""

import argparse

from app.infra.milvus.VectorStore import milvus_gateway
from app.infra.model.model_providers import model_provider
from app.shared.clients.milvus_utils import create_hybrid_search_requests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="HAK180 怎么开机？")
    parser.add_argument("--retrieval-only", action="store_true", help="只检索，不调用语言模型")
    args = parser.parse_args()
    question = args.question.strip()
    if not question:
        parser.error("问题不能为空")

    vectors = model_provider.create_embeddings([question])
    requests = create_hybrid_search_requests(
        dense_vector=vectors["dense"][0],
        sparse_vector=vectors["sparse"][0],
        dense_params={"metric_type": "COSINE"},
        limit=5,
    )
    results = milvus_gateway.hybrid_search(
        collection_name=milvus_gateway.chunk_collection_name,
        reqs=requests,
        norm_score=True,
        output_fields=["file_title", "title", "content"],
    )
    if results is None:
        raise SystemExit("混合检索失败，请检查上方 Milvus 日志。")

    excerpts = []
    for hit in results[0] if results else []:
        entity = hit["entity"]
        content = (entity.get("content") or "").strip()
        if not content:
            continue
        excerpts.append(
            f"[{len(excerpts) + 1}] {entity.get('file_title') or '未知文档'}"
            f" / {entity.get('title') or '无章节标题'}\n{content}"
        )
    if not excerpts:
        raise SystemExit("没有检索到包含正文的切片。")

    context = "\n\n".join(excerpts)
    print(f"问题：{question}\n\n检索结果\n{context}", flush=True)
    if args.retrieval_only:
        return

    response = model_provider.llm_model().invoke([
        ("system", "仅依据给出的资料回答问题。资料不足时说明不足。用 [1] 等编号标注依据。"),
        ("human", f"问题：{question}\n\n资料：\n{context}"),
    ])
    if not response.content:
        raise SystemExit("语言模型没有返回回答。")
    print(f"\n回答\n{response.content}")


if __name__ == "__main__":
    main()
