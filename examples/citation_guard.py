"""A citation ID whitelist verifies provenance, not semantic correctness.

Runnable adaptation of AgentDecision and the model client's source-ID check.
An evaluator must separately assess whether the cited text supports each claim.
"""


def validate(answer: dict, retrieved: dict[str, dict]) -> dict:
    kind = answer.get("answer_type")
    text = answer.get("text", "").strip()
    ids = answer.get("citation_ids", [])

    if not text:
        raise ValueError("empty answer")
    if kind not in {"grounded", "insufficient", "operational"}:
        raise ValueError("answer type")
    if not isinstance(ids, list) or any(not isinstance(item, str) for item in ids):
        raise ValueError("citation list")
    if set(ids) - set(retrieved):
        raise ValueError("citation not retrieved in this run")
    if kind == "grounded" and not ids:
        raise ValueError("grounded answer requires evidence")
    if kind == "insufficient" and not answer.get("insufficient_evidence"):
        raise ValueError("missing refusal flag")
    if kind != "insufficient" and answer.get("insufficient_evidence"):
        raise ValueError("inconsistent refusal flag")

    return {
        "answer_type": kind,
        "text": text,
        "sources": [retrieved[item] for item in dict.fromkeys(ids)],
    }


if __name__ == "__main__":
    print(
        validate(
            {
                "answer_type": "grounded",
                "text": "Accepted quantity is 11.",
                "citation_ids": ["s1"],
            },
            {
                "s1": {
                    "page": 1,
                    "bbox": [1, 2, 30, 40],
                    "text": "Accepted quantity 11",
                }
            },
        )
    )
