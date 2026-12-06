"""
Tong hop 3 chi tieu do tin cay sau dot chay thu lien tuc 24-72h (Chuong 5):
1. Ty le ban tin nhan du (%)
2. Thoi gian chay lien tuc dai nhat khong can thiep (gio)
3. So lan phai can thiep thu cong
Cach dung: python reliability_summary.py --expected-interval 5 --duration-hours 24 --received 17120 --interventions 0
"""
import argparse

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected-interval", type=int, default=5, help="Chu ky gui (giay)")
    ap.add_argument("--duration-hours", type=float, default=24.0, help="Tong thoi gian chay thu (gio)")
    ap.add_argument("--received", type=int, required=True, help="So ban tin thuc nhan trong DB")
    ap.add_argument("--max-uptime-hours", type=float, default=None, help="Chuoi uptime lien tuc dai nhat (gio)")
    ap.add_argument("--interventions", type=int, default=0, help="So lan can thiep thu cong")
    args = ap.parse_args()

    expected = int((args.duration_hours * 3600) / args.expected_interval)
    rate = min(100.0, (args.received / expected) * 100.0) if expected > 0 else 0.0
    max_up = args.max_uptime_hours if args.max_uptime_hours is not None else args.duration_hours

    print("=== BAO CAO DO TIN CAY VAN HANH THU (IT4735) ===")
    print(f"- Thoi gian chay thu     : {args.duration_hours:.1f} gio")
    print(f"- So ban tin ky vong     : {expected}")
    print(f"- So ban tin thuc nhan   : {args.received}")
    print(f"- Ty le nhan du (NFR-04) : {rate:.2f}% ({'DAT >=98%' if rate >= 98.0 else 'CHUA DAT'})")
    print(f"- Uptime lien tuc max    : {max_up:.1f} gio")
    print(f"- So lan can thiep       : {args.interventions}")

if __name__ == "__main__":
    main()
