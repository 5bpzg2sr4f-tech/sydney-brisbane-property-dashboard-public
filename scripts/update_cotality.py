import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote

import requests
from pypdf import PdfReader

BASE = "https://discover.cotality.com/hubfs"
from datetime import timedelta
from zoneinfo import ZoneInfo
today = datetime.now(ZoneInfo("Australia/Sydney")).date()
expected = today.replace(day=1)-timedelta(days=1)
month = today.strftime("%B").upper()
year = today.year
filename = f"COTALITY HVI {month} {year} FINAL.pdf"
short_filename = f"COTALITY HVI {today.strftime('%b').upper()} {year} FINAL.pdf"
candidates = [
    f"{BASE}/Article-Reports/{quote(short_filename)}",
    f"{BASE}/{quote(short_filename)}",
    f"{BASE}/Article-Reports/{quote(filename)}",
    f"{BASE}/{quote(filename)}",
]
headers = {"User-Agent": "Mozilla/5.0 (compatible; property-dashboard-updater/1.0)"}
pdf_bytes = None
source_url = None

for url in candidates:
    try:
        response = requests.get(url, headers=headers, timeout=45)
        if response.ok and response.content[:4] == b"%PDF":
            pdf_bytes = response.content
            source_url = url
            break
    except requests.RequestException as exc:
        print(f"Could not retrieve {url}: {exc}")

if not pdf_bytes:
    print("No current-month Cotality HVI PDF found yet. No dashboard data changed.")
    sys.exit(1)

tmp = Path("/tmp/cotality-hvi.pdf")
tmp.write_bytes(pdf_bytes)
reader = PdfReader(str(tmp))
text = "\n".join(page.extract_text() or "" for page in reader.pages)
text = text.replace("−","-").replace("–","-").replace("+","")
flat = re.sub(r"\s+", " ", text)

date_match = re.search(r"Index results as at\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})", flat, re.I)
if not date_match:
    raise RuntimeError("Could not identify the report's index date; refusing to update.")
as_of = datetime.strptime(date_match.group(1), "%d %B %Y").date()

def row_values(region):
    pattern = (
        rf"\b{re.escape(region)}\s+"
        rf"(-?\d+(?:\.\d+)?%)\s+"
        rf"(-?\d+(?:\.\d+)?%)\s+"
        rf"(-?\d+(?:\.\d+)?%)\s+"
        rf"(-?\d+(?:\.\d+)?%)\s+"
        rf"\$([\d,]+)"
    )
    match = re.search(pattern, flat, re.I)
    if not match:
        raise RuntimeError(f"Could not parse the {region} dwelling row; refusing to update.")
    month, quarter, annual, total_return, median = match.groups()
    return {
        "monthly": float(month.rstrip("%")),
        "quarterly": float(quarter.rstrip("%")),
        "annual": float(annual.rstrip("%")),
        "median_dwelling": int(median.replace(",", "")),
    }

def peak_values(region):
    pattern = rf"\b{re.escape(region)}\s+(-?\d+(?:\.\d+)?)%\s+([A-Za-z]{{3}}-\d{{2}})"
    match = re.search(pattern, flat, re.I)
    if not match:
        raise RuntimeError(f"Could not parse {region} peak-to-current row; refusing to update.")
    fall, peak = match.groups()
    month_name, short_year = peak.split("-")
    peak_date = datetime.strptime(f"{month_name}-{short_year}", "%b-%y")
    return float(fall), peak_date.strftime("%B %Y")

sydney = row_values("Sydney")
brisbane = row_values("Brisbane")
national = row_values("National")
syd_fall, syd_peak = peak_values("Sydney")
bne_fall, bne_peak = peak_values("Brisbane")
national_fall, national_peak = peak_values("National")

path = Path("data/market-data.json")
data = json.loads(path.read_text(encoding="utf-8"))
old_as_of = datetime.strptime(data.get("as_of", "1900-01-01"), "%Y-%m-%d").date()
if as_of != expected:
    raise RuntimeError("Report period does not match last month; refusing to update.")
for row in (sydney, brisbane, national):
    if not 10000 <= row["median_dwelling"] <= 10000000 or any(abs(row[k]) > 100 for k in ("monthly", "quarterly", "annual")):
        raise RuntimeError("Implausible HVI values; refusing to update.")
for fall, peak in [(syd_fall,syd_peak),(bne_fall,bne_peak),(national_fall,national_peak)]:
    if not -100 < fall <= 0 or datetime.strptime(peak,"%B %Y").date()>as_of:
        raise ValueError("Unexpected peak")
if as_of <= old_as_of:
    print(f"Dashboard already has {data.get('as_of')}; report is {as_of}. No change.")
    sys.exit(0)

data.setdefault("history", {})[old_as_of.isoformat()] = [
    data["markets"][city]["median_dwelling"] for city in ("Sydney","Brisbane (Greater Brisbane)")
]
data["as_of"] = as_of.isoformat()
data["release"] = f"Cotality Home Value Index — {today.strftime('%B %Y')} release"

for key, values, fall, peak in [
    ("Sydney", sydney, syd_fall, syd_peak),
    ("Brisbane (Greater Brisbane)", brisbane, bne_fall, bne_peak),
]:
    data["markets"][key].update(values)
    data["markets"][key]["fall_from_peak"] = fall
    data["markets"][key]["peak_month"] = peak

data["markets"]["National"].update(national)
data["markets"]["National"]["fall_from_peak"] = national_fall
data["markets"]["National"]["peak_month"] = national_peak

# Sales changes are optional in the report narrative; update only if present.
for region, key in [("Sydney", "Sydney"), ("Brisbane", "Brisbane (Greater Brisbane)")]:
    sales = re.search(rf"Sales across {region}\s+were\s+(\d+)%\s+lower than a year ago", flat, re.I)
    data["markets"][key]["sales_yoy"] = None
    if sales:
        data["markets"][key]["sales_yoy"] = -int(sales.group(1))

data["cotality_last_checked"] = datetime.now().astimezone().isoformat()
data["sources"] = [
    source for source in data.get("sources", [])
    if not source.get("name", "").startswith("Cotality Home Value Index")
]
data["sources"].insert(0, {
    "name": f"Cotality Home Value Index — {today.strftime('%B %Y')} PDF",
    "url": source_url,
    "covers": f"Latest Sydney, Brisbane and national HVI results; data as at {as_of.isoformat()}",
    "status": "Automatically retrieved and parsed from the official Cotality PDF"
})

path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Updated Cotality HVI from {source_url}")
print(f"Data as at {as_of.isoformat()}: Sydney {sydney}; Brisbane {brisbane}")
