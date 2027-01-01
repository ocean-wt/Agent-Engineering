from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    queue: int = 30
    disk: int = 80
    network: int = 50
    vmm: int = 40
    guest: int = 60
    probe: int = 20


def timeline(plan, parallel=True):
    spans = {}

    def add(name, start):
        cost = getattr(plan, name)
        if type(cost) is not int or cost < 0:
            raise ValueError(name)
        spans[name] = (start, start + cost)
        return start + cost

    admitted = add("queue", 0)
    disk = add("disk", admitted)
    net = add("network", admitted if parallel else disk)
    built = add("vmm", max(disk, net))
    running = add("guest", built)
    add("probe", running)
    return spans


def admit(spans, deadline, healthy):
    if healthy is not True:
        return "hold"
    if spans["probe"][1] > deadline:
        return "late"
    return "assign"


if __name__ == "__main__":
    for overlap in (False, True):
        trace = timeline(Plan(), overlap)
        print(trace["vmm"], trace["probe"], admit(trace, 250, True))
