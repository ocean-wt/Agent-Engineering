import json


def pack(task, version, box):
    return json.dumps({"task": task, "version": version, "box": box})


def resume(raw, expected, versions, receipt):
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        return "invalid snapshot", None
    if type(plan) is not dict:
        return "invalid snapshot", None
    for key in ("task", "version", "box"):
        if not isinstance(plan.get(key), str) or not plan[key]:
            return "missing " + key, None
        if plan[key] != expected[key]:
            return "changed " + key, None
    ref = (plan["task"], plan["version"])
    if ref not in versions:
        return "missing input", None
    for key in ("task", "version", "box"):
        if receipt.get(key) != plan[key]:
            return "receipt " + key, None
    pages = receipt.get("pages")
    if type(pages) is not int or pages != sum(versions[ref]):
        return "bad result", None
    return "verified", pages


if __name__ == "__main__":
    raw = pack("T", "v1", "lab-1")
    active = {"task": "T", "version": "v1", "box": "lab-1"}
    files = {("T", "v1"): (12, 8), ("T", "v2"): (12, 13)}
    result = dict(active, pages=20)
    print(resume(raw, active, files, result))
    print(resume(raw, active, files, dict(result, box="lab-2")))
    print(resume(raw, dict(active, version="v2"), files, result))
