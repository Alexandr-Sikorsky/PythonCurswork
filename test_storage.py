import json

from storage import split, cid, manifest, join


def test_split():
    assert split(b"abcdefgh", 3) == [b"abc", b"def", b"gh"]
    assert split(b"abcdef", 3) == [b"abc", b"def"]
    assert split(b"") == []


def test_cid():
    assert cid(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_manifest():
    parts = [b"ab", b"cd", b"ab"]
    info = json.loads(manifest(parts))
    assert info["chunks"] == [cid(b"ab"), cid(b"cd"), cid(b"ab")]
    assert cid(manifest(parts)) != cid(manifest([b"ab", b"ce", b"ab"]))


def test_join():
    blocks = {"a": b"12", "b": b"34"}
    info = b'{"chunks":["b","a","b"]}'
    assert join(info, blocks.get) == b"341234"
    assert join(manifest([]), blocks.get) == b""
