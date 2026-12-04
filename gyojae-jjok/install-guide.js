/*
 * PWA 홈 화면 설치 안내 — 프레임워크 없이 쓰는 모듈 · 외부 연결 없음 (결정 D-769 · D-765)
 *
 * 쓰는 법(<head>에서 일찍 불러야 크롬 설치 신호를 놓치지 않는다):
 *   <link rel="stylesheet" href="install-guide.css">
 *   <script src="install-guide.js"></script>
 *   <script>InstallGuide.init({ appName: '앱이름', skip: ['/test/', '/n/'], hideDays: 0, bottomOffset: 0 });</script>
 *   설정 화면 단추에서는 InstallGuide.help(), 상태는 InstallGuide.state()
 *
 * 옵션
 *   appName      안내 창에 나오는 앱 이름
 *   skip         설치 안내를 띄우지 않을 주소 앞부분(할 일 하러 온 화면 — QR OMR · 문자 소식, D-765)
 *   hideDays     ✕를 누른 뒤 숨길 날 수. 0 = 이번 방문(탭)만 · 사이큐브는 7(D-493)
 *   bottomOffset 아래 탭바 높이(px) — 배너를 그 위로
 *   jump         앱 안 화면(카톡 등)에서 크롬 · 사파리로 저절로 넘길지(기본 true)
 */
