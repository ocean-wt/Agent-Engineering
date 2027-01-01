from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    user: str
    scope: str
    source: str
    kind: str
    value: str


def propose(user, scope, source, text):
    if text == "Always use bullets":
        return Candidate(user, scope, source, "format", "bullets")
    return None


def save(store, item, approved, user, scope):
    if item is None or approved != item:
        return "denied"
    if (item.user, item.scope) != (user, scope):
        return "denied"
    if not all(x.strip() for x in (user, scope, item.source)):
        return "denied"
    if (item.kind, item.value) != ("format", "bullets"):
        return "denied"
    key = (user, scope, item.kind)
    if key in store:
        return "same" if store[key] == item else "review"
    store[key] = item
    return "saved"


if __name__ == "__main__":
    records = {}
    candidate = propose("u1", "work", "m7", "Always use bullets")
    for decision in (None, candidate, candidate):
        print(save(records, candidate, decision, "u1", "work"), len(records))
