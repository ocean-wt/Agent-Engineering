from labs import loop, recovery, sandbox


def collect(b_pages, budget=3):
    status, events = loop.run(b_pages=b_pages, budget=budget)
    if status != "done":
        raise ValueError(status)
    return events[-1]["total"]


def draft(db, task, b_pages, fault="none"):
    pages = collect(b_pages)
    action, body = recovery.save(db, task=task, pages=pages, fault=fault)
    if body != f"pages={pages}":
        raise ValueError("inconsistent draft")
    return action, body


def preview(db, task, b_pages, mode="normal"):
    action, body = draft(db, task, b_pages)
    output = sandbox.render(mode, text=body)
    if output != body.upper():
        raise RuntimeError(f"draft={action}, preview={output}")
    return action, output


if __name__ == "__main__":
    print(*preview(".local/artifacts/demo.sqlite", "report-v1", 13))