(function () {
  'use strict';
  const UA = navigator.userAgent;
  const APP_URL = location.origin + location.pathname;
  const IN_APP = [[/KAKAOTALK/i, '카카오톡'], [/Slack/i, '슬랙'], [/NAVER\(inapp/i, '네이버 앱'], [/Instagram/i, '인스타그램'],
    [/FBAN|FBAV|FB_IAB/i, '페이스북'], [/\bLine\//i, '라인'], [/BAND\//i, '밴드'], [/DaumApps/i, '다음 앱'], [/Telegram/i, '텔레그램'], [/everytimeApp/i, '에브리타임']];
  const HIDE_KEY = 'ig-hidden-until';
  const opt = { appName: '앱', skip: [], hideDays: 0, bottomOffset: 0, jump: true };
  let deferred = null;   // 크롬 설치 신호(beforeinstallprompt) — 깔지 않은 폰에만 온다
  let installed = false;
  let jumped = false;
  let ready = false;

  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const isStandalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const isIOS = () => /iphone|ipad|ipod/i.test(UA) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const skipped = () => opt.skip.some((p) => location.pathname.startsWith(p));
  const chromeIntent = () => `intent://${location.host}${location.pathname}${location.search}#Intent;scheme=https;package=com.android.chrome;S.browser_fallback_url=${encodeURIComponent(APP_URL)};end`;
  const kakaoSafari = () => `kakaotalk://web/openExternal?url=${encodeURIComponent(location.href)}`;

  function state() {
    if (isStandalone()) return { kind: 'app' };
    const ios = isIOS();
    const android = /Android/i.test(UA);
    if (!ios && !android) return { kind: 'desktop' };
    const hit = IN_APP.find(([re]) => re.test(UA));
    if (hit) return { kind: 'inapp', name: hit[1], ios, android, kakao: /KAKAOTALK/i.test(UA) };
    if (ios) {
      if (/CriOS|FxiOS|EdgiOS|OPiOS|Whale/i.test(UA)) return { kind: 'other', name: '다른 브라우저', ios };
      if (!/Safari\//.test(UA)) return { kind: 'inapp', name: '앱 안 화면', ios };
      return { kind: 'safari', ios };
    }
    if (/; wv\)/.test(UA)) return { kind: 'inapp', name: '앱 안 화면', android };
    const other = UA.match(/SamsungBrowser|EdgA|OPR|Whale|YaBrowser|Firefox|UCBrowser|MiuiBrowser|HuaweiBrowser/i);
    if (other || !/Chrome\//.test(UA)) return { kind: 'other', name: other && /Samsung/i.test(other[0]) ? '삼성 인터넷' : '다른 브라우저', android };
    return { kind: 'chrome', android };
  }

  function hidden() {
    try {
      if (sessionStorage.getItem(HIDE_KEY)) return true;
      const t = Number(localStorage.getItem(HIDE_KEY) || 0);
      return t > Date.now();
    } catch { return false; }
  }
  function hide() {
    try {
      if (opt.hideDays > 0) localStorage.setItem(HIDE_KEY, String(Date.now() + opt.hideDays * 864e5));
      else sessionStorage.setItem(HIDE_KEY, '1');
    } catch { /* 저장이 막혀도 이번 화면에서는 닫힌다 */ }
  }

  function modal(inner, onMount) {
    const wrap = document.createElement('div');
    wrap.className = 'ig-wrap';
    wrap.innerHTML = `<div class="ig-modal" role="dialog" aria-modal="true">${inner}</div>`;
    document.body.appendChild(wrap);
    wrap.addEventListener('click', (e) => { if (e.target === wrap || e.target.closest('[data-ig=close]')) wrap.remove(); });
    if (onMount) onMount(wrap);
  }
  const okBtn = '<div class="ig-btns"><button type="button" class="ig-btn ig-primary" data-ig="close">알겠어요</button></div>';
  function androidGuide() {
    modal(`<h2>📲 안드로이드에서 앱으로 설치하기</h2>
      <ol class="ig-steps"><li>크롬 오른쪽 위 <b>⋮</b>(점 세 개)를 누르세요</li><li><b>「앱 설치」</b> 또는 <b>「홈 화면에 추가 → 설치」</b>를 누르세요</li><li>홈 화면에 생긴 <b>${esc(opt.appName)}</b> 아이콘으로 여세요</li></ol>
      <div class="ig-note">「바로가기 만들기」는 고르지 마세요. 앱이 아니라 크롬 안에서 열리는 바로가기예요.</div>${okBtn}`);
  }
  function iosGuide() {
    modal(`<h2>📲 아이폰에서 앱으로 설치하기</h2>
      <ol class="ig-steps"><li>화면 아래 가운데 <b>공유 버튼(□↑)</b>을 누르세요</li><li>메뉴를 내려 <b>「홈 화면에 추가」</b> → <b>추가</b>를 누르세요</li><li>홈 화면에 생긴 <b>${esc(opt.appName)}</b> 아이콘으로 여세요</li></ol>
      <div class="ig-note">사파리에서만 돼요. 사파리에서 적은 내용은 설치한 앱으로 옮겨지지 않으니, 설치한 앱에서 시작하세요.</div>${okBtn}`);
  }
  function openInBrowserGuide(st) {
    const target = st.ios ? '사파리' : '크롬';
    const why = st.name === '삼성 인터넷' ? '삼성 인터넷에서는 설치가 막혀요.' : `지금 <b>${esc(st.name || '다른 화면')}</b>에서 열려 있어요.`;
    modal(`<h2>⚠️ 이 화면에서는 설치가 안 돼요</h2>
      <p>${why} <b>${target}</b>에서 열어야 설치돼요.</p>
      ${st.android ? '<button type="button" class="ig-btn ig-primary ig-block" data-open="chrome">크롬으로 열기</button>' : ''}
      ${st.ios && st.kakao ? '<button type="button" class="ig-btn ig-primary ig-block" data-open="kakao">사파리로 열기</button>' : ''}
      <input class="ig-input" id="igUrl" readonly value="${esc(APP_URL)}" aria-label="앱 주소">
      <button type="button" class="ig-btn ig-block" data-copy>📋 주소 복사</button>
      <p class="ig-small">단추가 안 되면 주소를 복사해서 <b>${target} 주소창</b>에 붙여넣고 여세요.</p>
      <div class="ig-btns"><button type="button" class="ig-btn" data-ig="close">닫기</button></div>`, (w) => {
      w.addEventListener('click', async (e) => {
        const o = e.target.closest('[data-open]');
        if (o && o.dataset.open === 'chrome') location.href = chromeIntent();
        if (o && o.dataset.open === 'kakao') location.href = kakaoSafari();
        const c = e.target.closest('[data-copy]');
        if (c) {
          let ok = false;
          try { await navigator.clipboard.writeText(APP_URL); ok = true; } catch { const i = w.querySelector('#igUrl'); i.select(); ok = document.execCommand('copy'); }
          c.textContent = ok ? `복사했어요. ${target} 주소창에 붙여넣으세요` : '주소를 길게 눌러 직접 복사하세요';
        }
      });
    });
  }

  async function help() {
    const st = state();
    if (st.kind === 'app' || st.kind === 'desktop') return;
    if (st.kind === 'chrome' && deferred) {
      const evt = deferred;
      deferred = null;
      evt.prompt();
      try { const c = await evt.userChoice; if (c && c.outcome === 'accepted') { installed = true; updateBar(); } } catch { /* 취소 */ }
      return;
    }
    if (st.kind === 'chrome') return androidGuide();
    if (st.kind === 'safari') return iosGuide();
    return openInBrowserGuide(st);
  }

  // 배너를 보일지: 깐 앱 · 컴퓨터 · 할 일 화면 · 닫음 · 넘어가는 중이면 안 보임.
  // 안드로이드 크롬은 설치 신호가 왔을 때만 보인다 — 이미 깐 폰에는 신호가 오지 않는다(D-769 ③).
  function shouldShow(st) {
    if (!ready || installed || jumped || skipped() || hidden()) return false;
    if (st.kind === 'app' || st.kind === 'desktop') return false;
    if (st.kind === 'chrome') return !!deferred;
    return true;
  }

  function updateBar() {
    const st = state();
    const show = shouldShow(st);
    document.body.classList.toggle('ig-on', show);
    let bar = document.getElementById('igBar');
    if (!show) { if (bar) bar.remove(); return; }
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'igBar';
      bar.className = 'ig-bar';
      bar.setAttribute('role', 'region');
      bar.setAttribute('aria-label', '앱 설치 안내');
      bar.addEventListener('click', (e) => {
        if (e.target.closest('[data-ig=x]')) { hide(); updateBar(); } else if (e.target.closest('[data-ig=go]')) help();
      });
      document.body.appendChild(bar);
    }
    const ok = st.kind === 'chrome' || st.kind === 'safari';
    bar.classList.toggle('ig-warn', !ok);
    bar.innerHTML = `<button type="button" class="ig-go" data-ig="go">${ok ? '📲 홈 화면에 앱으로 설치' : `⚠️ ${st.ios ? '사파리' : '크롬'}에서 열어야 설치돼요`}</button><button type="button" class="ig-x" data-ig="x" aria-label="닫기">✕</button>`;
  }

  // 앱 안 화면(카톡 · 슬랙 · 네이버 …)이면 열자마자 한 번 크롬(아이폰 카톡은 사파리)으로 넘긴다.
  // 넘어가지 못하면(아이폰 슬랙 등) 1.5초 뒤 주황 배너가 나온다.
  function jump() {
    const st = state();
    if (!opt.jump || st.kind !== 'inapp' || skipped() || hidden()) return;
    let url = null;
    if (st.android) url = chromeIntent();
    else if (st.ios && st.kakao) url = kakaoSafari();
    if (!url) return;
    jumped = true;
    window.InstallGuide.jumpUrl = url;   // 시험에서 넘긴 주소를 확인한다
    try { location.assign(url); } catch { /* 막히면 배너로 */ }
    setTimeout(() => { jumped = false; updateBar(); }, 1500);
  }

  window.addEventListener('beforeinstallprompt', (e) => {
    if (state().kind !== 'chrome' || skipped()) return;
    e.preventDefault();
    deferred = e;
    if (ready) updateBar();
  });
  window.addEventListener('appinstalled', () => { deferred = null; installed = true; updateBar(); });

  window.InstallGuide = {
    init(o) {
      Object.assign(opt, o || {});
      if (opt.bottomOffset) document.documentElement.style.setProperty('--ig-bottom', opt.bottomOffset + 'px');
      ready = true;
      jump();
      if (document.body) updateBar(); else document.addEventListener('DOMContentLoaded', updateBar);
    },
    state, help, updateBar,
    url: APP_URL
  };
})();
