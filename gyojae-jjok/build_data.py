# 교재쪽수.csv → gyojae-jjok/data.js (학생 · 개인정보 없음, 필요한 칸만)
import csv, json, sys, re
src, out = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src, encoding='utf-8-sig')))
K = [('개념 쪽','c'),('문제 쪽','p'),('숙제 범위','h'),('중단원 정리 쪽','s'),('중단원 마무리 쪽','m'),('중단원 고난도 쪽','x')]
def norm(v): return re.sub(r'\s*[·,]\s*', ',', v.strip())
data = []
for r in rows:
    d = {'id': r['번호'], 'b': r['교재'], 'v': r['권'], 'sj': r['과목'], 'u1': r['대단원'], 'u2': r['중단원'],
         'u3': r['소단원'], 'kw': r['핵심 낱말'], 'use': r['쓰는 곳']}
    for k, a in K:
        if r[k].strip(): d[a] = norm(r[k])
    data.append(d)
date = max(r['확인일'] for r in rows if r['확인일'])
js = '/* 교재쪽수.csv(00_학원데이터)에서 만든 파일 — 손으로 고치지 말고 장부를 고친 뒤 다시 만든다 */\n'
js += 'window.JJOK_DATE=' + json.dumps(date) + ';\nwindow.JJOK=' + json.dumps(data, ensure_ascii=False, separators=(',',':')) + ';\n'
open(out, 'w', encoding='utf-8').write(js)
print(len(data), 'rows, 최근 확인일', date)
