"""
Milestone 2 — Cau hinh & Export Root Rule Chain cho SmartRoom Mini (TV 3)
Chuc nang (Idempotent):
1. Dang nhap Tenant Admin tren ThingsBoard CE (doc tu .env).
2. Giu nguyen cac node goc he thong (Message Type Switch, Save Timeseries, Save Attributes, RPC...)
   va bo sung nhanh SmartRoom Mini:
   - Validate SmartRoom Telemetry (loc payload rong, sai kieu du lieu, temp/hum/light/motion ngoai nguong)
   - Overheat Alarm: temp > 38C -> MAJOR Alarm | temp <= 35C -> Clear Alarm
   - Intrusion Alarm: Fetch away_mode -> away_mode == true && motion == 1 -> CRITICAL Alarm | away_mode == false -> Clear Alarm
3. Cap nhat metadata vao Root Rule Chain va export JSON sach ra backend/thingsboard/rule_chains/smartroom_root_rule.json.
"""

import json
import os
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
EXPORT_PATH = os.path.join(REPO_ROOT, "backend", "thingsboard", "rule_chains", "smartroom_root_rule.json")


def load_env(path: str) -> dict:
    env = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def make_filter_node(name: str, js_script: str, x: int, y: int) -> dict:
    return {
        "name": name,
        "type": "org.thingsboard.rule.engine.filter.TbJsFilterNode",
        "debugMode": False,
        "singletonMode": False,
        "configuration": {
            "scriptLang": "JS",
            "jsScript": js_script,
            "tbelScript": js_script,
        },
        "additionalInfo": {"description": name, "layoutX": x, "layoutY": y},
    }


def make_create_alarm_node(name: str, alarm_type: str, severity: str, details_js: str, x: int, y: int) -> dict:
    return {
        "name": name,
        "type": "org.thingsboard.rule.engine.action.TbCreateAlarmNode",
        "debugMode": False,
        "singletonMode": False,
        "configuration": {
            "alarmType": alarm_type,
            "scriptLang": "JS",
            "alarmDetailsBuildJs": details_js,
            "alarmDetailsBuildTbel": "var details = {}; return details;",
            "severity": severity,
            "propagate": True,
            "propagateToOwner": True,
            "propagateToTenant": False,
            "useMessageAlarmData": False,
            "overwriteAlarmDetails": False,
            "dynamicSeverity": False,
            "relationTypes": [],
        },
        "additionalInfo": {"description": f"Tao Alarm {alarm_type} ({severity})", "layoutX": x, "layoutY": y},
    }


def make_clear_alarm_node(name: str, alarm_type: str, details_js: str, x: int, y: int) -> dict:
    return {
        "name": name,
        "type": "org.thingsboard.rule.engine.action.TbClearAlarmNode",
        "debugMode": False,
        "singletonMode": False,
        "configuration": {
            "alarmType": alarm_type,
            "scriptLang": "JS",
            "alarmDetailsBuildJs": details_js,
            "alarmDetailsBuildTbel": "var details = {}; return details;",
        },
        "additionalInfo": {"description": f"Tu xoa Alarm {alarm_type}", "layoutX": x, "layoutY": y},
    }


