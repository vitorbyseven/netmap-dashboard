import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.database import (
    UPLOADS_DIR,
    create_device,
    delete_device,
    get_floor_map_payload,
    init_db,
    update_device,
    update_device_position,
    update_floor_plan,
)
from app.pinger import run_ping_loop
from app.snmp_client import query_snmp_device

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class PositionUpdate(BaseModel):
    coord_x: float
    coord_y: float


class DevicePayload(BaseModel):
    floor_id: int
    name: str
    device_type: str
    ip_address: str
    coord_x: float = 450.0
    coord_y: float = 300.0
    uplink_switch_id: Optional[int] = None
    switch_port: Optional[str] = None
    location_label: str = "Área de trabalho"
    rack_label: str = "Rack Principal"
    profile_badge: str = "Perfil Administrativo"
    ssids: str = "Portable,ADMCV"
    model: str = "EVE-NG Node"
    serial_number: str = "LAB-001"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    task = asyncio.create_task(run_ping_loop(interval_sec=5))
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="NetMap Topology Dashboard", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/floors/{floor_id}/map")
async def floor_map(floor_id: int):
    payload = get_floor_map_payload(floor_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Andar não encontrado")
    return JSONResponse(payload)


@app.post("/api/floors/{floor_id}/plan")
async def upload_floor_plan(
    floor_id: int,
    mode: str = Form(...),  # "blueprint" ou "original"
    file: UploadFile = File(...),
):
    content = await file.read()
    filename = file.filename or "planta"
    ext = os.path.splitext(filename)[1].lower()

    if mode == "blueprint" and ext == ".svg":
        svg_text = content.decode("utf-8", errors="ignore")
        ok = update_floor_plan(floor_id, "blueprint", svg_text)
    else:
        safe_name = f"floor_{floor_id}_{uuid.uuid4().hex[:8]}{ext or '.png'}"
        dest_path = os.path.join(UPLOADS_DIR, safe_name)
        with open(dest_path, "wb") as f:
            f.write(content)
        url = f"/uploads/{safe_name}"
        ok = update_floor_plan(floor_id, "original", url)

    if not ok:
        raise HTTPException(status_code=404, detail="Andar não encontrado")
    return {"status": "ok"}


@app.put("/api/devices/{device_id}/position")
async def set_position(device_id: int, body: PositionUpdate):
    ok = update_device_position(device_id, body.coord_x, body.coord_y)
    if not ok:
        raise HTTPException(status_code=404, detail="Dispositivo não encontrado")
    return {"status": "ok"}


@app.post("/api/devices")
async def add_device(body: DevicePayload):
    if body.device_type not in ("AP", "SWITCH"):
        raise HTTPException(status_code=400, detail="device_type deve ser AP ou SWITCH")
    dev_id = create_device(body.model_dump())
    return {"status": "ok", "id": dev_id}


@app.put("/api/devices/{device_id}")
async def edit_device(device_id: int, body: DevicePayload):
    if body.device_type not in ("AP", "SWITCH"):
        raise HTTPException(status_code=400, detail="device_type deve ser AP ou SWITCH")
    ok = update_device(device_id, body.model_dump())
    if not ok:
        raise HTTPException(status_code=404, detail="Dispositivo não encontrado")
    return {"status": "ok", "id": device_id}


@app.delete("/api/devices/{device_id}")
async def remove_device(device_id: int):
    ok = delete_device(device_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Dispositivo não encontrado")
    return {"status": "ok"}


@app.get("/api/snmp/probe")
async def snmp_probe(ip: str, community: str = "public"):
    data = await query_snmp_device(ip, community)
    return JSONResponse(data)
