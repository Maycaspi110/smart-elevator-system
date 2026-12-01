"""A small TCP server: one JSON message per line in, one JSON line out.

Runs on the ESP32 (MicroPython) and on the PC (CPython), the same code.
On the PC:  python esp32/server.py        (a "pretend ESP32" for testing)
"""
import json
import socket


def send_all(conn, data):
    while data:
        sent = conn.send(data)
        data = data[sent:]


def serve(handler, host="0.0.0.0", port=8266, ready=None, max_connections=None):
    """Answers every line with handler(dict) -> dict. ready(port) is called once listening."""
    server = socket.socket()
    try:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except (AttributeError, OSError):
        pass
    server.bind((host, port))
    server.listen(1)
    if ready:
        ready(server.getsockname()[1])
    served = 0
    while max_connections is None or served < max_connections:
        conn, _ = server.accept()
        served += 1
        buffer = b""
        try:
            while True:
                data = conn.recv(1024)
                if not data:
                    break
                buffer += data
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    if not line.strip():
                        continue
                    try:
                        reply = handler(json.loads(line.decode()))
                    except ValueError:
                        reply = {"type": "error", "message": "not valid JSON"}
                    send_all(conn, (json.dumps(reply) + "\n").encode())
        except OSError:
            pass                      # the PC went away: wait for the next connection
        finally:
            conn.close()
    server.close()


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "simulator"))
    from node import Node
    print("Pretend ESP32 listening on port 8266 (Ctrl+C to stop)")
    serve(Node().handle, port=8266)