def main():
    env = load_env(ENV_PATH)
    base_url = env.get("TB_BASE_URL", "http://localhost:8080").rstrip("/")

    r_login = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": "tenant@thingsboard.org", "password": env["TB_TENANT_NEW_PASS"]},
        timeout=10,
    )
    r_login.raise_for_status()
    hdrs = {
        "Content-Type": "application/json",
        "X-Authorization": f"Bearer {r_login.json()['token']}",
    }

    # Tim Root Rule Chain
    rcs = requests.get(f"{base_url}/api/ruleChains", headers=hdrs, params={"pageSize": 50, "page": 0}, timeout=10).json()["data"]
    root_rc = next((c for c in rcs if c.get("root")), None)
    if not root_rc:
        raise RuntimeError("Khong tim thay Root Rule Chain tren ThingsBoard!")
    rc_id = root_rc["id"]["id"]

    # Doc metadata hien tai de giu lai cac core nodes chuan cua ThingsBoard
    cur_meta = requests.get(f"{base_url}/api/ruleChain/{rc_id}/metadata", headers=hdrs, timeout=10).json()
    core_names = [
        "Save Timeseries",
        "Save Client Attributes",
        "Message Type Switch",
        "Log RPC from Device",
        "Log Other",
        "RPC Call Request",
        "Device Profile Node",
    ]
    by_name = {n["name"]: n for n in cur_meta.get("nodes", [])}
    missing = [nm for nm in core_names if nm not in by_name]
    if missing:
        raise RuntimeError(f"Thieu core nodes trong Root Rule Chain: {missing}")

    nodes = [by_name[nm] for nm in core_names]
    # Indices:
    # 0: Save Timeseries
    # 1: Save Client Attributes
    # 2: Message Type Switch
    # 3: Log RPC from Device
    # 4: Log Other
    # 5: RPC Call Request
    # 6: Device Profile Node

    validate_js = (
        "if (msg.temp == null && msg.hum == null && msg.light_pct == null && msg.motion == null) { return false; }\n"
        "if (msg.temp != null && (typeof msg.temp !== 'number' || isNaN(msg.temp) || msg.temp < -20 || msg.temp > 100)) { return false; }\n"
        "if (msg.hum != null && (typeof msg.hum !== 'number' || isNaN(msg.hum) || msg.hum < 0 || msg.hum > 100)) { return false; }\n"
        "if (msg.light_pct != null && (typeof msg.light_pct !== 'number' || isNaN(msg.light_pct) || msg.light_pct < 0 || msg.light_pct > 100)) { return false; }\n"
        "if (msg.motion != null && (typeof msg.motion !== 'number' || (msg.motion !== 0 && msg.motion !== 1))) { return false; }\n"
        "return true;"
    )

    nodes.extend([
        # 7: Validate SmartRoom Telemetry
        make_filter_node("Validate SmartRoom Telemetry", validate_js, 580, 120),
        # 8: Log Invalid Telemetry
        {
            "name": "Log Invalid Telemetry",
            "type": "org.thingsboard.rule.engine.action.TbLogNode",
            "debugMode": False,
            "singletonMode": False,
            "configuration": {
                "scriptLang": "JS",
                "jsScript": "return '\\n[REJECTED TELEMETRY]\\n' + JSON.stringify(msg);",
                "tbelScript": "return '\\n[REJECTED TELEMETRY]\\n' + JSON.stringify(msg);",
            },
            "additionalInfo": {"description": "Ghi log ban tin sai dinh dang", "layoutX": 580, "layoutY": 20},
        },
        # 9: Check Overheat (>38C)
        make_filter_node("Check Overheat (>38C)", "return typeof msg.temp === 'number' && msg.temp > 38;", 1120, 40),
        # 10: Create Overheat Alarm (MAJOR)
        make_create_alarm_node(
            "Create Overheat Alarm",
            "Overheat",
            "MAJOR",
            "var details = {}; details.temp = msg.temp; return details;",
            1420, 20,
        ),
        # 11: Check Safe Temp (<=35C)
        make_filter_node("Check Safe Temp (<=35C)", "return typeof msg.temp === 'number' && msg.temp <= 35;", 1420, 110),
        # 12: Clear Overheat Alarm
        make_clear_alarm_node(
            "Clear Overheat Alarm",
            "Overheat",
            "var details = {}; details.temp = msg.temp; return details;",
            1720, 110,
        ),
        # 13: Fetch away_mode Attribute
        {
            "name": "Fetch away_mode Attribute",
            "type": "org.thingsboard.rule.engine.metadata.TbGetAttributesNode",
            "debugMode": False,
            "singletonMode": False,
            "configuration": {
                "fetchTo": "METADATA",
                "clientAttributeNames": ["away_mode"],
                "sharedAttributeNames": [],
                "serverAttributeNames": [],
                "latestTsKeyNames": [],
                "tellFailureIfAbsent": False,
                "getLatestValueWithTs": False,
            },
            "additionalInfo": {"description": "Doc trang thai away_mode tu Client Attributes", "layoutX": 1120, "layoutY": 220},
        },
        # 14: Check Intrusion (Away & Motion)
        make_filter_node(
            "Check Intrusion (Away & Motion)",
            "return metadata.cs_away_mode === 'true' && msg.motion === 1;",
            1420, 220,
        ),
        # 15: Create Intrusion Alarm (CRITICAL)
        make_create_alarm_node(
            "Create Intrusion Alarm",
            "Intrusion",
            "CRITICAL",
            "var details = {}; details.motion = msg.motion; return details;",
            1720, 200,
        ),
        # 16: Check Away Off
        make_filter_node(
            "Check Away Off",
            "return metadata.cs_away_mode === 'false' || msg.motion === 0;",
            1720, 290,
        ),
        # 17: Clear Intrusion Alarm
        make_clear_alarm_node(
            "Clear Intrusion Alarm",
            "Intrusion",
            "var details = {}; return details;",
            2020, 290,
        ),
    ])

    connections = [
        {"fromIndex": 6, "toIndex": 2, "type": "Success"},
        {"fromIndex": 2, "toIndex": 7, "type": "Post telemetry"},
        {"fromIndex": 2, "toIndex": 1, "type": "Post attributes"},
        {"fromIndex": 2, "toIndex": 3, "type": "RPC Request from Device"},
        {"fromIndex": 2, "toIndex": 4, "type": "Other"},
        {"fromIndex": 2, "toIndex": 5, "type": "RPC Request to Device"},
        # Validation branch
        {"fromIndex": 7, "toIndex": 0, "type": "True"},
        {"fromIndex": 7, "toIndex": 8, "type": "False"},
        # Overheat Alarm branch
        {"fromIndex": 0, "toIndex": 9, "type": "Success"},
        {"fromIndex": 9, "toIndex": 10, "type": "True"},
        {"fromIndex": 9, "toIndex": 11, "type": "False"},
        {"fromIndex": 11, "toIndex": 12, "type": "True"},
        # Intrusion Alarm branch
        {"fromIndex": 0, "toIndex": 13, "type": "Success"},
        {"fromIndex": 13, "toIndex": 14, "type": "Success"},
        {"fromIndex": 14, "toIndex": 15, "type": "True"},
        {"fromIndex": 14, "toIndex": 16, "type": "False"},
        {"fromIndex": 16, "toIndex": 17, "type": "True"},
    ]

    new_meta = {
        "ruleChainId": {"entityType": "RULE_CHAIN", "id": rc_id},
        "firstNodeIndex": 6,
        "nodes": nodes,
        "connections": connections,
        "ruleChainConnections": cur_meta.get("ruleChainConnections", []),
    }

    rs = requests.post(f"{base_url}/api/ruleChain/metadata", headers=hdrs, json=new_meta, timeout=15)
    if rs.status_code != 200:
        raise RuntimeError(f"Cap nhat Rule Chain that bai ({rs.status_code}): {rs.text}")

    saved_meta = rs.json()

    # Export JSON sach ra repo (loai bo ID noi bo de import de dang tren moi may)
    clean_nodes = []
    for n in saved_meta.get("nodes", []):
        clean_nodes.append({
            "name": n.get("name"),
            "type": n.get("type"),
            "debugMode": n.get("debugMode", False),
            "singletonMode": n.get("singletonMode", False),
            "configuration": n.get("configuration"),
            "additionalInfo": n.get("additionalInfo"),
        })

    export_obj = {
        "ruleChain": {
            "name": "SmartRoom Root Rule Chain",
            "type": "CORE",
            "root": True,
            "debugMode": False,
        },
        "metadata": {
            "firstNodeIndex": saved_meta.get("firstNodeIndex", 6),
            "nodes": clean_nodes,
            "connections": saved_meta.get("connections", []),
            "ruleChainConnections": [],
        },
    }
    os.makedirs(os.path.dirname(EXPORT_PATH), exist_ok=True)
    with open(EXPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(export_obj, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"[M2][RC] Da cap nhat Root Rule Chain ({len(clean_nodes)} nodes, {len(connections)} connections)!")
    print(f"[M2][RC] Da export sach ra: {EXPORT_PATH}")


if __name__ == "__main__":
    main()
