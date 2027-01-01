from heapq import heappop, heappush


def schedule(jobs, slots=2, policy="fifo"):
    if type(slots) is not int or slots < 1 or policy not in ("fifo", "short"):
        raise ValueError("bad configuration")
    waiting = list(jobs)
    seen = set()
    for name, duration in waiting:
        if name in seen or type(duration) is not int or duration <= 0:
            raise ValueError("bad job")
        seen.add(name)
    if policy == "short":
        waiting.sort(key=lambda job: job[1])
    busy, trace = [], []
    for name, duration in waiting:
        if len(busy) == slots:
            start, worker = heappop(busy)
        else:
            start, worker = 0, len(busy)
        end = start + duration
        heappush(busy, (end, worker))
        trace.append((name, worker, start, end))
    return trace


if __name__ == "__main__":
    jobs = [("A", 8), ("B", 6), ("C", 1), ("D", 1)]
    for policy in ("fifo", "short"):
        print(policy, schedule(jobs, policy=policy))
