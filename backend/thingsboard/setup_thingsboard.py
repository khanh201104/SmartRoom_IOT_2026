"""
Milestone 1 — Khoi tao & Nghiem thu ThingsBoard CE tu dong (TV 3)
Chuc nang:
1. Cho ThingsBoard san sang va do thoi gian khoi dong (NFR-07 <= 180s).
2. Doi toan bo mat khau mac dinh (sysadmin, tenant, customer) doc tu .env.
3. Tao Device Profile (SmartRoom_Profile), Device (SmartRoom_Node01) kem inactivityTimeout=20s.
4. Tao 2 Customer (SmartRoom_Room1, SmartRoom_Other), kich hoat user khong can SMTP & gan quyen so huu.
5. Chay 5 phep kiem thu Xac thuc & Co lap du lieu (200 / 401 / 403), khong in mat khau/token that ra man hinh.
"""

import argparse
import json
import os
import sys
import time
import urllib.parse
from datetime import datetime, timezone
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
RUNTIME_ENV_PATH = os.path.join(REPO_ROOT, ".env.runtime")
PROFILE_EXPORT_PATH = os.path.join(REPO_ROOT, "backend", "thingsboard", "device_profile.json")


def load_env_file(path: str) -> dict:
    env = {}
    if not os.path.exists(path):
        raise FileNotFoundError(f"Khong tim thay file .env tai: {path}")
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def mask_secret(val: str) -> str:
    if not val or len(val) <= 8:
        return "****"
    return f"{val[:4]}...{val[-4:]}"


def wait_for_thingsboard(base_url: str, timeout_s: int = 180) -> float:
    t0 = time.time()
    url = f"{base_url}/api/noauth/userPasswordPolicy"
    while True:
        elapsed = time.time() - t0
        try:
            r = requests.get(url, timeout=4)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                data = r.json()
                if "minimumLength" in data:
                    return round(elapsed, 2)
        except (requests.RequestException, ValueError):
            pass
        if elapsed > timeout_s:
            raise TimeoutError(f"ThingsBoard khong phan hoi JSON hop le sau {timeout_s}s.")
        time.sleep(2)


def tb_login(base_url: str, username: str, password: str) -> tuple[int, str | None]:
    r = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": username, "password": password},
        timeout=10,
    )
    if r.status_code == 200 and r.text.strip().startswith("{"):
        return 200, r.json().get("token")
    return r.status_code, None


def tb_headers(token: str) -> dict:
    return {
        "Content-Type": "application/json",
        "X-Authorization": f"Bearer {token}",
    }


def harden_default_account(base_url: str, email: str, default_pw: str, new_pw: str) -> dict:
    code_def, tok_def = tb_login(base_url, email, default_pw)
    changed_now = False
    if code_def == 200 and tok_def:
        r = requests.post(
            f"{base_url}/api/auth/changePassword",
            headers=tb_headers(tok_def),
            json={"currentPassword": default_pw, "newPassword": new_pw},
            timeout=10,
        )
        if r.status_code != 200:
            raise RuntimeError(f"Doi mat khau {email} that bai ({r.status_code}): {r.text}")
        changed_now = True

    old_code, _ = tb_login(base_url, email, default_pw)
    new_code, new_tok = tb_login(base_url, email, new_pw)
    passed = (old_code == 401) and (new_code == 200) and bool(new_tok)
    return {
        "email": email,
        "changed_this_run": changed_now,
        "old_password_http": old_code,
        "new_password_http": new_code,
        "passed": passed,
    }


