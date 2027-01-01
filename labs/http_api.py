from http.client import HTTPConnection, RemoteDisconnected
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread


def experiment(mode):
    saved = []
    release = Event()

    class Draft(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if mode == "before":
                return
            saved.append("T")
            if mode == "after":
                return
            if mode == "delay":
                release.wait(5)
                return
            self.send_response(201)
            self.end_headers()

    with HTTPServer(("127.0.0.1", 0), Draft) as server:
        server.timeout = 5
        thread = Thread(target=server.handle_request)
        thread.start()
        client = HTTPConnection(*server.server_address, timeout=2)
        try:
            client.request("POST", "/draft")
            if mode == "delay":
                client.sock.settimeout(0.2)
            seen = client.getresponse().status
        except RemoteDisconnected:
            seen = "closed"
        except TimeoutError:
            seen = "timeout"
        finally:
            client.close()
            release.set()
            thread.join()
    return seen, len(saved)


if __name__ == "__main__":
    for case in ("normal", "before", "after", "delay"):
        print(case, experiment(case))
