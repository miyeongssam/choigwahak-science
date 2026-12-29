#!/usr/bin/env python3
"""시즌 시간표 만들기 — season.json 한 파일 → 학년별 웹 시간표 · 그림 · 카톡 문구.

쓰는 법
  python build.py                       # season.json → out/
  python build.py 다른시즌.json --out 결과폴더
  python build.py --ledger 반시간표.csv  # PC 장부 반시간표(B-)와 요일·시간·개강일·회차 대조
  python build.py --no-png              # 그림 빼고 웹만(크롬/playwright 없을 때)

나오는 것 (out/ 아래)
  <folder>/index.html     → 레포 choigwahak-science 맨 위에 그대로 복사하면 웹 주소가 됨
  sigan/index.html        → 1년 내내 같은 주소(학년 탭). 콜브릿지 문자가 이 주소를 쓰니 시간표를 고칠 때마다 함께 복사
  그림/<학년>_PC.png · <학년>_휴대폰.png   → 카톡 · 블로그에 붙일 그림
  카톡문구_<학년>.txt     → 학부모 안내 카톡 초안(짧게: 한두 줄 + 링크 + 마감)
"""
import json, sys, re, os, csv, datetime as dt, subprocess, argparse, pathlib

HERE = pathlib.Path(__file__).resolve().parent
BASE_URL = "https://miyeongssam.github.io/choigwahak-science/"
OFFICIAL_G3 = {"전자기와 양자", "화학 반응의 세계", "생물의 유전", "수능 통합과학"}
SHORT_NAMES = {"물리", "화학", "생명", "물리학", "생명과학", "지구과학"}
WD = "월화수목금토일"
# 원장 12/5: 일부만 하는 것으로 읽히는 말 · 화살표 · AI 같은 기호 금지
BAD_WORDS = ["거의 전부", "중간고사 범위 마무리", "→", "🔸", "✔"]

def parse_date(s):
    return dt.date.fromisoformat(s)

def hm(s):
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", s):
        raise ValueError(s)
    h, m = map(int, s.split(":")); return h * 60 + m

def class_dates(k):
    """휴강(off)은 건너뛰고 n회, 대체(swap)는 그 날짜 그대로 센다 — 웹 화면과 같은 규칙."""
    d = parse_date(k["start"]); out = []; off = k.get("off", {})
    while len(out) < k["n"]:
        if d.isoformat() not in off:
            out.append(d)
        d += dt.timedelta(days=7)
    return out

def check(S):
    warn = []
    hol = S.get("holidays", {})
    for gk, g in S["grades"].items():
        lab = g["label"]
        for k in g["classes"]:
            name = f'{lab} {k["subj"]} {k.get("ban","")}'.strip()
            try:
                a, b = hm(k["t"]), hm(k["end"])
                if b <= a: warn.append(f"{name}: 끝 시간이 시작보다 빠름 ({k['t']}~{k['end']})")
                elif b - a != 210: warn.append(f"[알림] {name}: 수업 길이 {b-a}분 (보통 3시간 30분)")
            except ValueError as e:
                warn.append(f"{name}: 시간은 24시간제 HH:MM 으로 ({e})")
            sd = parse_date(k["start"])
            if WD[sd.weekday()] != k["day"]:
                warn.append(f"{name}: 개강일 {k['start']}은 {WD[sd.weekday()]}요일인데 day는 {k['day']}")
            if k["day"] not in g["days"]:
                warn.append(f"{name}: {k['day']}요일이 days 목록에 없음")
            for d in class_dates(k):
                if d.isoformat() in hol and d.isoformat() not in k.get("swap", {}):
                    warn.append(f"{name}: {d} {hol[d.isoformat()]}에 수업이 잡힘 → off(휴강) 또는 swap(대체) 적기")
            if k.get("color") not in S["colors"]:
                warn.append(f"{name}: color '{k.get('color')}' 가 colors에 없음")
            p = S["plans"].get(k.get("plan")) if k.get("plan") else None
            if k.get("plan") and not p:
                warn.append(f"{name}: plan '{k['plan']}' 가 plans에 없음")
            if p and not p.get("cols") and len(p["rows"]) < k["n"]:
                warn.append(f"{name}: 강의계획 {len(p['rows'])}차시 < 수업 {k['n']}회")
            if lab == "예비고3" and k["subj"] not in OFFICIAL_G3:
                warn.append(f"{name}: 예비고3는 정식 과목명으로(전자기와 양자 · 화학 반응의 세계 · 생물의 유전 · 수능 통합과학)")
            if not k.get("url"):
                warn.append(f"[알림] {name}: url 없음 → 카드를 누르면 화면 안에서 강의계획서가 펼쳐짐")
        pass
    for pk, p in S["plans"].items():
        for x in p.get("goals", []) + [p.get("head", "")]:
            for bad in BAD_WORDS:
                if bad in x: warn.append(f"계획 {pk}: 「{bad}」 쓰지 않음 → {x}")
        if p.get("cols") and not p.get("head"):
            warn.append(f"[알림] 계획 {pk}: 단기반은 맨 위 head에 「1기: 개강 ~ 종강 · 총 N회」")
        if not p.get("cols") and p.get("goals") and not any("킬러 단원 집중" in x for x in p["goals"][:2]):
            warn.append(f"[알림] 계획 {pk}: 첫 줄은 「1학기 중간 · 기말 킬러 단원 집중」 꼴")
    for gk, g in S["grades"].items():
        lab = g["label"]
        if g.get("layout") == "grid":
            seen = {}
            for k in g["classes"]:
                key = (k["day"], k["row"])
                if key in seen: warn.append(f"{lab}: {k['day']} {k['row']}칸에 두 반이 겹침 ({seen[key]} · {k['subj']})")
                seen[key] = k["subj"]
    return warn

