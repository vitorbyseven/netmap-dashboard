import os
import random
import sqlite3
import time
from typing import Any, Dict, List, Optional

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
UPLOADS_DIR = os.path.join(DATA_DIR, "uploads")
DB_PATH = os.path.join(DATA_DIR, "netmap.db")


def get_connection() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SAMPLE_BLUEPRINT_SVG = """<svg viewBox="0 0 1000 580" xmlns="http://www.w3.org/2000/svg">
  <rect x="0" y="0" width="1000" height="580" fill="#0b1526"/>
  <g stroke="#22578a" stroke-width="2" fill="none">
    <rect x="40" y="35" width="920" height="510" rx="6"/>
    <line x1="250" y1="35" x2="250" y2="230"/>
    <line x1="40" y1="230" x2="250" y2="230"/>
    <line x1="40" y1="395" x2="250" y2="395"/>
    <line x1="250" y1="395" x2="250" y2="545"/>
    <line x1="520" y1="35" x2="520" y2="210"/>
    <line x1="710" y1="35" x2="710" y2="210"/>
    <line x1="520" y1="210" x2="960" y2="210"/>
    <rect x="430" y="195" width="210" height="65" fill="#0f233d"/>
    <line x1="482" y1="195" x2="482" y2="260"/>
    <line x1="534" y1="195" x2="534" y2="260"/>
    <line x1="586" y1="195" x2="586" y2="260"/>
  </g>
  <g fill="#4da3ff" font-family="monospace" font-size="11" opacity="0.85">
    <text x="55" y="58">SALA REUNIÃO</text>
    <text x="55" y="252">COPA</text>
    <text x="65" y="430">DIRETORIA</text>
    <text x="275" y="65">ÁREA DE TRABALHO</text>
    <text x="444" y="232">ELEV</text>
    <text x="496" y="232">ELEV</text>
    <text x="548" y="232">ELEV</text>
    <text x="600" y="232">ELEV</text>
  </g>
  <g stroke="#1c446b" stroke-width="1.2" fill="#0e1e36" opacity="0.75">
    <rect x="280" y="285" width="38" height="22" rx="2"/>
    <rect x="330" y="285" width="38" height="22" rx="2"/>
    <rect x="380" y="285" width="38" height="22" rx="2"/>
    <rect x="280" y="340" width="38" height="22" rx="2"/>
    <rect x="330" y="340" width="38" height="22" rx="2"/>
    <rect x="380" y="340" width="38" height="22" rx="2"/>
    <rect x="550" y="285" width="38" height="22" rx="2"/>
    <rect x="600" y="285" width="38" height="22" rx="2"/>
    <rect x="650" y="285" width="38" height="22" rx="2"/>
    <rect x="550" y="340" width="38" height="22" rx="2"/>
    <rect x="600" y="340" width="38" height="22" rx="2"/>
    <rect x="650" y="340" width="38" height="22" rx="2"/>
  </g>
</svg>"""


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS floors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            subtitle TEXT NOT NULL,
            blueprint_svg TEXT NOT NULL,
            original_image_url TEXT
        );

        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            floor_id INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            device_type TEXT NOT NULL CHECK (device_type IN ('AP', 'SWITCH')),
            ip_address TEXT NOT NULL,
            coord_x REAL NOT NULL,
            coord_y REAL NOT NULL,
            uplink_switch_id INTEGER REFERENCES devices(id) ON DELETE SET NULL,
            switch_port TEXT,
            location_label TEXT NOT NULL,
            rack_label TEXT,
            profile_badge TEXT,
            ssids TEXT,
            model TEXT,
            serial_number TEXT,
            is_online INTEGER NOT NULL DEFAULT 1,
            last_latency_ms REAL,
            updated_at INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ping_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
            latency_ms REAL,
            is_online INTEGER NOT NULL,
            recorded_at INTEGER NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_ping_device_time
            ON ping_history(device_id, id DESC);
        """
    )

    if cur.execute("SELECT COUNT(*) FROM floors").fetchone()[0] == 0:
        seed_demo_data(cur)

    conn.commit()
    conn.close()


def seed_demo_data(cur: sqlite3.Cursor) -> None:
    now = int(time.time())
    cur.executemany(
        "INSERT INTO floors (id, name, subtitle, blueprint_svg, original_image_url) VALUES (?, ?, ?, ?, ?)",
        [
            (9, "9º ANDAR", "7 APs • 5 sw", SAMPLE_BLUEPRINT_SVG, None),
            (8, "8º ANDAR", "1 AP • 1 sw", SAMPLE_BLUEPRINT_SVG, None),
            (7, "7º ANDAR", "1 AP • 1 sw", SAMPLE_BLUEPRINT_SVG, None),
        ],
    )

    devices_seed = [
        (1, 9, "S91", "SWITCH", "127.0.0.1", 310, 140, None, None, "Rack Principal 9º", "Rack Área de Trabalho 9º", "Core/Access", None, "Catalyst 9200L-24P", "FJC2410S91", 1, 6.0, now),
        (2, 9, "S92", "SWITCH", "127.0.0.1", 345, 140, None, None, "Rack Principal 9º", "Rack Área de Trabalho 9º", "Access", None, "Catalyst 9200L-24P", "FJC2410S92", 1, 6.5, now),
        (3, 9, "S93", "SWITCH", "127.0.0.1", 380, 140, None, None, "Rack Principal 9º", "Rack Área de Trabalho 9º", "Access", None, "Catalyst 9200L-24P", "FJC2410S93", 1, 7.0, now),
        (4, 9, "S94", "SWITCH", "127.0.0.1", 415, 140, None, None, "Rack Principal 9º", "Rack Área de Trabalho 9º", "Access", None, "Catalyst 9200L-24P", "FJC2410S94", 1, 7.0, now),
        (5, 9, "S95", "SWITCH", "127.0.0.1", 450, 140, None, None, "Rack Principal 9º", "Rack Área de Trabalho 9º", "Access", None, "Catalyst 9200L-24P", "FJC2410S95", 1, 7.2, now),

        (6, 9, "9A-AP02", "AP", "127.0.0.1", 205, 295, 4, "16", "Área de trabalho • 9º andar", "Área de Trabalho 9º", "Perfil Administrativo", "Portable,ADMCV,ASSOCIADOS,Wi-Fi Casa & Vídeo,CONSULTING", "CW9162I-B", "FOC26159A02", 1, 11.0, now),
        (7, 9, "9A-AP03", "AP", "127.0.0.1", 285, 110, 1, "04", "Corredor Norte • 9º andar", "Área de Trabalho 9º", "Perfil Administrativo", "Portable,ADMCV,CONSULTING", "CW9162I-B", "FOC26159A03", 1, 9.0, now),
        (8, 9, "9A-AP04", "AP", "127.0.0.1", 375, 265, 2, "08", "Área de trabalho • 9º andar", "Área de Trabalho 9º", "Perfil Administrativo", "Portable,ADMCV,ASSOCIADOS", "CW9162I-B", "FOC26159A04", 1, 10.0, now),
        (9, 9, "9A-AP05", "AP", "127.0.0.1", 620, 255, 3, "12", "Área de trabalho Leste • 9º andar", "Área de Trabalho 9º", "Perfil Administrativo", "Portable,ADMCV,CONSULTING", "CW9162I-B", "FOC26159A05", 1, 12.0, now),
        (10, 9, "9A-AP01", "AP", "127.0.0.1", 155, 445, 5, "02", "Diretoria • 9º andar", "Rack Diretoria 9º", "Perfil Executivo", "Portable,ADMCV,CONSULTING", "CW9162I-B", "FOC26159A01", 1, 8.5, now),
        (11, 9, "9A-AP07", "AP", "127.0.0.1", 435, 435, 4, "20", "Área de trabalho Sul • 9º andar", "Área de Trabalho 9º", "Perfil Administrativo", "Portable,ADMCV,ASSOCIADOS", "CW9162I-B", "FOC26159A07", 1, 13.0, now),
        (12, 9, "9A-AP06", "AP", "127.0.0.1", 795, 455, 5, "18", "Ala Sudeste • 9º andar", "Área de Trabalho 9º", "Perfil Administrativo", "Portable,ADMCV,CONSULTING", "CW9162I-B", "FOC26159A06", 1, 14.0, now),

        (13, 8, "S81", "SWITCH", "127.0.0.1", 330, 140, None, None, "Rack 8º Andar", "Rack 8º", "Access", None, "Catalyst 9200L-24P", "FJC2410S81", 1, 6.5, now),
        (14, 8, "8A-AP01", "AP", "127.0.0.1", 340, 290, 13, "01", "Área de trabalho • 8º andar", "Rack 8º", "Perfil Administrativo", "Portable,ADMCV", "CW9162I-B", "FOC26158A01", 1, 10.5, now),
        (15, 7, "S71", "SWITCH", "127.0.0.1", 330, 140, None, None, "Rack 7º Andar", "Rack 7º", "Access", None, "Catalyst 9200L-24P", "FJC2410S71", 1, 7.0, now),
        (16, 7, "7A-AP01", "AP", "127.0.0.1", 520, 310, 15, "01", "Área de trabalho • 7º andar", "Rack 7º", "Perfil Administrativo", "Portable,ADMCV", "CW9162I-B", "FOC26157A01", 1, 11.5, now),
    ]

    cur.executemany(
        """
        INSERT INTO devices (
            id, floor_id, name, device_type, ip_address, coord_x, coord_y,
            uplink_switch_id, switch_port, location_label, rack_label,
            profile_badge, ssids, model, serial_number, is_online,
            last_latency_ms, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        devices_seed,
    )

    ping_rows = []
    for dev in devices_seed:
        dev_id = dev[0]
        base_lat = dev[16] or 10.0
        for i in range(30):
            ts = now - (30 - i) * 5
            lat = round(max(1.0, base_lat + random.uniform(-3.0, 4.0)), 1)
            ping_rows.append((dev_id, lat, 1, ts))

    cur.executemany(
        "INSERT INTO ping_history (device_id, latency_ms, is_online, recorded_at) VALUES (?, ?, ?, ?)",
        ping_rows,
    )


