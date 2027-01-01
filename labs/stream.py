import json


def replay(chunks):
    pending = b""
    parts = []
    first = None
    previous = 0
    for ms, data in chunks:
        if type(ms) is not int or ms < previous:
            raise ValueError("time")
        previous = ms
        pending += data
        while b"\n" in pending:
            line, pending = pending.split(b"\n", 1)
            event = json.loads(line.decode("utf8"))
            if type(event) is not dict:
                raise ValueError("event")
            if set(event) == {"text"} and type(event["text"]) is str:
                if event["text"] and first is None:
                    first = ms
                parts.append(event["text"])
            elif set(event) == {"end"} and event["end"] in ("stop", "length"):
                return "".join(parts), first, ms, event["end"]
            else:
                raise ValueError("event")
    return "".join(parts), first, None, "incomplete"


def sample():
    first = '{"text":"共"}\n'.encode("utf8")
    return [(10, first[:10]), (40, first[10:]),
            (70, '{"text":"20页"}\n'.encode("utf8")),
            (90, b'{"end":"stop"}\n')]


if __name__ == "__main__":
    stream = sample()
    print(replay(stream))
    print(replay(stream[:-1]))
