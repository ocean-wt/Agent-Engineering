from math import ceil


def query(events, budget):
    if type(budget) is not int or budget < 1:
        raise ValueError("budget")
    elapsed = 0
    trace = []
    for attempt in range(1, 4):
        status, duration = next(events)
        if type(duration) is not int or duration < 0:
            raise ValueError("duration")
        cap = min(40, budget - elapsed)
        elapsed += min(duration, cap)
        if duration > cap:
            status = "timeout"
        trace.append((attempt, status, elapsed))
        if status == 200:
            return "ok", elapsed, trace
        if status not in ("timeout", 429, 503):
            return "stop", elapsed, trace
        if attempt == 3:
            return "limit", elapsed, trace
        wait = 30 if status == 429 else 10 * 2 ** (attempt - 1)
        if elapsed + wait >= budget:
            return "deadline", elapsed, trace
        elapsed += wait


def p95(samples):
    if not samples:
        raise ValueError("empty")
    return sorted(samples)[ceil(0.95 * len(samples)) - 1]


if __name__ == "__main__":
    for ms in (60, 75):
        print(query(iter([(200, 55), (200, 25)]), ms))
    print(p95([10] * 18 + [60, 70]))
