import asyncio
import re
import time
from typing import Optional, Tuple

from app.database import get_all_devices, record_ping_result

LATENCY_RE = re.compile(r"time[=<]\s*(\d+(?:\.\d+)?)\s*ms", re.IGNORECASE)


async def ping_host(ip_address: str, timeout_sec: int = 1) -> Tuple[bool, Optional[float]]:
    try:
        proc = await asyncio.create_subprocess_exec(
            "ping",
            "-c",
            "1",
            "-W",
            str(timeout_sec),
            ip_address,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout_sec + 1.5)
        if proc.returncode != 0:
            return False, None

        text = stdout.decode("utf-8", errors="ignore")
        match = LATENCY_RE.search(text)
        latency = float(match.group(1)) if match else 1.0
        return True, round(latency, 1)
    except Exception:
        return False, None


async def run_ping_loop(interval_sec: int = 5) -> None:
    while True:
        loop_start = time.monotonic()
        try:
            devices = get_all_devices()
            tasks = [ping_host(dev["ip_address"]) for dev in devices]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for dev, res in zip(devices, results):
                if isinstance(res, Exception):
                    record_ping_result(dev["id"], False, None)
                else:
                    is_online, latency = res
                    record_ping_result(dev["id"], is_online, latency)
        except Exception as exc:
            print(f"[pinger] erro no ciclo: {exc}")

        elapsed = time.monotonic() - loop_start
        await asyncio.sleep(max(1.0, interval_sec - elapsed))