def ledger_check(S, path):
    rows = {r["번호"]: r for r in csv.DictReader(open(path, encoding="utf-8-sig"))}
    out = []
    for g in S["grades"].values():
        for k in g["classes"]:
            b = k.get("B")
            if not b: out.append(f"{g['label']} {k['subj']}: B- 번호 없음(반시간표에 아직 없음?)"); continue
            r = rows.get(b)
            if not r: out.append(f"{b}: 반시간표에 없음"); continue
            want = f"{k['day']} {k['t']}~{k['end']}"
            if r["요일·시간"].strip() != want: out.append(f"{b}: 시간 장부 「{r['요일·시간']}」 ↔ 시즌 파일 「{want}」")
            if r["개강일"].strip() != k["start"]: out.append(f"{b}: 개강일 장부 {r['개강일']} ↔ 시즌 파일 {k['start']}")
            ln = r["총 차시"].strip()
            ok = {k["n"], k["n"] - len(k.get("swap", {}))}  # 대체(swap) 날은 장부에서 빼고 셀 수 있음
            if ln.isdigit() and int(ln) not in ok: out.append(f"{b}: 차시 장부 {ln} ↔ 시즌 파일 {k['n']}")
    return out

def to_web(S, g):
    """웹 화면이 읽는 꼴로 바꿈(날짜 '2027-02-07' → '2-7', 색 이름 → 색 값)."""
    mdk = lambda o: {f"{int(k[5:7])}-{int(k[8:10])}": v for k, v in o.items()} if o else None
    cls = []
    for k in g["classes"]:
        y, m, d = map(int, k["start"].split("-"))
        c = {"id": k.get("id") or f'{k.get("plan","x")}-{k["day"]}', "row": k.get("row", "a"), "day": k["day"],
             "t": k["t"], "end": k["end"], "subj": k["subj"], "c": S["colors"][k["color"]],
             "start": [y, m, d], "n": k["n"]}
        for a, b in [("url", "url"), ("ban", "ban"), ("full", "full"), ("plan", "p"), ("tag", "tag"), ("teacher", "teacher"), ("lines", "lines")]:
            if k.get(a): c[b] = k[a]
        if k.get("off"): c["off"] = mdk(k["off"])
        if k.get("swap"): c["swap"] = mdk(k["swap"])
        cls.append(c)
    grade = {"label": g["label"], "days": g["days"], "cls": cls, "foot": g["foot"], "ex": g["example"]}
    if g.get("layout") == "compact": grade["compact"] = True
    used = {k.get("plan") for k in g["classes"]}
    return {"colors": S["colors"], "plans": {p: v for p, v in S["plans"].items() if p in used},
            "grade": grade, "kakao": S["kakao"], "minOpen": S["minOpen"], "planTitle": S.get("planTitle", "수업 계획")}

def kakao_text(S, g):
    url = BASE_URL + g["folder"] + "/"
    t = [" ".join(x for x in (S["season"], S.get("kind", ""), g["label"], "시간표를") if x) + " 보내 드립니다.", S["lead"], url,
         f'신청은 카톡으로 「이름 / 학교 / 과목 · 반」 보내 주세요. {S["minOpen"]}명 이상인 반만 개강합니다.']
    if S.get("deadline"): t.append(f'신청 마감 {S["deadline"]}')
    return "\n".join(t) + "\n"