def record_ping_result(device_id: int, is_online: bool, latency_ms: Optional[float]) -> None:
    conn = get_connection()
    cur = conn.cursor()
    now = int(time.time())
    online_int = 1 if is_online else 0

    cur.execute(
        "INSERT INTO ping_history (device_id, latency_ms, is_online, recorded_at) VALUES (?, ?, ?, ?)",
        (device_id, latency_ms, online_int, now),
    )

    cur.execute(
        """
        DELETE FROM ping_history
        WHERE device_id = ?
          AND id NOT IN (
              SELECT id FROM ping_history
              WHERE device_id = ?
              ORDER BY id DESC
              LIMIT 30
          )
        """,
        (device_id, device_id),
    )

    cur.execute(
        """
        UPDATE devices
        SET is_online = ?, last_latency_ms = ?, updated_at = ?
        WHERE id = ?
        """,
        (online_int, latency_ms if is_online else None, now, device_id),
    )

    conn.commit()
    conn.close()


def get_all_devices() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM devices ORDER BY id ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_floor_map_payload(floor_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    floor = conn.execute("SELECT * FROM floors WHERE id = ?", (floor_id,)).fetchone()
    if not floor:
        conn.close()
        return None

    all_floors = [dict(r) for r in conn.execute("SELECT * FROM floors ORDER BY id DESC").fetchall()]
    all_devices = [dict(r) for r in conn.execute("SELECT * FROM devices ORDER BY id ASC").fetchall()]
    device_by_id = {d["id"]: d for d in all_devices}

    total_aps = sum(1 for d in all_devices if d["device_type"] == "AP")
    online_aps = sum(1 for d in all_devices if d["device_type"] == "AP" and d["is_online"])
    total_sw = sum(1 for d in all_devices if d["device_type"] == "SWITCH")
    online_sw = sum(1 for d in all_devices if d["device_type"] == "SWITCH" and d["is_online"])

    floor_summaries = []
    for fl in all_floors:
        fl_devs = [d for d in all_devices if d["floor_id"] == fl["id"]]
        fl_aps = sum(1 for d in fl_devs if d["device_type"] == "AP")
        fl_sw = sum(1 for d in fl_devs if d["device_type"] == "SWITCH")
        floor_summaries.append(
            {
                "id": fl["id"],
                "name": fl["name"],
                "subtitle": f"{fl_aps} APs • {fl_sw} sw",
                "ap_count": fl_aps,
                "switch_count": fl_sw,
            }
        )

    floor_devices = [d for d in all_devices if d["floor_id"] == floor_id]
    floor_switches = [
        {"id": d["id"], "name": d["name"], "ip_address": d["ip_address"]}
        for d in floor_devices
        if d["device_type"] == "SWITCH"
    ]

    enriched_devices = []
    links = []

    for dev in floor_devices:
        pings = [
            dict(p)
            for p in conn.execute(
                """
                SELECT latency_ms, is_online, recorded_at
                FROM ping_history
                WHERE device_id = ?
                ORDER BY id ASC
                """,
                (dev["id"],),
            ).fetchall()
        ]

        uplink_sw = device_by_id.get(dev["uplink_switch_id"]) if dev["uplink_switch_id"] else None
        dev_copy = dict(dev)
        dev_copy["ssids_list"] = [s.strip() for s in (dev["ssids"] or "").split(",") if s.strip()]
        dev_copy["pings"] = pings
        dev_copy["uplink_switch"] = (
            {
                "id": uplink_sw["id"],
                "name": uplink_sw["name"],
                "ip_address": uplink_sw["ip_address"],
                "coord_x": uplink_sw["coord_x"],
                "coord_y": uplink_sw["coord_y"],
                "rack_label": uplink_sw["rack_label"],
                "is_online": bool(uplink_sw["is_online"]),
                "latency_ms": uplink_sw["last_latency_ms"],
                "port": dev["switch_port"],
            }
            if uplink_sw
            else None
        )
        enriched_devices.append(dev_copy)

        if uplink_sw and uplink_sw["floor_id"] == floor_id:
            links.append(
                {
                    "source_id": uplink_sw["id"],
                    "source_name": uplink_sw["name"],
                    "source_x": uplink_sw["coord_x"],
                    "source_y": uplink_sw["coord_y"],
                    "target_id": dev["id"],
                    "target_name": dev["name"],
                    "target_x": dev["coord_x"],
                    "target_y": dev["coord_y"],
                    "port": dev["switch_port"],
                    "active": bool(dev["is_online"] and uplink_sw["is_online"]),
                }
            )

    conn.close()

    return {
        "floor": dict(floor),
        "floors": floor_summaries,
        "floor_switches": floor_switches,
        "summary": {
            "total_aps": total_aps,
            "online_aps": online_aps,
            "total_switches": total_sw,
            "online_switches": online_sw,
        },
        "devices": enriched_devices,
        "links": links,
    }


def update_device_position(device_id: int, coord_x: float, coord_y: float) -> bool:
    conn = get_connection()
    cur = conn.execute(
        "UPDATE devices SET coord_x = ?, coord_y = ? WHERE id = ?",
        (coord_x, coord_y, device_id),
    )
    conn.commit()
    changed = cur.rowcount > 0
    conn.close()
    return changed


def create_device(payload: Dict[str, Any]) -> int:
    conn = get_connection()
    now = int(time.time())
    cur = conn.execute(
        """
        INSERT INTO devices (
            floor_id, name, device_type, ip_address, coord_x, coord_y,
            uplink_switch_id, switch_port, location_label, rack_label,
            profile_badge, ssids, model, serial_number, is_online,
            last_latency_ms, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 10.0, ?)
        """,
        (
            payload["floor_id"],
            payload["name"],
            payload["device_type"],
            payload["ip_address"],
            payload.get("coord_x", 450.0),
            payload.get("coord_y", 300.0),
            payload.get("uplink_switch_id"),
            payload.get("switch_port"),
            payload.get("location_label", "Área de trabalho"),
            payload.get("rack_label", "Rack Principal"),
            payload.get("profile_badge", "Perfil Administrativo"),
            payload.get("ssids", "Portable,ADMCV"),
            payload.get("model", "EVE-NG Node"),
            payload.get("serial_number", "LAB-001"),
            now,
        ),
    )
    new_id = cur.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_device(device_id: int, payload: Dict[str, Any]) -> bool:
    conn = get_connection()
    now = int(time.time())
    cur = conn.execute(
        """
        UPDATE devices
        SET name = ?,
            device_type = ?,
            ip_address = ?,
            uplink_switch_id = ?,
            switch_port = ?,
            location_label = ?,
            rack_label = ?,
            profile_badge = ?,
            ssids = ?,
            model = ?,
            serial_number = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            payload["name"],
            payload["device_type"],
            payload["ip_address"],
            payload.get("uplink_switch_id"),
            payload.get("switch_port"),
            payload.get("location_label", "Área de trabalho"),
            payload.get("rack_label", "Rack Principal"),
            payload.get("profile_badge", "Perfil Administrativo"),
            payload.get("ssids", ""),
            payload.get("model", ""),
            payload.get("serial_number", ""),
            now,
            device_id,
        ),
    )
    conn.commit()
    changed = cur.rowcount > 0
    conn.close()
    return changed


def delete_device(device_id: int) -> bool:
    conn = get_connection()
    cur = conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))
    conn.commit()
    changed = cur.rowcount > 0
    conn.close()
    return changed


def update_floor_plan(floor_id: int, mode: str, value: str) -> bool:
    conn = get_connection()
    if mode == "blueprint":
        cur = conn.execute("UPDATE floors SET blueprint_svg = ? WHERE id = ?", (value, floor_id))
    else:
        cur = conn.execute("UPDATE floors SET original_image_url = ? WHERE id = ?", (value, floor_id))
    conn.commit()
    changed = cur.rowcount > 0
    conn.close()
    return changed
