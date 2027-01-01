from graphlib import TopologicalSorter


def plan(needs):
    declared = set(needs)
    for parents in needs.values():
        missing = set(parents) - declared
        if missing:
            raise ValueError(f"unknown: {sorted(missing)}")
    graph = TopologicalSorter(needs)
    graph.prepare()
    batches = []
    while graph.is_active():
        ready = sorted(graph.get_ready())
        batches.append(ready)
        graph.done(*ready)
    return batches


if __name__ == "__main__":
    jobs = {"read_A": [], "read_B": [], "total": ["read_A", "read_B"]}
    print(plan(jobs))
