from contextlib import contextmanager


BASELINE = (("tool", "v1"),)


class Pool:
    def __init__(self, warm):
        if type(warm) is not int or warm < 0:
            raise ValueError("warm count")
        self.idle = [dict(BASELINE) for _ in range(warm)]

    @contextmanager
    def acquire(self, tenant):
        if not isinstance(tenant, str) or not tenant.strip():
            raise ValueError("tenant")
        if self.idle:
            box = self.idle.pop()
            path, ms = "warm", 30
        else:
            box = dict(BASELINE)
            path, ms = "cold", 230
        if box != dict(BASELINE):
            box.clear()
            raise RuntimeError("discarded")
        box["tenant"] = tenant
        try:
            yield box, path, ms
        finally:
            box.clear()


if __name__ == "__main__":
    pool = Pool(1)
    for who in ("A", "B"):
        with pool.acquire(who) as (workspace, mode, cost):
            print(who, mode, cost, workspace.get("draft"))
            workspace["draft"] = who + "-notes"
        print("after", workspace)
