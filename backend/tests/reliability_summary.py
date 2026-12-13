"""
Tong hop 3 chi tieu do tin cay sau dot chay thu lien tuc (Chuong 5):
1. Ty le ban tin nhan du (%) - NFR-04 >= 98%
2. Thoi gian chay lien tuc dai nhat khong can thiep (giay / gio)
3. So lan phai can thiep thu cong

Ho tro 2 che do:
- Che do API truc tiep (--from-api): Truy van PostgreSQL/ThingsBoard REST API theo cua so thoi gian hoac --sim-summary.
- Che do thu cong: python reliability_summary.py --expected-interval 5 --duration-hours 24 --received 17120 --interventions 0
"""
import argparse
import json
import os
from datetime import datetime, timezone
import requests

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENV_PATH = os.path.join(REPO_ROOT, ".env")
RUNTIME_ENV_PATH = os.path.join(REPO_ROOT, ".env.runtime")


def load_envs() -> dict:
    env = {}
    for p in (ENV_PATH, RUNTIME_ENV_PATH):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def query_timeseries_from_api(start_ts_ms: int, end_ts_ms: int, key: str) -> list[int]:
    env = load_envs()
    base_url = env.get("TB_BASE_URL", "http://localhost:8080").rstrip("/")
    dev_id = env["TB_DEVICE_ID"]
    login_resp = requests.post(
        f"{base_url}/api/auth/login",
        json={"username": "tenant@thingsboard.org", "password": env["TB_TENANT_NEW_PASS"]},
        timeout=10,
    )
    login_resp.raise_for_status()
    tok = login_resp.json()["token"]

    r = requests.get(
        f"{base_url}/api/plugins/telemetry/DEVICE/{dev_id}/values/timeseries",
        headers={"X-Authorization": f"Bearer {tok}"},
        params={
            "keys": key,
            "startTs": start_ts_ms - 1000,
            "endTs": end_ts_ms + 2000,
            "limit": 100000,
            "orderBy": "ASC",
            "useStrictDataTypes": "true",
        },
        timeout=15,
    )
    r.raise_for_status()
    pts = r.json().get(key, [])
    lo = start_ts_ms - 1000
    hi = end_ts_ms + 2000
    ts_list = sorted({int(pt["ts"]) for pt in pts if lo <= int(pt["ts"]) <= hi})
    return ts_list