def get_or_create_device_profile(base_url: str, hdrs: dict) -> dict:
    name = "SmartRoom_Profile"
    r = requests.get(
        f"{base_url}/api/deviceProfiles",
        headers=hdrs,
        params={"pageSize": 50, "page": 0, "textSearch": name},
        timeout=10,
    )
    r.raise_for_status()
    for item in r.json().get("data", []):
        if item.get("name") == name:
            return item

    payload = {
        "name": name,
        "type": "DEFAULT",
        "transportType": "MQTT",
        "provisionType": "DISABLED",
        "description": "Device Profile cho he thong SmartRoom Mini (IT4735)",
        "profileData": {
            "configuration": {"type": "DEFAULT"},
            "transportConfiguration": {"type": "MQTT"},
            "provisionConfiguration": {"type": "DISABLED"},
        },
    }
    rc = requests.post(f"{base_url}/api/deviceProfile", headers=hdrs, json=payload, timeout=10)
    rc.raise_for_status()
    return rc.json()


def get_or_create_customer(base_url: str, hdrs: dict, title: str) -> dict:
    r = requests.get(
        f"{base_url}/api/customers",
        headers=hdrs,
        params={"pageSize": 50, "page": 0, "textSearch": title},
        timeout=10,
    )
    r.raise_for_status()
    for item in r.json().get("data", []):
        if item.get("title") == title:
            return item

    rc = requests.post(
        f"{base_url}/api/customer",
        headers=hdrs,
        json={"title": title, "additionalInfo": {"description": f"Customer {title} - SmartRoom Mini"}},
        timeout=10,
    )
    rc.raise_for_status()
    return rc.json()


def ensure_customer_user(base_url: str, hdrs: dict, customer_id: str, email: str, password: str, first_name: str) -> dict:
    code, _ = tb_login(base_url, email, password)
    if code == 200:
        r = requests.get(
            f"{base_url}/api/customer/{customer_id}/users",
            headers=hdrs,
            params={"pageSize": 50, "page": 0, "textSearch": email},
            timeout=10,
        )
        r.raise_for_status()
        for u in r.json().get("data", []):
            if u.get("email") == email:
                return u

    # Tim user neu da tao nhung chua kich hoat
    r = requests.get(
        f"{base_url}/api/customer/{customer_id}/users",
        headers=hdrs,
        params={"pageSize": 50, "page": 0, "textSearch": email},
        timeout=10,
    )
    r.raise_for_status()
    user_obj = None
    for u in r.json().get("data", []):
        if u.get("email") == email:
            user_obj = u
            break

    if not user_obj:
        ru = requests.post(
            f"{base_url}/api/user",
            headers=hdrs,
            params={"sendActivationMail": "false"},
            json={
                "email": email,
                "authority": "CUSTOMER_USER",
                "firstName": first_name,
                "lastName": "SmartRoom",
                "customerId": {"entityType": "CUSTOMER", "id": customer_id},
            },
            timeout=10,
        )
        ru.raise_for_status()
        user_obj = ru.json()

    uid = user_obj["id"]["id"]
    ra = requests.get(f"{base_url}/api/user/{uid}/activationLink", headers=hdrs, timeout=10)
    if ra.status_code == 200 and "activateToken=" in ra.text:
        qs = urllib.parse.urlparse(ra.text.strip()).query
        act_token = urllib.parse.parse_qs(qs).get("activateToken", [None])[0]
        if act_token:
            ract = requests.post(
                f"{base_url}/api/noauth/activate",
                params={"sendActivationMail": "false"},
                json={"activateToken": act_token, "password": password},
                timeout=10,
            )
            ract.raise_for_status()

    return user_obj


