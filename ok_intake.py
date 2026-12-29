"""Independent Oklahoma intake. Append observations only, never contact or approve."""
import os, json, re, time, hashlib
from urllib.parse import urlsplit
from datetime import datetime
from zoneinfo import ZoneInfo

MASTER = "1vbgqFm_tygMJ545DbQU8vY_RaJr8IbSQG7_PMqmBNdQ"
SALES = {"Creek":"https://www.creekcountysheriff.gov/sheriff-sales","Tulsa":"https://www.tinstar.io/reports","Wagoner":"https://wagonercountyso.org/sheriff-sales","Pawnee":"https://pawneecountysook.gov/sheriff-sales","Muskogee":"https://muskogeeso.org/sheriff-sales","Lincoln":"https://lincolncountysheriffok.gov/sheriff-sales.php"}
TAX = {"Creek":"https://oktaxrolls.com/county/Creek","Wagoner":"https://oktaxrolls.com/county/Wagoner","Lincoln":"https://oktaxrolls.com/county/Lincoln","Muskogee":"https://oktaxrolls.com/county/Muskogee","Pawnee":"https://oktaxrolls.com/county/Pawnee","Tulsa":"https://oktaxrolls.com/county/Tulsa","Osage":"https://oktaxrolls.com/county/Osage","Payne":"https://oktaxrolls.com/county/Payne","Mayes":"https://oktaxrolls.com/county/Mayes","Washington":"https://oktaxrolls.com/county/Washington","Rogers":"https://oktaxrolls.com/county/Rogers","Okmulgee":"https://oktaxrolls.com/county/Okmulgee"}
PAPERS = {
    "Muskogee": "https://marketplace.muskogeephoenix.com/muskogee-ok/public-notices/search",
    "Rogers": "https://marketplace.claremoreprogress.com/claremore-ok/public-notices/search",
    "Payne": "https://marketplace.stwnewspress.com/stillwater-ok/public-notices/search",
}
QUEUE = "11 INDEPENDENT INTAKE"
LOG = "12 RUN LOG"
HEAD = ["Checked CT","County","Source type","Case","Sale date","Property or document","Published status","Appraisal","Minimum","Source URL","Event key","Review"]
LOGHEAD = ["Checked CT","County","Source type","Result","Observed","Added","Source URL","Run"]
CASE = re.compile(r"\b(C[JV])\s*[-–]\s*(\d{2}|20\d{2})\s*[-–]\s*(\d+)\b", re.I)


def case_id(text):
    m = CASE.search(text)
    return f"{m[1].upper()}-20{m[2][-2:]}-{int(m[3])}" if m else ""


def clean(value):
    return " ".join(str(value or "").split())[:600]


def sale(county, case, day, address, status, appraisal="", minimum=""):
    try:
        iso = datetime.strptime(day.strip(), "%m/%d/%Y").date().isoformat()
    except ValueError:
        return
    if CASE.fullmatch(case.strip()) and clean(address):
        return [county,"Sheriff",case_id(case),iso,clean(address),clean(status) or "Unknown",
                clean(appraisal),clean(minimum),SALES[county]]


def blocks(county, text):
    for block in re.split(r"(?i)Case\s*#\s*:?\s*", text)[1:]:
        fields = {}
        for m in re.finditer(r"(?im)^[ \t]*(Sale Date|Address|Status|Appraisal Amount|Minimum Bid Amount)[ \t]*:[ \t]*(?:\r?\n[ \t]*)?([^\r\n]+)", block):
            fields[m[1].lower()] = clean(m[2])
        get = lambda k: fields.get(k,"")
        row = sale(county,block.splitlines()[0] if block else "",get("sale date"),
                   get("address"),get("status"),get("appraisal amount"),get("minimum bid amount"))
        if row:
            yield row


def notice(county, text, url):
    text = " ".join(text.split())
    cases = {case_id(m[0]) for m in CASE.finditer(text)}
    if len(cases)!=1 or not re.search(r"\b"+county+r"\s+county\b",text,re.I):
        return
    if not all(re.search(word,text,re.I) for word in (r"mortgage",r"foreclos",r"petition",r"answer")):
        return
    if re.search(r"notice of (?:sheriff|sale)|order of sale|notice of resale",text,re.I):
        return
    addr = re.search(r"commonly known as[: ]+(.{5,140}?)(?:\s*\(|\n|$)",text,re.I)
    return [county,"Publication",cases.pop(),"",clean(addr[1]) if addr else "Review legal description",
            "Published notice only. Check docket and parcel.","","",url]


def key(row):
    # Keep sale dates, lots and separate publication IDs distinct.
    parts = [clean(v).casefold() for v in row]
    if row[1]=="Publication":
        parts[-1]=urlsplit(row[-1]).path.rstrip("/").split("/")[-1].lower()
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def select(rows, seen):
    result=[]
    for row in rows:
        event=key(row)
        if event not in seen:
            result.append(row+[event,"HOLD"])
            seen.add(event)
    return result


