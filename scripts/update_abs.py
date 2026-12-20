import json, re
from pathlib import Path
from datetime import datetime
from html import unescape
from urllib.request import urlopen
from zoneinfo import ZoneInfo

url = "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/total-value-dwellings/latest-release"

def clean(s):
    return " ".join(unescape(re.sub("<[^>]*>", " ", s)).split())

def refresh(html, data):
    match = re.search(r"Reference period\s+(\w+ Quarter \d{4})\s+Released\s+(\d+/\d+/\d{4})", clean(html), re.I)
    if not match:
        raise ValueError("ABS period unavailable")
    period, released = match.groups()
    release = datetime.strptime(released,"%d/%m/%Y").date()
    now = datetime.now(ZoneInfo("Australia/Sydney"))
    if release.isoformat() < data["released"] or release > now.date():
        raise ValueError("Unexpected release date")
    for table in re.findall(r"<table\b.*?</table>", html, re.S|re.I):
        rows = [[clean(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row,re.S|re.I)]
                for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>",table,re.S|re.I)]
        states = {row[0]:row[1:] for row in rows if row and row[0] in ("NSW","QLD")}
        if len(states)!=2 or not re.search(r"\$\s*['’]000",clean(table)):
            continue
        dates = re.findall(r"\b(?:Mar|Jun|Sep|Dec)-\d\d\b",clean(table))
        months = [datetime.strptime(d,"%b-%y") for d in dates]
        keys = [f"{m.year}-Q{m.month//3}" for m in months]
        if len(keys)!=3 or sorted(set(keys))!=keys or months[-1].strftime("%B Quarter %Y").lower()!=period.lower():
            raise ValueError("Unknown ABS columns")
        for state, values in states.items():
            series = data["regions"][state]["values"]
            prices = [round(float(v.replace(",",""))*1000) for v in values]
            if max(series)>keys[-1] or len(prices)!=3 or not all(100000<p<10000000 for p in prices):
                raise ValueError("Check ABS scale or period")
            series.update(zip(keys,prices))
        data.update(reference_period=period,released=release.isoformat(),source=url,
                    source_label=data["dataset"]+" · "+period,last_updated=now.date().isoformat(),
                    preliminary_note=period+" is preliminary")
        return data
    raise ValueError("No matching state mean price table")

if __name__=="__main__":
    path=Path("data/abs-data.json")
    result=refresh(urlopen(url,timeout=30).read().decode(),json.loads(path.read_text()))
    path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print(result["reference_period"],result["regions"])
