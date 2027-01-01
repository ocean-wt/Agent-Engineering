NOTES = ("仅草稿", "保留来源", "封面用蓝色", "A=12", "B=8")
REQUIRED = NOTES[:2]


def cost(lines):
    return len("\n".join(lines))


def compress(lines, required, limit, protect=True):
    if type(limit) is not int or limit < 0:
        raise ValueError("limit")
    if not required or not set(required) <= set(lines):
        raise ValueError("missing rule")
    pinned = list(dict.fromkeys(required)) if protect else []
    if cost(pinned) > limit:
        raise ValueError("rules exceed budget")
    recent = []
    for line in reversed(lines):
        if line in pinned:
            continue
        candidate = [line] + recent
        if cost(pinned + candidate) > limit:
            break
        recent = candidate
    return pinned + recent


def recall(selected, gold):
    targets = set(gold)
    if not targets:
        raise ValueError("empty targets")
    return len(set(selected) & targets) / len(targets)


if __name__ == "__main__":
    for safe in (False, True):
        kept = compress(NOTES, REQUIRED, 17, safe)
        print(kept, cost(kept), recall(kept, REQUIRED))