def compute_continuity_metrics(timestamps: list[int], interval_s: int, gap_threshold_s: float) -> tuple[float, float]:
    if not timestamps:
        return 0.0, 0.0
    if len(timestamps) == 1:
        return 0.0, float(interval_s)

    max_gap_s = 0.0
    longest_seg_s = float(interval_s)
    seg_start = timestamps[0]
    seg_prev = timestamps[0]

    for ts in timestamps[1:]:
        gap_s = (ts - seg_prev) / 1000.0
        if gap_s > max_gap_s:
            max_gap_s = gap_s
        if gap_s <= gap_threshold_s:
            seg_prev = ts
        else:
            seg_len = (seg_prev - seg_start) / 1000.0 + interval_s
            if seg_len > longest_seg_s:
                longest_seg_s = seg_len
            seg_start = ts
            seg_prev = ts

    last_seg_len = (seg_prev - seg_start) / 1000.0 + interval_s
    if last_seg_len > longest_seg_s:
        longest_seg_s = last_seg_len

    return round(max_gap_s, 2), round(longest_seg_s, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected-interval", type=int, default=5, help="Chu ky gui (giay)")
    ap.add_argument("--duration-hours", type=float, default=24.0, help="Tong thoi gian chay thu (gio)")
    ap.add_argument("--received", type=int, default=None, help="So ban tin thuc nhan trong DB (che do thu cong)")
    ap.add_argument("--max-uptime-hours", type=float, default=None, help="Chuoi uptime lien tuc dai nhat (gio)")
    ap.add_argument("--interventions", type=int, default=0, help="So lan can thiep thu cong")

    # Tham so che do API truc tiep
    ap.add_argument("--from-api", action="store_true", help="Truy van truc tiep ThingsBoard REST API")
    ap.add_argument("--start-ts", type=int, default=None, help="Moc bat dau (UTC ms)")
    ap.add_argument("--end-ts", type=int, default=None, help="Moc ket thuc (UTC ms)")
    ap.add_argument("--sim-summary", default="", help="File JSON tu sim_device_stability.py")
    ap.add_argument("--expected-count", type=int, default=None, help="So ban tin ky vong (ghi de)")
    ap.add_argument("--key", default="temp", help="Key telemetry dung de doi soat (mac dinh: temp)")
    ap.add_argument("--gap-threshold-s", type=float, default=None, help="Nguong gian doan toi da (giay)")
    ap.add_argument("--summary-out", default="", help="File JSON xuat ket qua")
    args = ap.parse_args()

    if args.from_api:
        interval = args.expected_interval
        start_ts = args.start_ts
        end_ts = args.end_ts
        expected = args.expected_count

        if args.sim_summary:
            with open(args.sim_summary, "r", encoding="utf-8") as f:
                sim_data = json.load(f)
            start_ts = start_ts if start_ts is not None else int(sim_data["start_ts_ms"])
            end_ts = end_ts if end_ts is not None else int(sim_data["end_ts_ms"])
            interval = int(sim_data.get("interval_s", interval))
            if expected is None and "expected_packets" in sim_data:
                expected = int(sim_data["expected_packets"])

        if start_ts is None or end_ts is None:
            now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
            end_ts = end_ts if end_ts is not None else now_ms
            start_ts = start_ts if start_ts is not None else int(end_ts - args.duration_hours * 3600 * 1000)

        gap_threshold_s = args.gap_threshold_s if args.gap_threshold_s is not None else float(max(interval * 4, 25))
        timestamps = query_timeseries_from_api(start_ts, end_ts, args.key)
        received = len(timestamps)
        if expected is None:
            expected = max(1, int(round((end_ts - start_ts) / 1000.0 / interval)) + 1)

        rate = min(100.0, (received / expected) * 100.0) if expected > 0 else 0.0
        max_gap_s, longest_cont_s = compute_continuity_metrics(timestamps, interval, gap_threshold_s)
        longest_cont_h = round(longest_cont_s / 3600.0, 4)
        window_s = round((end_ts - start_ts) / 1000.0 + interval, 2)
        passed_nfr04 = rate >= 98.0

        print("=== BAO CAO DO TIN CAY TU THINGSBOARD REST API (IT4735) ===")
        print(f"- Telemetry key          : {args.key} | interval={interval}s | gap_threshold={gap_threshold_s:.0f}s")
        print(f"- Cua so kiem thu (UTC)  : {start_ts} -> {end_ts} (~{window_s:.1f}s)")
        print(f"- So ban tin ky vong     : {expected}")
        print(f"- So ban tin DB thuc nhan: {received}")
        print(f"- Ty le nhan du (NFR-04) : {rate:.2f}% ({'DAT >=98%' if passed_nfr04 else 'CHUA DAT'})")
        print(f"- Do gian doan lon nhat  : {max_gap_s:.2f} giay")
        print(f"- Uptime lien tuc max    : {longest_cont_s:.2f} giay ({longest_cont_h:.4f} gio)")
        print(f"- So lan can thiep       : {args.interventions}")

        out_summary = {
            "mode": "api",
            "key": args.key,
            "start_ts_ms": start_ts,
            "end_ts_ms": end_ts,
            "window_s": window_s,
            "interval_s": interval,
            "gap_threshold_s": gap_threshold_s,
            "expected": expected,
            "received": received,
            "delivery_rate_pct": round(rate, 2),
            "max_gap_s": max_gap_s,
            "longest_continuous_s": longest_cont_s,
            "longest_continuous_h": longest_cont_h,
            "interventions": args.interventions,
            "passed_nfr04": passed_nfr04,
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        }
        if args.summary_out:
            out_dir = os.path.dirname(args.summary_out)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(args.summary_out, "w", encoding="utf-8") as f:
                json.dump(out_summary, f, indent=2, ensure_ascii=False)

        if not passed_nfr04:
            raise SystemExit(1)
        return

    if args.received is None:
        ap.error("--received la bat buoc khi khong dung --from-api")

    expected = int((args.duration_hours * 3600) / args.expected_interval)
    rate = min(100.0, (args.received / expected) * 100.0) if expected > 0 else 0.0
    max_up = args.max_uptime_hours if args.max_uptime_hours is not None else args.duration_hours
    passed_nfr04 = rate >= 98.0

    print("=== BAO CAO DO TIN CAY VAN HANH THU (IT4735) ===")
    print(f"- Thoi gian chay thu     : {args.duration_hours:.1f} gio")
    print(f"- So ban tin ky vong     : {expected}")
    print(f"- So ban tin thuc nhan   : {args.received}")
    print(f"- Ty le nhan du (NFR-04) : {rate:.2f}% ({'DAT >=98%' if passed_nfr04 else 'CHUA DAT'})")
    print(f"- Uptime lien tuc max    : {max_up:.1f} gio")
    print(f"- So lan can thiep       : {args.interventions}")

    if args.summary_out:
        out_dir = os.path.dirname(args.summary_out)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.summary_out, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "mode": "manual",
                    "duration_hours": args.duration_hours,
                    "expected": expected,
                    "received": args.received,
                    "delivery_rate_pct": round(rate, 2),
                    "longest_continuous_h": max_up,
                    "interventions": args.interventions,
                    "passed_nfr04": passed_nfr04,
                    "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                },
                f,
                indent=2,
                ensure_ascii=False,
            )


if __name__ == "__main__":
    main()
