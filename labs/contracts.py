import json


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate " + key)
        obj[key] = value
    return obj


def check(raw, expected):
    data = json.loads(raw, object_pairs_hook=unique)
    if type(data) is not dict:
        raise ValueError("object")
    for key in ("version", "task", "pages"):
        if key not in data:
            raise ValueError("missing " + key)
    if set(data) != {"version", "task", "pages"}:
        raise ValueError("extra field")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("version")
    if type(data["task"]) is not str or not data["task"].strip():
        raise ValueError("task")
    pages = data["pages"]
    if type(pages) is not int or pages <= 0:
        raise ValueError("pages")
    if data["task"] != expected:
        raise ValueError("wrong task")
    return pages


if __name__ == "__main__":
    for item in (20, "20", True, 0):
        text = json.dumps(dict(version=1, task="T", pages=item))
        try:
            print(check(text, "T"))
        except ValueError as error:
            print(repr(item), error)
