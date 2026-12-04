# 최과학 쪽수 찾기 (`gyojae-jjok/`)

교재 · 교과서 몇 쪽이 어느 단원인지 바로 알려 주는 앱. 말로 묻고(🎤) 소리로 듣는다(🔊).
주소: https://miyeongssam.github.io/choigwahak-science/gyojae-jjok/

## 묻는 법
- `미래엔 통합과학2 119쪽` — 그 쪽의 대단원 › 중단원 › 소단원, 소단원 · 중단원 · 대단원 쪽 범위, 같은 소단원의 다른 책 쪽
- `비상 통과2 산화` — 낱말이 든 단원
- `완자 역학과 에너지`, `EBS 화학 목차` — 목차(줄을 누르면 자세히)
- 장부에 없는 쪽이면 바로 앞 · 다음 단원과 끝 · 시작 쪽을 알려 준다(짐작한 쪽은 만들지 않음)

## 자료 고치는 법
1. 원본은 `00_학원데이터\교재쪽수.csv`(TP-). `data.js`는 손으로 고치지 않는다.
2. 장부를 고친 뒤 `python build_data.py 교재쪽수.csv gyojae-jjok/data.js`로 다시 만든다(필요한 칸만 옮김 — 교재 파일 경로 · 근거 · 메모는 안 옮김).
3. `sw.js`의 `VERSION`을 하나 올리고 PR → 머지.

## 파일
| 파일 | 하는 일 |
|---|---|
| `index.html` | 화면 · 찾기 · 말로 묻기(Web Speech) · 읽어 주기 |
| `data.js` | 교재쪽수.csv에서 만든 자료 |
| `build_data.py` | 장부 → data.js |
| `install-guide.js/.css` | 홈 화면 설치 안내(pwa-install-guide 표준 모듈) |
| `manifest.webmanifest` · `sw.js` · 아이콘 | 홈 화면 앱 · 인터넷 없이 열기 |
