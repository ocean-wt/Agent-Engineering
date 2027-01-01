"""只读资料助手。运行 python labs/loop.py normal。"""
import argparse


def decide(notes, mode):
    """模拟模型。只申请动作，不能直接读资料。"""
    if mode == "repeat":
        return {"op": "read", "key": "A"}
    if mode == "unknown":
        return {"op": "publish", "key": "A"}
    for key in ("A", "B"):
        if key not in notes:
            return {"op": "read", "key": key}
    return {"op": "finish", "total": sum(notes.values())}


def run(mode="normal", budget=3, policy=decide, *, b_pages=8):
    source = {"A": 12, "B": b_pages}
    if mode == "dirty":
        source["B"] = "昨天的八页"
    notes, trace = {}, []

    # 每次决策都要消耗额度，包括最后一次提交结果。
    for step in range(1, budget + 1):
        action = policy(notes.copy(), mode)
        event = {"step": step, "op": "invalid"}
        trace.append(event)
        if not isinstance(action, dict):
            return "invalid", trace
        if action.get("op") == "finish":
            event["op"] = "finish"
            total = action.get("total")
            if (set(action) != {"op", "total"} or notes.keys() != source.keys()
                    or type(total) is not int or total != sum(notes.values())):
                return "unverified", trace
            event["total"] = total
            return "done", trace
        key = action.get("key")
        if (set(action) != {"op", "key"} or action.get("op") != "read"
                or not isinstance(key, str) or key not in source):
            return "denied", trace
        event.update(op="read", key=key)
        value = source[key]
        if type(value) is not int or value < 0:
            return "bad_data", trace
        notes[key] = value
        event["observed"] = value
    return "limit", trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["normal", "repeat", "unknown", "dirty"],
                        nargs="?", default="normal")
    parser.add_argument("--budget", type=int, default=3)
    args = parser.parse_args()
    status, events = run(args.mode, args.budget)
    for row in events:
        print(row)
    print(status)
