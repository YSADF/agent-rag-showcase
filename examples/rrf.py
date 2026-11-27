"""Reciprocal rank fusion core, extracted as a provider-independent example.

Inputs are ranked source IDs. Scores from unlike retrievers are never added
directly. The complete system also supports filters, reranking and neighbours.
"""


def fuse(rankings: list[list[str]], k: int = 60) -> list[dict]:
    if k < 1:
        raise ValueError("k must be positive")

    scores = {}
    evidence = {}
    for retriever, ranking in enumerate(rankings):
        seen = set()
        for rank, source_id in enumerate(ranking, 1):
            if source_id in seen:
                continue
            seen.add(source_id)
            scores[source_id] = scores.get(source_id, 0.0) + 1 / (k + rank)
            evidence.setdefault(source_id, []).append(
                {"retriever": retriever, "rank": rank}
            )

    return [
        {"source_id": source_id, "score": scores[source_id], "ranks": evidence[source_id]}
        for source_id in sorted(scores, key=lambda item: (-scores[item], item))
    ]


if __name__ == "__main__":
    print(fuse([["contract", "order"], ["acceptance", "contract"]]))
