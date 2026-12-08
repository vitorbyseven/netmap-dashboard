import asyncio
import shutil
from typing import Any, Dict, List


async def _run_cmd(cmd: List[str], timeout: float = 3.0) -> str:
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    if proc.returncode != 0:
        return ""
    return stdout.decode("utf-8", errors="ignore").strip()


async def query_snmp_device(ip_address: str, community: str = "public") -> Dict[str, Any]:
    """
    Tenta consultar sysName (1.3.6.1.2.1.1.5.0), sysDescr (1.3.6.1.2.1.1.1.0)
    e vizinhos LLDP (1.0.8802.1.1.2.1.4.1.1) via pysnmp ou snmpget/snmpwalk do sistema.
    """
    result: Dict[str, Any] = {
        "reachable": False,
        "sys_name": None,
        "sys_descr": None,
        "lldp_neighbors": [],
        "method": None,
    }

    # Tentativa 1: pysnmp-lextudio (puro Python)
    try:
        from pysnmp.hlapi.asyncio import (
            CommunityData,
            ContextData,
            ObjectIdentity,
            ObjectType,
            SnmpEngine,
            UdpTransportTarget,
            getCmd,
            nextCmd,
        )

        engine = SnmpEngine()
        target = UdpTransportTarget((ip_address, 161), timeout=1.5, retries=1)
        comm = CommunityData(community, mpModel=1)  # SNMPv2c

        err_ind, err_stat, _, var_binds = await getCmd(
            engine,
            comm,
            target,
            ContextData(),
            ObjectType(ObjectIdentity("1.3.6.1.2.1.1.5.0")),  # sysName
            ObjectType(ObjectIdentity("1.3.6.1.2.1.1.1.0")),  # sysDescr
        )

        if not err_ind and not err_stat and var_binds:
            result["reachable"] = True
            result["method"] = "pysnmp"
            result["sys_name"] = str(var_binds[0][1])
            result["sys_descr"] = str(var_binds[1][1])[:120]

            # Walk LLDP remSysName (1.0.8802.1.1.2.1.4.1.1.9) e remPortId (1.0.8802.1.1.2.1.4.1.1.7)
            neighbors_map: Dict[str, Dict[str, str]] = {}
            for oid_base, field in [
                ("1.0.8802.1.1.2.1.4.1.1.9", "remote_name"),
                ("1.0.8802.1.1.2.1.4.1.1.7", "remote_port"),
            ]:
                async for err_i, err_s, _, vbs in nextCmd(
                    engine,
                    comm,
                    target,
                    ContextData(),
                    ObjectType(ObjectIdentity(oid_base)),
                    lexicographicMode=False,
                ):
                    if err_i or err_s:
                        break
                    for oid, val in vbs:
                        suffix = str(oid).replace(oid_base + ".", "")
                        neighbors_map.setdefault(suffix, {})[field] = str(val)

            result["lldp_neighbors"] = list(neighbors_map.values())
            return result
    except ImportError:
        pass
    except Exception:
        pass

    # Tentativa 2: Fallback para snmpget / snmpwalk CLI (net-snmp no Ubuntu)
    if shutil.which("snmpget"):
        sys_name = await _run_cmd(
            ["snmpget", "-v2c", "-c", community, "-Oqv", "-t", "1", "-r", "1", ip_address, "1.3.6.1.2.1.1.5.0"]
        )
        if sys_name:
            result["reachable"] = True
            result["method"] = "net-snmp"
            result["sys_name"] = sys_name.strip('"')
            sys_descr = await _run_cmd(
                ["snmpget", "-v2c", "-c", community, "-Oqv", "-t", "1", "-r", "1", ip_address, "1.3.6.1.2.1.1.1.0"]
            )
            result["sys_descr"] = sys_descr.strip('"')[:120] if sys_descr else None

            if shutil.which("snmpwalk"):
                raw_names = await _run_cmd(
                    ["snmpwalk", "-v2c", "-c", community, "-Oq", "-t", "1", "-r", "1", ip_address, "1.0.8802.1.1.2.1.4.1.1.9"]
                )
                raw_ports = await _run_cmd(
                    ["snmpwalk", "-v2c", "-c", community, "-Oq", "-t", "1", "-r", "1", ip_address, "1.0.8802.1.1.2.1.4.1.1.7"]
                )
                ports_by_idx = {}
                for line in raw_ports.splitlines():
                    parts = line.split(" ", 1)
                    if len(parts) == 2:
                        idx = parts[0].split(".")[-2]
                        ports_by_idx[idx] = parts[1].strip('"')

                for line in raw_names.splitlines():
                    parts = line.split(" ", 1)
                    if len(parts) == 2:
                        idx = parts[0].split(".")[-2]
                        result["lldp_neighbors"].append(
                            {
                                "remote_name": parts[1].strip('"'),
                                "remote_port": ports_by_idx.get(idx, ""),
                            }
                        )

    return result
