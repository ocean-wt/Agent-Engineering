from dataclasses import dataclass


@dataclass(frozen=True)
class Vote:
    role: str
    version: str
    pages: int


def reviewers(a, b, version):
    return [Vote("sum", version, a + b),
            Vote("index", version, (a + 1) + b - 1)]


def coordinate(messages, version):
    votes = {}
    for msg in messages:
        if msg.role not in ("sum", "index") or msg.version != version:
            return "reject", []
        if type(msg.pages) is not int or msg.pages < 1:
            return "reject", []
        if msg.role in votes and votes[msg.role] != msg.pages:
            return "conflict", []
        votes[msg.role] = msg.pages
    if len(votes) < 2:
        return "wait", []
    if votes["sum"] != votes["index"]:
        return "conflict", []
    return "ready", [("editor", version, votes["sum"])]


if __name__ == "__main__":
    left, right = reviewers(12, 8, "v1")
    for batch in ([left, left], [left, Vote("index", "v1", 21)],
                  [right, left, left]):
        print(coordinate(batch, "v1"))
