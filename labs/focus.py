from dataclasses import dataclass, replace


@dataclass(frozen=True)
class View:
    device: str
    generation: int
    app: str
    context: str
    window: str
    revision: int
    focus: str


def decide(expected, live, now, until, approved=False):
    if now >= until:
        return "pause: expired"
    if (live.device, live.generation) != (expected.device, expected.generation):
        return "pause: device"
    if (live.app, live.context) != (expected.app, expected.context):
        return "pause: app"
    if (live.window, live.revision) != (expected.window, expected.revision):
        return "pause: window"
    if not expected.focus or live.focus != expected.focus:
        return "pause: focus"
    if approved is not True:
        return "pause: approval"
    return "would type"


if __name__ == "__main__":
    plan = View("lab", 1, "notes", "native", "draft", 2, "title")
    for view in (plan, replace(plan, window="popup"), replace(plan, focus="body")):
        print(decide(plan, view, now=3, until=5, approved=True))
