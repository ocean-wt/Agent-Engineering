import json


TRANSITIONS = {
    ("ready", "intent"): "pending",
    ("pending", "ack"): "done",
    ("pending", "found"): "done",
    ("pending", "absent"): "ready",
    ("pending", "timeout"): "unknown",
    ("unknown", "found"): "done",
    ("unknown", "absent"): "ready",
}


def replay(raw, limit=2):
    if type(limit) is not int or limit < 1:
        raise ValueError("limit")
    events = json.loads(raw)
    if not isinstance(events, list):
        raise ValueError("history")
    state, attempts = "ready", 0
    for seq, event in enumerate(events, 1):
        if not isinstance(event, str) or (state, event) not in TRANSITIONS:
            raise ValueError(f"invalid event {seq}")
        if event == "intent":
            if attempts == limit:
                raise ValueError("budget exceeded")
            attempts += 1
        state = TRANSITIONS[state, event]
    if state == "done":
        action = "stop"
    elif state in ("pending", "unknown"):
        action = "reconcile"
    else:
        action = "send" if attempts < limit else "review"
    return state, attempts, action


if __name__ == "__main__":
    log = []
    for item in ("intent", "timeout", "absent", "intent", "ack"):
        log.append(item)
        print(replay(json.dumps(log)))