SHOT = r"""
const {chromium}=require('playwright');
(async()=>{const [,,src,out,w]=process.argv;const b=await chromium.launch();
const p=await b.newPage({viewport:{width:+w,height:800},deviceScaleFactor:2,colorScheme:'light'});
await p.goto('file://'+src);await p.evaluate(()=>document.body.classList.add('png'));
await p.waitForTimeout(800);await p.screenshot({path:out,fullPage:true});await b.close();})();
"""

FIXED = "sigan"  # 1년 내내 같은 주소(콜브릿지 문자에 들어 있음, D-1033) — 이름을 바꾸지 않는다

def all_page(S, tpl):
    """모든 학년을 한 쪽에 담은 고정 주소 페이지: 학년 탭을 누르면 그 자리에서 시간표가 바뀐다."""
    def sub(h, a, b):
        assert h.count(a) == 1, f"template.html이 바뀌어 고정 페이지를 못 만듦: {a[:50]}"
        return h.replace(a, b)
    grades = list(S["grades"].values())
    data = json.dumps([to_web(S, g) for g in grades], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    h1 = " ".join(x for x in (S["season"], S.get("kind", ""), "시간표") if x)
    tabs = "".join(f'<button class="tab" role="tab">{g["label"]}</button>' for g in grades)
    h = tpl.replace("{{TITLE}}", "최과학 학년별 시간표")
    h = sub(h, "{{H1}}", h1)
    h = sub(h, '<p class="lead">{{LEAD}}</p>', f'<div class="tabs" role="tablist" aria-label="학년">{tabs}</div>')
    h = sub(h, "</style>\n\n<div class=\"wrap\">",
            "h1{margin-bottom:18px}.tabs{flex-wrap:wrap}\n@media(max-width:699px){.tab{padding:9px 16px}}\n</style>\n\n<div class=\"wrap\">")
    h = sub(h, "const DATA=/*__DATA__*/null;", f"const ALL={data};let DATA=ALL[0];")
    h = sub(h, "const PLAN=DATA.plans;", "let PLAN=DATA.plans;")
    h = sub(h, "const LABEL=DATA.grade.label;", "let LABEL=DATA.grade.label;")
    h = sub(h, "\nrender(ONLY);", """
const tabs=[...document.querySelectorAll('.tab')];
function pick(i){DATA=ALL[i];PLAN=DATA.plans;G.g=DATA.grade;LABEL=DATA.grade.label;tabs.forEach((t,j)=>t.setAttribute('aria-selected',j===i));render(ONLY);history.replaceState(null,'','#'+(i+1))}
tabs.forEach((t,i)=>t.onclick=()=>pick(i));
pick(Math.min(ALL.length,Math.max(1,parseInt(location.hash.slice(1))||1))-1);""")
    return h

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("season", nargs="?", default=str(HERE / "season.json"))
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--ledger", help="PC 00_학원데이터\\반시간표.csv 경로")
    ap.add_argument("--no-png", action="store_true")
    a = ap.parse_args()
    S = json.load(open(a.season, encoding="utf-8"))
    tpl = open(HERE / "template.html", encoding="utf-8").read()
    out = pathlib.Path(a.out); (out / "그림").mkdir(parents=True, exist_ok=True)

    warns = check(S)
    if a.ledger: warns += ["[장부] " + x for x in ledger_check(S, a.ledger)]
    for gk, g in S["grades"].items():
        data = json.dumps(to_web(S, g), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        title = " ".join(x for x in (S["season"], S.get("kind", ""), g["label"], "시간표") if x)
        h = (tpl.replace("{{TITLE}}", title)
                .replace("{{H1}}", title)
                .replace("{{LEAD}}", S["lead"])
                .replace("/*__DATA__*/null", data))
        d = out / g["folder"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(h, encoding="utf-8")
        (out / f'카톡문구_{g["label"]}.txt').write_text(kakao_text(S, g), encoding="utf-8")
        print(f'웹  {d / "index.html"}')
        if not a.no_png:
            js = out / "_shot.js"; js.write_text(SHOT)
            for nm, w in [("PC", 1100), ("휴대폰", 390)]:
                png = out / "그림" / f'{g["label"]}_{nm}.png'
                subprocess.run(["node", str(js), str((d / "index.html").resolve()), str(png), str(w)], check=True)
                print(f"그림 {png}")
            js.unlink()
    d = out / FIXED; d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(all_page(S, tpl), encoding="utf-8")
    print(f'웹  {d / "index.html"} (고정 주소)')
    print("\n점검:" if warns else "\n점검: 이상 없음")
    for w in warns: print(" -", w)

if __name__ == "__main__":
    main()
