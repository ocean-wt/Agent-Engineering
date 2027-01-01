from collections import deque


def dispatch(requests, fail_once=()):
    pending = deque()
    queued, done = set(), set()
    failures = set(fail_once)
    trace = []
    for key in requests:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("invalid key")
        if key in queued:
            trace.append(("duplicate", key))
            continue
        pending.append(key)
        queued.add(key)
    while pending:
        key = pending.popleft()
        queued.remove(key)
        if key in failures:
            failures.remove(key)
            pending.append(key)
            queued.add(key)
            trace.append(("retry", key))
        else:
            done.add(key)
            trace.append(("done", key))
    return done, trace


if __name__ == "__main__":
    completed, log = dispatch(["A", "B", "A", "C"], fail_once=["A"])
    print(log)
    print(sorted(completed))
