from math import hypot, isfinite


def unit(vector):
    if not vector or any(type(x) not in (int, float) or not isfinite(x) for x in vector):
        raise ValueError("invalid vector")
    length = hypot(*vector)
    if not length or not isfinite(length):
        raise ValueError("invalid length")
    return [x / length for x in vector]


def search(query, documents, k=2):
    if type(k) is not int or k <= 0:
        raise ValueError("k")
    q = unit(query)
    scores = []
    for name, vector in documents.items():
        if len(vector) != len(q):
            raise ValueError("dimension")
        v = unit(vector)
        similarity = sum(a * b for a, b in zip(q, v))
        scores.append((name, similarity))
    scores.sort(key=lambda row: (-row[1], row[0]))
    return scores[:k]


if __name__ == "__main__":
    docs = {"A": [3, 4], "B": [1, 0], "C": [0, 2]}
    print(search([1, 0], docs, 3))
    print(search([0, 1], docs, 2))
