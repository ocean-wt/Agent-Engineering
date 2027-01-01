from math import exp, sqrt


def softmax(scores):
    peak = max(scores)
    terms = [exp(s - peak) for s in scores]
    total = sum(terms)
    return [t / total for t in terms]


def attention(queries, keys, values, causal=True):
    n = len(queries)
    if not n or len(keys) != n or len(values) != n:
        raise ValueError("length")
    width = len(queries[0])
    if not width or any(len(row) != width for row in [*queries, *keys]):
        raise ValueError("width")
    rows = []
    for i, q in enumerate(queries):
        end = i + 1 if causal else n
        scores = []
        for k in keys[:end]:
            dot = sum(a * b for a, b in zip(q, k))
            scores.append(dot / sqrt(width))
        weights = softmax(scores)
        mixed = sum(w * v for w, v in zip(weights, values[:end]))
        rows.append((weights + [0.0] * (n - end), mixed))
    return rows


if __name__ == "__main__":
    q = [[0, 0], [1, 0]]
    k = [[1, 0], [0, 1]]
    for mask in (False, True):
        print("causal", mask)
        for weights, value in attention(q, k, [12, 8], mask):
            print([round(w, 4) for w in weights], round(value, 4))
