from dataclasses import dataclass


@dataclass(frozen=True)
class Spec:
    field: str
    scope: str


def register(table, name, spec):
    if name in table:
        raise ValueError("duplicate")
    table[name] = spec


def discover(table, grants):
    return sorted(name for name, spec in table.items() if spec.scope in grants)


def call(table, name, args, grants, fetch, now):
    if name not in table:
        raise ValueError("unknown tool")
    spec = table[name]
    if spec.scope not in grants:
        raise PermissionError("denied")
    if type(args) is not dict or set(args) != {spec.field}:
        raise ValueError("schema")
    key = args[spec.field]
    if type(key) is not str or not key.strip():
        raise ValueError("document")
    reply = fetch(key)
    if type(reply) is not dict or reply.get("id") != key:
        raise ValueError("source")
    pages, until = reply.get("pages"), reply.get("until")
    if type(pages) is not int or pages < 1:
        raise ValueError("pages")
    if type(until) is not int or now >= until:
        raise ValueError("expired")
    return pages


if __name__ == "__main__":
    tools = {}
    register(tools, "pages_v1", Spec("file", "read"))
    register(tools, "pages_v2", Spec("document", "read"))
    print(discover(tools, {"read"}))

    def lookup(key):
        return {"id": key, "pages": 20, "until": 8}

    for field in ("file", "document"):
        try:
            print(call(tools, "pages_v2", {field: "A"}, {"read"}, lookup, 7))
        except ValueError as error:
            print(error)
