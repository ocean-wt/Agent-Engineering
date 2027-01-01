from types import MappingProxyType


IMAGE = MappingProxyType({"draft": "base", "tool": "v1"})


class Instance:
    def __init__(self, volume=None):
        self.upper = {}
        self.volume = volume
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def read(self, key):
        if not self.running:
            raise RuntimeError("stopped")
        if key == "draft" and self.volume is not None:
            return self.volume.get(key)
        return self.upper.get(key, IMAGE.get(key))

    def write(self, key, text):
        if not self.running:
            raise RuntimeError("stopped")
        if key == "draft" and self.volume is not None:
            self.volume[key] = text
        else:
            self.upper[key] = text


if __name__ == "__main__":
    for mount in (None, {}):
        first = Instance(mount)
        first.start()
        print("initial", first.read("draft"))
        first.write("draft", "pages=20")
        first.stop()
        first.start()
        print("restart", first.read("draft"))
        second = Instance(mount)
        second.start()
        print("new", second.read("draft"))
