import asyncio
from contextlib import asynccontextmanager, suppress

import httpx
import psycopg
from fastapi import FastAPI, File, HTTPException, Response

import db
from storage import cid, split, manifest, join


async def heartbeat():
    while True:
        await asyncio.sleep(5)
        try:
            await asyncio.to_thread(db.register)
        except psycopg.OperationalError as err:
            print(err)


@asynccontextmanager
async def lifespan(app):
    db.init()
    db.register()
    task = asyncio.create_task(heartbeat())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


app = FastAPI(title="ipfs-node", lifespan=lifespan)


@app.get("/peers", summary="Адреса соседних узлов")
def peers():
    return db.peers()


def store(data):
    parts = split(data)
    info = manifest(parts)
    key = cid(info)
    with psycopg.connect(db.url) as con:
        for part in parts:
            db.save(con, "blocks", cid(part), part)
        db.save(con, "manifests", key, info)
    return key


@app.put("/replica", summary="Принять копию без повторной рассылки")
def replica(file: bytes = File()):
    return {"cid": store(file)}


@app.put("/files", summary="Загрузить файл и отправить копии соседям")
def upload(file: bytes = File()):
    key = store(file)
    copies = []
    with httpx.Client(timeout=30, trust_env=False) as client:
        for url in db.peers():
            try:
                res = client.put(url + "/replica", files={"file": ("copy", file)})
                if res.is_success and res.json()["cid"] == key:
                    copies.append(url)
            except httpx.HTTPError:
                continue
    return {"cid": key, "copies": copies}


def fetch(table, key, local=False):
    data = db.read(table, key)
    if data is not None:
        return data

    if not local:
        for url in db.peers():
            try:
                res = httpx.get(f"{url}/{table}/{key}", params={"local": True}, trust_env=False)
            except httpx.HTTPError:
                continue
            if res.status_code == 200 and cid(res.content) == key:
                with psycopg.connect(db.url) as con:
                    db.save(con, table, key, res.content)
                return res.content

    raise HTTPException(404, "Данные не найдены")


@app.get("/manifests/{cid}", summary="Получить манифест")
def get_manifest(cid: str, local: bool = False):
    return Response(fetch("manifests", cid, local), media_type="application/json")


@app.get("/blocks/{cid}", summary="Получить один блок", response_class=Response)
def get_block(cid: str, local: bool = False):
    return Response(fetch("blocks", cid, local), media_type="application/octet-stream")


@app.get("/files/{cid}", summary="Скачать файл", response_class=Response)
def download(cid: str):
    info = fetch("manifests", cid)
    data = join(info, lambda key: fetch("blocks", key))
    headers = {"Content-Disposition": 'attachment; filename="file.bin"'}
    return Response(data, media_type="application/octet-stream", headers=headers)
