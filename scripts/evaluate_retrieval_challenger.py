"""Compare source retrieval against a distinct-source lexical ensemble."""
import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from app.retailgpt import KNOWLEDGE, REPORTS
from app.retailgpt_rag import get_index
from scripts.evaluate_retailgpt_100 import CASES


def evaluate():
    index = get_index(REPORTS, KNOWLEDGE)
    chunks = index.chunks
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                 max_features=30000, dtype=np.float32)
    matrix = vectorizer.fit_transform([c.text for c in chunks])
    rows = []
    for case in CASES:
        question = case["question"]
        baseline = [c.source for c in index.rank(question, k=5, semantic=False)]
        lexical = index.rank(question, k=len(chunks), semantic=False)
        scores = {}
        for rank, chunk in enumerate(lexical, 1):
            scores[chunk.source] = max(scores.get(chunk.source, 0), 1 / (20 + rank))
        char_scores = (matrix @ vectorizer.transform([question]).T).toarray().ravel()
        for source in {c.source for c in chunks}:
            best = max(char_scores[i] for i, c in enumerate(chunks) if c.source == source)
            if best > 0.1:
                scores[source] = scores.get(source, 0) + float(best) / 10
        ranked = sorted(scores, key=lambda source: (-scores[source], source))[:5]
        rows.append((baseline, ranked, case["source"]))
    for i, name in enumerate(("baseline", "candidate")):
        ranks = [row[i].index(row[2]) + 1 if row[2] in row[i] else 0 for row in rows]
        print(json.dumps({"model": name, "questions": len(ranks),
                          "hit_at_5": sum(r > 0 for r in ranks) / len(ranks),
                          "mrr_at_5": sum(1 / r for r in ranks if r) / len(ranks)}))


if __name__ == "__main__":
    evaluate()
