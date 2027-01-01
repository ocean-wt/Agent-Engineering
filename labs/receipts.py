def verify(raw, task, now):
    if type(raw) is not dict or raw.get("task") != task:
        return "invalid", None
    stamp = raw.get("at")
    if type(stamp) is not int or stamp > now:
        return "invalid", None
    if now - stamp > 5:
        return "stale", None
    if raw.get("state") == "absent":
        if "pages" in raw:
            return "invalid", None
        return "absent", None
    if raw.get("state") != "saved":
        return "invalid", None
    pages = raw.get("pages")
    if type(pages) is not int or pages < 1:
        return "invalid", None
    return "saved", pages


def reconcile(lookup, task, now):
    try:
        raw = lookup(task)
    except TimeoutError:
        return "unknown", None
    return verify(raw, task, now)


if __name__ == "__main__":
    def read(task):
        return {"task": task, "at": 95, "state": "saved", "pages": 20}

    for clock in (100, 101):
        print(reconcile(read, "draft7", clock))
