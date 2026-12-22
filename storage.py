import json
from hashlib import sha256


def split(data, size=65536):
    return [data[i:i + size] for i in range(0, len(data), size)]


def cid(data):
    return sha256(data).hexdigest()


def manifest(parts):
    ids = [cid(part) for part in parts]
    return json.dumps({"chunks": ids}, separators=(",", ":")).encode()


def join(info, get_block):
    ids = json.loads(info)["chunks"]
    return b"".join(get_block(key) for key in ids)
