from dataclasses import dataclass


@dataclass(frozen=True)
class Model:
    name: str
    zone: str
    cents: int
    ms: int


MODELS = (Model("primary", "local", 2, 70),
          Model("backup", "local", 4, 90),
          Model("cloud", "remote", 1, 40))


def route(allowed, down, cents, ms):
    reasons = {}
    ready = []
    for model in MODELS:
        if model.zone not in allowed:
            reason = "policy"
        elif model.name in down:
            reason = "offline"
        elif model.cents > cents:
            reason = "cost"
        elif model.ms > ms:
            reason = "late"
        else:
            ready.append((model.cents, model.ms, model.name))
            continue
        reasons[model.name] = reason
    if not ready:
        return None, reasons
    return min(ready)[2], reasons


if __name__ == "__main__":
    for budget in (4, 3):
        print(route({"local"}, {"primary"}, budget, 100))
