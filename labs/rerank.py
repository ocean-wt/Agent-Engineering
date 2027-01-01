CHUNKS = {
    "A1": ("report", 0, 10, 12),
    "A2": ("report", 10, 30, 20),
    "B1": ("invoice", 0, 30, 8),
}
RANKS = (["A1", "B1", "A2"], ["A1", "A2"])


def fuse(rankings):
    scores = {}
    for ranking in rankings:
        if len(set(ranking)) != len(ranking):
            raise ValueError("duplicate")
        for pos, ref in enumerate(ranking):
            scores[ref] = scores.get(ref, 0) + 1 / (2 + pos)
    return sorted(scores, key=scores.get, reverse=True), scores


def cite(day, limit, rankings=RANKS):
    if type(limit) is not int or limit < 1:
        raise ValueError("limit")
    order, scores = fuse(rankings)
    candidates = order[:limit]

    def eligible(ref):
        topic, start, end, pages = CHUNKS[ref]
        return topic == "report" and start <= day < end

    ranked = sorted(candidates, key=eligible, reverse=True)
    if not ranked or not eligible(ranked[0]):
        return ranked, None
    if len(ranked) > 1 and eligible(ranked[1]):
        return ranked, None
    best = ranked[0]
    return ranked, (best, CHUNKS[best][3])


if __name__ == "__main__":
    for size in (1, 2, 3):
        print(cite(10, size))
