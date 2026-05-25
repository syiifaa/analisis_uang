import csv
import os
import sys
from typing import List, Tuple, Dict

try:
    from flask import Flask, render_template, jsonify
except ImportError:
    Flask = None

app = Flask(__name__, template_folder="templates") if Flask else None


def load_rates_from_csv(file_path: str, date_col: str = "date", rate_col: str = "rate") -> List[Tuple[str, float]]:
    """Load exchange rates from a CSV file.

    The CSV should have a date column and a rate column.
    The rate is expected to be the IDR per USD exchange rate.
    """
    rates: List[Tuple[str, float]] = []

    with open(file_path, mode="r", encoding="utf-8-sig", newline="") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            date = row.get(date_col)
            rate_value = row.get(rate_col)
            if not date or not rate_value:
                continue
            try:
                rate = float(rate_value.replace(",", ""))
            except ValueError:
                continue
            rates.append((date, rate))

    return rates


def calculate_daily_changes(rates: List[Tuple[str, float]]) -> List[Dict[str, object]]:
    """Calculate day-over-day Rupiah movement from IDR per USD rates."""
    changes: List[Dict[str, object]] = []

    for i in range(1, len(rates)):
        prev_date, prev_rate = rates[i - 1]
        date, rate = rates[i]
        change = rate - prev_rate
        pct_change = (change / prev_rate) * 100 if prev_rate != 0 else 0.0
        movement = "unchanged"
        if change > 0:
            movement = "weakens"
        elif change < 0:
            movement = "strengthens"

        changes.append(
            {
                "date": date,
                "rate": rate,
                "change": round(change, 2),
                "pct_change": round(pct_change, 4),
                "movement": movement,
            }
        )

    return changes


def summarize_movements(changes: List[Dict[str, object]]) -> Dict[str, int]:
    """Summarize how many days the Rupiah weakened, strengthened, or stayed unchanged."""
    summary = {"weakens": 0, "strengthens": 0, "unchanged": 0}
    for change in changes:
        movement = change.get("movement")
        if movement in summary:
            summary[movement] += 1
    return summary


def generate_advice(summary: Dict[str, int], changes: List[Dict[str, object]]) -> List[str]:
    """Generate AI-style advice based on Rupiah movement."""
    advice: List[str] = []
    total_days = sum(summary.values())
    last_movement = changes[-1]["movement"] if changes else "unchanged"

    if summary["weakens"] > summary["strengthens"] and summary["weakens"] >= 3:
        advice.append(
            "Rupiah cenderung melemah. Pertimbangkan strategi lindung nilai (hedging) dan batasi eksposur USD.")
    elif summary["strengthens"] > summary["weakens"] and summary["strengthens"] >= 3:
        advice.append(
            "Rupiah cenderung menguat. Manfaatkan momentum untuk menata ulang pembelian impor dan utang valuta asing.")
    else:
        advice.append(
            "Pergerakan belum konsisten. Tetap jaga cadangan likuid dan pantau perkembangan BI serta neraca perdagangan.")

    if last_movement == "weakens":
        advice.append(
            "Hari terakhir Rupiah melemah. Tunda pembayaran USD yang tidak mendesak dan perkuat proteksi nilai tukar.")
    elif last_movement == "strengthens":
        advice.append(
            "Hari terakhir Rupiah menguat. Pertimbangkan menyiapkan dana impor atau investasi dalam aset IDR.")
    else:
        advice.append(
            "Pergerakan stabil. Tetap amati volatilitas dan gunakan data historis untuk keputusan jangka pendek.")

    if total_days >= 5:
        advice.append(
            "Analisis menggunakan data 5 hari terakhir. Gunakan keputusan berdasarkan tren jangka pendek dan risiko global.")

    advice.append(
        "Solusi tepat: kombinasikan evaluasi arus kas, lindung nilai, dan pemantauan suku bunga BI untuk menahan penguatan USD.")
    return advice


def print_analysis(changes: List[Dict[str, object]], top_n: int = 5) -> None:
    """Print the Rupiah analysis results."""
    if not changes:
        print("Tidak ada data perubahan untuk dianalisis.")
        return

    summary = summarize_movements(changes)
    advice = generate_advice(summary, changes)

    print("Analisis Rupiah (IDR per USD):")
    print(f"- Total hari lemah: {summary['weakens']}")
    print(f"- Total hari kuat: {summary['strengthens']}")
    print(f"- Total hari stabil: {summary['unchanged']}\n")
    print("Rekomendasi solusi:")
    for item in advice:
        print(f"- {item}")
    print("\n5 hari terakhir:")
    for item in changes[-top_n:]:
        date = item["date"]
        rate = item["rate"]
        change = item["change"]
        pct_change = item["pct_change"]
        movement = item["movement"]
        label = "melemah" if movement == "weakens" else "menguat" if movement == "strengthens" else "stabil"
        print(f"{date}: {rate:,} IDR/USD, {label}, perubahan {change:+,.2f} ({pct_change:+.4f}%)")


def load_sample_data() -> List[Tuple[str, float]]:
    """Return sample Rupiah rate data for testing."""
    return [
        ("2026-05-19", 15190.0),
        ("2026-05-20", 15210.0),
        ("2026-05-21", 15180.0),
        ("2026-05-22", 15180.0),
        ("2026-05-23", 15200.0),
        ("2026-05-24", 15170.0),
    ]


def get_rate_data() -> Dict[str, object]:
    csv_path = "kurs_rupiah.csv"
    if os.path.exists(csv_path):
        rates = load_rates_from_csv(csv_path)
        note = f"Memuat data dari {csv_path}."
    else:
        rates = load_sample_data()
        note = "File kurs_rupiah.csv tidak ditemukan. Menggunakan data contoh."

    changes = calculate_daily_changes(rates)
    summary = summarize_movements(changes)
    advice = generate_advice(summary, changes)
    recent = [
        {
            "date": item["date"],
            "rate": item["rate"],
            "change": item["change"],
            "pct_change": item["pct_change"],
            "label": "melemah" if item["movement"] == "weakens" else "menguat" if item["movement"] == "strengthens" else "stabil",
        }
        for item in changes[-5:]
    ]

    return {
        "note": note,
        "rates": [{"date": date, "rate": rate} for date, rate in rates],
        "summary": summary,
        "advice": advice,
        "recent": recent,
        "last_trend": recent[-1]["label"] if recent else "-",
    }


if app:
    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/api/analysis')
    def api_analysis():
        return jsonify(get_rate_data())


def run_web() -> None:
    if app is None:
        print("Flask tidak ditemukan. Install Flask terlebih dahulu dengan: pip install flask")
        return
    print("Menjalankan aplikasi web di http://localhost:5000")
    app.run(host='0.0.0.0', port=5000)


def main() -> None:
    data = get_rate_data()
    if not data['rates'] or len(data['rates']) < 2:
        print("Data tidak cukup untuk analisis.")
        return
    print_analysis(calculate_daily_changes([(item['date'], item['rate']) for item in data['rates']]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower() == 'cli':
        main()
    else:
        run_web()
