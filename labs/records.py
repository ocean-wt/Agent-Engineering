def pages(value):
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        return int(value)
    raise ValueError("invalid pages")


def total(rows):
    notes = {}
    for key, raw in rows:
        if key not in ("A", "B"):
            raise ValueError("unknown report")
        if key in notes:
            raise ValueError("duplicate report")
        notes[key] = pages(raw)
    if set(notes) != {"A", "B"}:
        raise ValueError("missing report")
    return sum(notes.values())


if __name__ == "__main__":
    for data in [[("A", "12"), ("B", "8")], [("A", 12), ("B", "eight")]]:
        try:
            print(total(data))
        except ValueError as error:
            print("rejected", error)
