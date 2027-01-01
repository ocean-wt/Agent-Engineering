from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    kind: str
    value: str


def adapt(provider, frames):
    if provider not in ("mock", "ollama"):
        raise ValueError("unknown provider")
    for frame in frames:
        if type(frame) is not dict:
            yield Event("error", "bad frame")
            return
        if "error" in frame:
            yield Event("error", str(frame["error"]))
            return
        field = "text" if provider == "mock" else "response"
        text = frame.get(field)
        done = frame.get("done")
        if type(text) is not str or type(done) is not bool:
            yield Event("error", "bad frame")
            return
        if text:
            yield Event("delta", text)
        if done:
            reason = frame.get("done_reason", "unspecified")
            if type(reason) is not str or not reason:
                yield Event("error", "bad reason")
                return
            yield Event("end", reason)
            return
    yield Event("error", "incomplete")


if __name__ == "__main__":
    demo = [{"text": "20", "done": True, "done_reason": "stop"}]
    local = [{"response": "20", "done": False},
             {"response": "", "done": True, "done_reason": "stop"}]
    for name, frames in (("mock", demo), ("ollama", local), ("ollama", local[:1])):
        print([(e.kind, e.value) for e in adapt(name, frames)])