def get_or_create_device(base_url: str, hdrs: dict, name: str, profile_id: str, room1_customer_id: str) -> tuple[dict, str]:
    r = requests.get(f"{base_url}/api/tenant/devices", headers=hdrs, params={"deviceName": name}, timeout=10)
    if r.status_code == 200:
        dev = r.json()
    else:
        rc = requests.post(
            f"{base_url}/api/device",
            headers=hdrs,
            json={
                "name": name,
                "type": "SmartRoom_Profile",
                "label": "Node phong SmartRoom 01",
                "deviceProfileId": {"entityType": "DEVICE_PROFILE", "id": profile_id},
            },
            timeout=10,
        )
        rc.raise_for_status()
        dev = rc.json()

    dev_id = dev["id"]["id"]

    # Dat nguong inactivityTimeout = 20000 ms (20 giay) phat hien thiet bi Offline
    rattr = requests.post(
        f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/SERVER_SCOPE",
        headers=hdrs,
        json={"inactivityTimeout": 20000},
        timeout=10,
    )
    rattr.raise_for_status()

    # Gan thiet bi cho SmartRoom_Room1
    cur_cust = (dev.get("customerId") or {}).get("id")
    if cur_cust != room1_customer_id:
        ra = requests.post(
            f"{base_url}/api/customer/{room1_customer_id}/device/{dev_id}",
            headers=hdrs,
            timeout=10,
        )
        ra.raise_for_status()
        dev = ra.json()

    # Lay Device Access Token
    rcr = requests.get(f"{base_url}/api/device/{dev_id}/credentials", headers=hdrs, timeout=10)
    rcr.raise_for_status()
    access_token = rcr.json().get("credentialsId", "")
    return dev, access_token


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary-out", default="", help="Duong dan luu JSON ket qua de ve anh minh chung")
    args = ap.parse_args()

    env = load_env_file(ENV_PATH)
    base_url = env.get("TB_BASE_URL", "http://localhost:8080").rstrip("/")

    print(f"[M1] Dang cho ThingsBoard CE tai {base_url} ...")
    startup_s = wait_for_thingsboard(base_url, timeout_s=180)
    print(f"[M1] ThingsBoard san sang sau {startup_s:.2f}s (NFR-07 <= 180s)")

    # 1. Doi mat khau mac dinh
    accounts = [
        ("sysadmin@thingsboard.org", "sysadmin", env["TB_SYSADMIN_NEW_PASS"]),
        ("tenant@thingsboard.org",   "tenant",   env["TB_TENANT_NEW_PASS"]),
        ("customer@thingsboard.org", "customer", env["TB_CUSTOMER_DEMO_NEW_PASS"]),
    ]
    pw_results = []
    for email, old_pw, new_pw in accounts:
        res = harden_default_account(base_url, email, old_pw, new_pw)
        pw_results.append(res)
        status_str = "PASS" if res["passed"] else "FAIL"
        print(f"[M1][PW] {email:26s} | old_pw HTTP {res['old_password_http']} | new_pw HTTP {res['new_password_http']} | {status_str}")

    if not all(x["passed"] for x in pw_results):
        raise RuntimeError("Co tai khoan chua doi duoc mat khau mac dinh!")

    # 2. Dang nhap Tenant bang mat khau moi
    _, tenant_tok = tb_login(base_url, "tenant@thingsboard.org", env["TB_TENANT_NEW_PASS"])
    hdrs = tb_headers(tenant_tok)

    # 3. Tao Device Profile & Export JSON sach (bo ID noi bo)
    profile = get_or_create_device_profile(base_url, hdrs)
    profile_id = profile["id"]["id"]
    sanitized_profile = {
        "name": profile.get("name"),
        "type": profile.get("type"),
        "transportType": profile.get("transportType"),
        "provisionType": profile.get("provisionType"),
        "description": profile.get("description"),
        "profileData": profile.get("profileData"),
        "serverAttributesConfigured": {"inactivityTimeout": 20000},
    }
    os.makedirs(os.path.dirname(PROFILE_EXPORT_PATH), exist_ok=True)
    with open(PROFILE_EXPORT_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(sanitized_profile, f, indent=2, ensure_ascii=False)
        f.write("\n")

    # 4. Tao 2 Customer & User
    cust_room1 = get_or_create_customer(base_url, hdrs, "SmartRoom_Room1")
    cust_other = get_or_create_customer(base_url, hdrs, "SmartRoom_Other")
    c1_id = cust_room1["id"]["id"]
    c2_id = cust_other["id"]["id"]

    room1_email = env["TB_ROOM1_EMAIL"]
    other_email = env["TB_OTHER_EMAIL"]
    ensure_customer_user(base_url, hdrs, c1_id, room1_email, env["TB_ROOM1_PASS"], "ChuHo_Room1")
    ensure_customer_user(base_url, hdrs, c2_id, other_email, env["TB_OTHER_PASS"], "Khach_Other")

    # 5. Tao Device SmartRoom_Node01 & gan cho SmartRoom_Room1
    dev, access_token = get_or_create_device(base_url, hdrs, "SmartRoom_Node01", profile_id, c1_id)
    dev_id = dev["id"]["id"]

    # Luu runtime ID & token vao file .env.runtime (duoc .gitignore chan)
    with open(RUNTIME_ENV_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("# File runtime cuc bo - TUYET DOI KHONG COMMIT\n")
        f.write(f"TB_DEVICE_ID={dev_id}\n")
        f.write(f"TB_DEVICE_PROFILE_ID={profile_id}\n")
        f.write(f"TB_ROOM1_CUSTOMER_ID={c1_id}\n")
        f.write(f"TB_OTHER_CUSTOMER_ID={c2_id}\n")
        f.write(f"TB_ACCESS_TOKEN={access_token}\n")

    # 6. Kiem thu phan quyen & co lap du lieu (Customer 1 = 200, Customer 2 = 403, No JWT = 401)
    c1_code, c1_tok = tb_login(base_url, room1_email, env["TB_ROOM1_PASS"])
    c2_code, c2_tok = tb_login(base_url, other_email, env["TB_OTHER_PASS"])
    if c1_code != 200 or c2_code != 200:
        raise RuntimeError(f"Dang nhap Customer that bai: room1={c1_code}, other={c2_code}")

    r_c1_get = requests.get(f"{base_url}/api/device/{dev_id}", headers=tb_headers(c1_tok), timeout=10).status_code
    r_c2_get = requests.get(f"{base_url}/api/device/{dev_id}", headers=tb_headers(c2_tok), timeout=10).status_code
    r_anon_get = requests.get(f"{base_url}/api/device/{dev_id}", timeout=10).status_code

    rbac_ok = (r_c1_get == 200) and (r_c2_get == 403) and (r_anon_get == 401)

    print(f"[M1][ENTITY] DeviceProfile = {profile['name']} ({profile_id})")
    print(f"[M1][ENTITY] Device        = SmartRoom_Node01 ({dev_id}) | Token = {mask_secret(access_token)}")
    print(f"[M1][ENTITY] Owner         = SmartRoom_Room1 ({room1_email}) | Other = SmartRoom_Other ({other_email})")
    print(f"[M1][RBAC]   Owner GET -> HTTP {r_c1_get} | Other GET -> HTTP {r_c2_get} | No-JWT GET -> HTTP {r_anon_get} | {'PASS' if rbac_ok else 'FAIL'}")

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "base_url": base_url,
        "startup_seconds": startup_s,
        "password_hardening": pw_results,
        "entities": {
            "device_profile": profile["name"],
            "device_profile_id": profile_id,
            "device_name": "SmartRoom_Node01",
            "device_id": dev_id,
            "masked_token": mask_secret(access_token),
            "inactivity_timeout_ms": 20000,
            "owner_customer": "SmartRoom_Room1",
            "owner_email": room1_email,
            "other_customer": "SmartRoom_Other",
            "other_email": other_email,
        },
        "rbac_checks": {
            "owner_get_http": r_c1_get,
            "other_get_http": r_c2_get,
            "no_jwt_get_http": r_anon_get,
            "passed": rbac_ok,
        },
    }

    if args.summary_out:
        os.makedirs(os.path.dirname(args.summary_out), exist_ok=True)
        with open(args.summary_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    if not rbac_ok:
        sys.exit(1)
    print("[M1] HOAN TAT TAT CA KIEM TRA MILESTONE 1!")


if __name__ == "__main__":
    main()
