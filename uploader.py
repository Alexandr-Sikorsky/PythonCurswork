import os
import random
from io import BytesIO

import httpx
from fastapi import FastAPI, HTTPException
from PIL import Image, ImageDraw

app = FastAPI(title="uploader")
node = os.environ["NODE_URL"]


def picture():
    img = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(img)
    for y in range(0, 512, 32):
        for x in range(0, 512, 32):
            color = random.randint(0, 0xffffff)
            draw.rectangle((x, y, x + 31, y + 31), fill=color)
    buf = BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@app.post("/upload", summary="Создать мозаику PNG и загрузить её на первую ноду")
def upload():
    files = {"file": ("mosaic.png", picture(), "image/png")}
    try:
        res = httpx.put(node + "/files", files=files, timeout=90, trust_env=False)
        res.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(502, "Ошибка загрузки на первую ноду")
    return res.json()
