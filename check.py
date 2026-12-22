import json
import os
import subprocess
from urllib.request import Request, urlopen


def compose(*args):
    subprocess.run(["docker", "compose", *args], check=True)


def send(data):
    body = (b'--ipfs-test\r\n'
            b'Content-Disposition: form-data; name="file"; filename="test.bin"\r\n'
            b'Content-Type: application/octet-stream\r\n\r\n'
            + data + b'\r\n--ipfs-test--\r\n')
    headers = {"Content-Type": "multipart/form-data; boundary=ipfs-test"}
    req = Request("http://127.0.0.1:8001/files", body, headers, method="PUT")
    with urlopen(req, timeout=90) as res:
        return json.load(res)["cid"]


def check():
    compose("up", "-d", "--build", "--wait")
    data = os.urandom(150000)
    key = send(data)
    print("CID", key)
    try:
        compose("stop", "node1")
        with urlopen(f"http://127.0.0.1:8002/files/{key}", timeout=30) as res:
            if res.read() != data:
                raise ValueError("Содержимое файлов отличается")
        print("Проверка пройдена. Все 150000 байт совпали.")
    finally:
        compose("up", "-d", "--wait", "node1")


if __name__ == "__main__":
    check()
