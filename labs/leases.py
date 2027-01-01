from dataclasses import dataclass


@dataclass
class Job:
    epoch: int = 0
    owner: str = ""
    until: int = 0
    state: str = "ready"
    result: str | None = None

    def claim(self, worker, now, ttl=5):
        if not worker or ttl <= 0:
            raise ValueError("bad lease")
        if self.state != "ready" or now < self.until:
            raise RuntimeError("unavailable")
        self.epoch += 1
        self.owner, self.until = worker, now + ttl
        return worker, self.epoch

    def valid(self, ticket, now):
        return (self.state == "ready" and now < self.until
                and ticket == (self.owner, self.epoch) and self.epoch > 0)

    def renew(self, ticket, now, ttl=5):
        if ttl <= 0 or not self.valid(ticket, now):
            return False
        self.until = max(self.until, now + ttl)
        return True

    def finish(self, ticket, now, value):
        if not self.valid(ticket, now):
            return False
        self.result, self.state = value, "done"
        return True

    def cancel(self):
        if self.state == "ready":
            self.state = "cancelled"


if __name__ == "__main__":
    job = Job()
    old = job.claim("A", 0)
    new = job.claim("B", 5)
    print(job.finish(old, 6, "old"))
    print(job.finish(new, 7, "new"))
    print(job.state, job.result)