def load_page(page,url):
    resp=page.goto(url,wait_until="domcontentloaded",timeout=24000)
    if not resp or resp.status>=400:
        raise ValueError("HTTP "+str(resp.status if resp else "unknown"))
    body=page.locator("body").inner_text(timeout=6000)
    if re.search("verify you are human|access denied|human verification|captcha|just a moment",body,re.I):
        raise ValueError("Access check")
    return body


def collect(page,county,kind,url,known):
    load_page(page,url)
    if kind=="Sheriff":
        if county=="Tulsa":
            page.wait_for_selector("tbody tr td",timeout=15000)
            dates=[s.strip() for s in page.locator("button").all_inner_texts()
                   if re.fullmatch(r"\d\d?/\d\d?/20\d\d",s.strip())]
            if len(set(dates))!=1:
                return [],"Check displayed date"
            rows=[]
            for cells in page.locator("tbody tr").evaluate_all("rs=>rs.map(r=>Array.from(r.cells,c=>c.innerText.trim()))"):
                if len(cells)==8:
                    row=sale(county,cells[0],dates[0],cells[3],cells[7] or "Check recall",cells[6])
                    if row:
                        rows.append(row)
            return rows,"Displayed date only"
        page.wait_for_function(r"() => /Case\s*#/.test(document.body.innerText)",timeout=15000)
        return list(blocks(county,page.locator("body").inner_text())),"Rendered page"
    links=page.locator("a[href]").evaluate_all("as => as.map(a=>[a.href,a.innerText])")
    if kind=="Tax":
        return [[county,kind,"","",clean(label) or "Tax document","Verify year and parcel","","",href]
                for href,label in links if href.startswith("https://") and len(href)<1500
                and re.search(r"resale|county.owned|commissioner.{0,10}sale|tax.sale|delinquent",href+" "+label,re.I)],"Links only"
    candidates={}
    for href,label in links:
        u=urlsplit(href)
        if (u.scheme=="https" and u.netloc==urlsplit(url).netloc and
                re.search(r"/(?:notices-)?public-notices/[^/]+/[A-Za-z0-9]{12,}/?$",u.path)):
            candidates[u.path.strip("/").split("/")[-1]]=href.split("?")[0]
    if not candidates:
        return [],"No readable notice links"
    todo=[(i,v) for i,v in candidates.items() if i not in known]
    rows=[]
    for item,href in todo[:12]:
        time.sleep(1.5)
        try:
            row=notice(county,load_page(page,href),href)
        except Exception:
            return rows,"Partial - detail unavailable"
        if row:
            rows.append(row)
    return rows,f"First index page. Read {min(12,len(todo))} of {len(todo)} untracked"


def append(sheet, rows):
    if not rows:
        return
    result=sheet.append_rows(rows,value_input_option="RAW",include_values_in_response=True)
    if result["updates"].get("updatedRows")!=len(rows):
        raise RuntimeError("Incomplete append")
    area=result["updates"]["updatedRange"].split("!")[-1]
    if sheet.get(area,value_render_option="UNFORMATTED_VALUE")!=rows:
        raise RuntimeError("Sheet verification failed")


def run():
    import gspread
    from google.oauth2.service_account import Credentials
    from playwright.sync_api import sync_playwright
    creds=Credentials.from_service_account_info(json.loads(os.environ.pop("GOOGLE_SERVICE_ACCOUNT_JSON")),
                    scopes=["https://www.googleapis.com/auth/spreadsheets"])
    book=gspread.authorize(creds).open_by_key(MASTER)
    queue,log=book.worksheet(QUEUE),book.worksheet(LOG)
    old=queue.get_all_values()
    if old[0]!=HEAD or log.row_values(1)!=LOGHEAD:
        raise RuntimeError("Unexpected review sheet headers")
    seen={r[10] for r in old[1:] if len(r)>10}
    known={urlsplit(r[9]).path.rstrip("/").split("/")[-1] for r in old[1:] if len(r)>9 and r[2]=="Publication"}
    known.update(r[9].split("?")[0].rstrip("/").split("/")[-1] for r in
                 book.worksheet("08 COURT COVERAGE").get_all_values()[1:] if len(r)>9 and "marketplace." in r[9])
    stamp=datetime.now(ZoneInfo("America/Chicago")).strftime("%Y-%m-%d %H:%M:%S")
    checks=[]
    pending=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for kind,sites in [("Sheriff",SALES),("Publication",PAPERS),("Tax",TAX)]:
            for county,url in sites.items():
                page=browser.new_page()
                page.set_default_timeout(8000)
                try:
                    rows,status=collect(page,county,kind,url,known)
                    if not rows:
                        status="No matches confirmed / "+status
                except Exception as exc:
                    rows,status=[],str(exc)[:60] if type(exc)==ValueError else type(exc).__name__
                finally:
                    page.close()
                added=select(rows,seen)
                pending.extend([[stamp]+r for r in added])
                checks.append([stamp,county,kind,status,len(rows),len(added),url,os.getenv("GITHUB_RUN_ID","local")])
                print(county,kind,status,len(rows),len(added),flush=True)
                time.sleep(1)
        browser.close()
    append(queue,pending)
    append(log,checks)
    if not any(x[4] for x in checks):
        raise RuntimeError("No source returned usable observations. Inspect 12 RUN LOG.")


if __name__=="__main__":
    run()
