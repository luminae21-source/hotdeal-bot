#!/usr/bin/env python3
"""posts.json(채널에 게시된 딜) -> docs/ 정적 사이트. GitHub Pages로 서빙. 외부 패키지 없음."""
import calendar, collections, difflib, hashlib, html, itertools, json, os, re, shutil, time, urllib.parse

BASE = "https://hotdealpick.kr/"
GC_CODE = "hotdealpick"  # GoatCounter 사이트 코드(10/11 진우 결정 '측정 붙이기' — 10/23 진우 가입, hotdealpick.goatcounter.com). 비어 있으면 측정 X · 진우 본인 방문 빼기 = hotdealpick.kr/#toggle-goatcounter
GC_JS = ("document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[rel~=\"nofollow\"]:not([data-gc^=\"promo/\"])');"  # 구매 링크(바깥 몰) 클릭 = 이벤트 buy/몰 주소+경로(10/24 E — 상품마다 셈, 쿼리 X)
         "if(!a||!window.goatcounter||!goatcounter.count)return;var h;try{h=new URL(a.href);h=h.hostname+h.pathname}catch(x){return}"
         "goatcounter.count({path:'buy/'+h,title:(a.getAttribute('aria-label')||a.textContent||'').trim().slice(0,80),event:true});var L,N;try{L=sessionStorage.getItem('hp_lv');N=sessionStorage.getItem('hp_l3')}catch(x){}if(L)goatcounter.count({path:'layout/'+L+'/buy',title:'화면 '+L+' 구매 클릭',event:true});if(L&&N)goatcounter.count({path:'layout3/'+L+'/buy',title:'화면 '+L+' 구매 클릭(3안 배정)',event:true})});"  # 화면 꼬리표 = 이 탭 방문을 센 화면(중간에 바꿔도 — 방문·구매가 같은 쪽, 방문 안 셌으면 X) · buy/는 그대로(gc_top·cp_score가 읽음)
         "document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('a[data-ev],[data-gc]');"  # 기획전 배너 = 이벤트 banner/행사 · 칸별(data-gc) = mall/몰·top/N·deadline/글·drop/글·changes/종류(10/24 Cowork — 어느 칸을 누르는지)
         "if(b&&window.goatcounter&&goatcounter.count)goatcounter.count({path:b.getAttribute('data-gc')||'banner/'+b.getAttribute('data-ev'),title:(b.getAttribute('aria-label')||b.textContent||'').trim().slice(0,80),event:true})});"
         "function hpL(){var c=document.documentElement.classList;return c.contains('lay-b')?'B':c.contains('lay-c')?'C':'A'}"  # 화면 고르기(10/24 Cowork·진우 · C 혼합형 10/25): layout/A·B·C = 방문(탭 세션 1번 · 저장소 막혀 무작위가 안 된 사람 = 실험 밖) · layout/A/buy·B/buy = 구매 클릭 · layout/switch = 바꾸기 버튼(data-gc)
         "addEventListener('load',function(){var g=window.goatcounter;if(!g||!g.count)return;try{if(localStorage.getItem('hp_layout')!==hpL().toLowerCase()||sessionStorage.getItem('hp_lv'))return;sessionStorage.setItem('hp_lv',hpL());var n=localStorage.getItem('hp_lc')==='3';if(n)sessionStorage.setItem('hp_l3','1')}catch(x){return}g.count({path:'layout/'+hpL(),title:'화면 '+hpL()+' 방문',event:true});if(n)g.count({path:'layout3/'+hpL(),title:'화면 '+hpL()+' 방문(3안 배정)',event:true})});")  # layout3/ = C를 연 뒤(10/25) 무작위 1/3로 배정된 사람만 — A·B·C 공정 비교(예전 A·B 사람 = 다시 오는 사람이라 따로)


GC_APP = ("window.goatcounter={referrer:function(r){return /[?&]src=app(&|$)/.test(location.search)||matchMedia('(display-mode: standalone)').matches&&!document.referrer?'app':r},"
          "path:function(p){return p.replace(/([?&])src=app(&|$)/,function(m,a,b){return b?a:''})}};")  # 웹앱(start_url ?src=app·홈 화면에서 연 첫 화면) = 출처 'app', 경로는 ?src 빼고 같은 쪽


def gc_tag():
    """GoatCounter(무료·쿠키 없음): 방문 + 구매 링크 클릭(이벤트 'buy/몰 주소'). 채널 구분은 글 속 사이트 링크의 ?ref=th·tg·ig(GoatCounter가 출처로 셈), 웹앱 = 'app'(GC_APP)."""
    return f'<script>{GC_APP}</script><script data-goatcounter="https://{GC_CODE}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script><script>{GC_JS}</script>' if GC_CODE else ""
CHANNEL = "https://t.me/hotdeal_pick"
BLOG = "https://blog.naver.com/hotdeal_pick"
INSTA = "https://www.instagram.com/hotdealpick.kr/"
THREADS = "https://www.threads.com/@hotdealpick.kr"
GOLDBOX = "https://link.coupang.com/a/hBMtMDCxFY"  # 쿠팡 파트너스 간편 링크: 골드박스 페이지(coupang.com/np/goldbox), 10/6 생성. 클릭 후 24시간 안 쿠팡 구매가 실적
CP_HOME = "https://link.coupang.com/a/hHgmfLTIUm"  # = hotdeal.CP_HOME(10/9 진우 파트너스 간편 링크 '쿠팡 홈' — 행사 글 버튼) · 기획전 쿠팡 카드(promo_go)
CHANNEL_WEB = "https://t.me/s/hotdeal_pick"  # 텔레그램 채널 웹 보기(앱 없이 열림)
TITLE = "핫딜픽"  # 브랜드 이름 (텔레그램·블로그·스레드·인스타·페이스북 모두 핫딜픽, 10/5 통일)
ALT_NAMES = ["핫딜 픽", "hotdealpick", "hotdealpick.kr"]  # TT 10/27: JSON-LD alternateName(띄어쓰기·영문·주소로 찾아도 같은 사이트)
DISCLOSURE = "이 사이트는 쿠팡 파트너스·토스쇼핑 쉐어링크·네이버 쇼핑 커넥트·올리브영 쇼핑 큐레이터 등 제휴 마케팅 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받을 수 있습니다."
CAT_ICON = {  # 품목 선 아이콘(10/24 진우 — 사진 없을 때 이모지 대신, 아래 메뉴 선 아이콘과 같은 모양 · 틀린 그림 X: 뷰티 = 펌프 병·제철 = 잎·패션 = 옷걸이)
    "life": '<circle cx="8" cy="9" r="5"/><circle cx="8" cy="9" r="1.25"/><path d="M8 4h8a5 5 0 0 1 5 5v11l-1.5-1-1.5 1-1.5-1-1.5 1v-6H8"/>',  # 휴지 롤
    "food": '<path d="M3 12a9 9 0 0 0 18 0Z"/><path d="M5.5 12a6.5 5 0 0 1 13 0"/><path d="M9 21.5h6"/>',  # 밥그릇
    "beauty": '<rect x="7" y="10" width="10" height="12" rx="2"/><path d="M10 10V7.5h4V10"/><path d="M12 7.5V4"/><path d="M9.5 4H15l1.5 1.5"/><path d="M10 15h4"/>',  # 펌프 병(립스틱 X)
    "kitchen": '<path d="M2 12h20"/><path d="M20 12v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8"/><path d="m4 8 16-4"/><path d="m8.86 6.78-.45-1.81a2 2 0 0 1 1.45-2.43l1.94-.48a2 2 0 0 1 2.43 1.46l.45 1.8"/>',  # Lucide cooking-pot
    "laundry": '<path d="M3 8h18"/><path d="m4.5 8 1.4 11.3A2 2 0 0 0 7.9 21h8.2a2 2 0 0 0 2-1.7L19.5 8"/><path d="M6.2 12.5h11.6"/><path d="M6.7 16.5h10.6"/><path d="M8 8a4 3 0 0 1 8 0"/>',  # 빨래 바구니
    "snack": '<path d="M12 2a10 10 0 1 0 10 10 4 4 0 0 1-5-5 4 4 0 0 1-5-5"/><path d="M8.5 8.5v.01"/><path d="M16 15.5v.01"/><path d="M12 12v.01"/><path d="M11 17v.01"/><path d="M7 14v.01"/>',  # Lucide cookie
    "coffee": '<path d="M10 2v2"/><path d="M14 2v2"/><path d="M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1"/><path d="M6 2v2"/>',  # Lucide coffee(AAA 커피·차)
    "heat": '<path d="M12 2 12 22M20.66 7 3.34 17M20.66 17 3.34 7"/><path d="M14.6 2.7 12 5.2 9.4 2.7M5.25 5.1 6.11 8.6 2.65 9.6M2.65 14.4 6.11 15.4 5.25 18.9M9.4 21.3 12 18.8 14.6 21.3M18.75 18.9 17.89 15.4 21.35 14.4M21.35 9.6 17.89 8.6 18.75 5.1"/>',  # 눈송이
    "season": '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',  # Lucide leaf(고구마 X)
    "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9v11a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V9"/><path d="M10 21v-6h4v6"/>',  # 집
    "fashion": '<path d="M10 5.5a2 2 0 1 1 2 2V9"/><path d="M12 9 2.8 15.6a1 1 0 0 0 .6 1.8h17.2a1 1 0 0 0 .6-1.8Z"/>',  # 옷걸이(양말 X)
    "digital": '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',  # Lucide plug
    "car": '<path d="M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2"/><circle cx="7" cy="17" r="2"/><path d="M9 17h6"/><circle cx="17" cy="17" r="2"/>',  # Lucide car(10/26 Cowork 자동차 칸)
    "pet": '<circle cx="11" cy="4" r="2"/><circle cx="18" cy="8" r="2"/><circle cx="20" cy="16" r="2"/><path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045Q6.52 17.48 4.46 16.84A3.5 3.5 0 0 1 5.5 10Z"/>',  # Lucide paw-print(YY 반려동물)
    "sport": '<path d="M14.4 14.4 9.6 9.6"/><path d="M18.66 21.5a2 2 0 1 1-2.83-2.83l-1.77 1.77a2 2 0 1 1-2.83-2.83l6.36-6.36a2 2 0 1 1 2.83 2.83l-1.77 1.77a2 2 0 1 1 2.83 2.83Z"/><path d="m21.5 21.5-1.4-1.4"/><path d="M3.9 3.9 2.5 2.5"/><path d="M6.4 12.77a2 2 0 1 1-2.83-2.83l1.77-1.77a2 2 0 1 1-2.83-2.83l2.83-2.83a2 2 0 1 1 2.83 2.83l1.77-1.77a2 2 0 1 1 2.83 2.83Z"/>',  # Lucide dumbbell(YY 운동)
    "": '<path d="M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4Z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/>',  # Lucide shopping-bag(품목 없음)
}

def theme_css(css):
    """@media(prefers-color-scheme:dark){규칙} -> 🌙 고름(data-theme=dark) + 📱 폰 설정 다크(☀ 고름이면 X) — AAA 테마 고르기(10/27 진우). :where = 선택자 우선순위 그대로 · html에 붙는 클래스는 'html.x …'로(.lb .im X)."""
    on = lambda r, c: re.sub(r"(^|})([^{}]+)\{", lambda m: m[1] + ",".join(re.sub(r"^(:root|html[\w.-]*)", rf"\1:where({c})", x) if re.match(r":root|html", x) else f":where(:root{c}) {x}" for x in m[2].split(",")) + "{", r)
    return re.sub(r"@media\(prefers-color-scheme:dark\)\{((?:[^{}]*\{[^{}]*\})*)\}", lambda m: on(m[1], "[data-theme=dark]") + "@media(prefers-color-scheme:dark){" + on(m[1], ":not([data-theme=light])") + "}", css)


CSS = """*{box-sizing:border-box}[hidden]{display:none!important}
:root{--bg:#F6F7F9;--card:#fff;--ink:#14161B;--sub:#6B7180;--line:#ECEEF2;--acc:#E5303F;--chip:#F1F3F6;--btn:#14161B;--btnt:#fff;--pk:#E8435A;--pkbg:linear-gradient(160deg,#FFE3E8,#FFF1E6);--pkln:rgba(232,67,90,.14);--pkt:#B3202F;--accf:#E5303F;--cpb:linear-gradient(160deg,#FFE5E3,#FFF2EE);--cpt:#C2202C;--tsb:linear-gradient(160deg,#E3EEFF,#EEF5FF);--tst:#1B64DA;--nvb:linear-gradient(160deg,#E2F7EA,#F0FAF3);--nvt:#00703A;color-scheme:light}
@media(prefers-color-scheme:dark){:root{--bg:#0F1013;--card:#1A1C21;--ink:#ECEEF2;--sub:#9AA0AC;--line:#262931;--acc:#FF5A66;--chip:#24272E;--btn:#ECEEF2;--btnt:#14161B;--pkbg:linear-gradient(160deg,#3A1E27,#33261F);--pkln:rgba(255,92,114,.18);--pkt:#FF9AA6;--cpb:linear-gradient(160deg,#3A1E22,#2E2224);--cpt:#FF8A8F;--tsb:linear-gradient(160deg,#1B2A44,#1E2633);--tst:#6AA5FF;--nvb:linear-gradient(160deg,#17332A,#1D2B26);--nvt:#3DDC84;color-scheme:dark}}
@font-face{font-family:"HDP Sans";src:url(/fonts/hdpsans-v1.woff2) format("woff2");font-weight:400 800;font-display:swap}
body{margin:0;font:15px/1.5 "HDP Sans",-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.2px;background:var(--bg);color:var(--ink);-webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:anywhere}
a{color:inherit}main{max-width:560px;margin:0 auto;padding:0 calc(16px + env(safe-area-inset-right)) calc(88px + env(safe-area-inset-bottom)) calc(16px + env(safe-area-inset-left))}
a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
html{scroll-padding:calc(72px + env(safe-area-inset-top)) 0 calc(76px + env(safe-area-inset-bottom))}html.inapp{scroll-padding:128px 0 16px}
.hd{position:sticky;top:-48px;z-index:10;margin:0 -16px;padding:env(safe-area-inset-top) 16px 0;background:var(--bg);box-shadow:0 1px 0 var(--line)}
.hr{display:flex;align-items:center;gap:8px;height:48px}.hr .lg{flex:1;min-width:0;display:flex;align-items:center;gap:8px;text-decoration:none;color:var(--ink)}
.logo{display:block;width:32px;height:32px}
.lg b,.lg h1{margin:0;font-size:19px;font-weight:900;letter-spacing:-.7px;line-height:1}
.ib::before{content:"";position:absolute;inset:-3px}.ib{position:relative;display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:var(--card);border:1px solid var(--line);color:var(--ink);text-decoration:none}
.ib svg,.nav svg,.sb svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.ib b{position:absolute;top:-4px;right:-4px;min-width:17px;height:17px;padding:0 4px;border-radius:9px;background:var(--accf);color:#fff;font-size:10.5px;line-height:17px;text-align:center}.ib b:empty{display:none}
.sb{position:relative;display:block;padding:0 0 6px}.sb svg{position:absolute;left:12px;top:11px;color:var(--acc)}.sb input{width:100%;height:42px;border:2px solid var(--acc);border-radius:12px;padding:0 10px 0 38px;font:inherit;font-size:16px;letter-spacing:-.3px;background:var(--card);color:var(--ink)}.sb input::placeholder{color:var(--sub)}
.dis{font-size:11.5px;line-height:1.5;color:var(--sub);margin:10px 2px 0}.pcr{margin:3px 2px 0;font-size:10.5px;color:var(--sub)}
.t{color:var(--sub);font-size:12.5px}
.tp{margin:16px 0 0;padding:20px 16px 6px;border-radius:24px;background:var(--pkbg)}
.ev{flex:0 0 88%;min-width:0;scroll-snap-align:start;display:flex;align-items:center;gap:12px;min-height:64px;padding:10px 14px;border-radius:18px;background:var(--pkbg);box-shadow:inset 0 0 0 1px var(--pkln);text-decoration:none;color:var(--ink)}
.ev .em{font-size:24px;line-height:1}.ev .tx{display:flex;flex-direction:column;flex:1;min-width:0}.ev b{font-size:15.5px;font-weight:800;letter-spacing:-.4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ev small{color:var(--sub);font-size:12.5px;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.ev .go{flex:none;color:var(--pkt);font-size:13.5px;font-weight:800}
.evn{margin:10px 0 0;padding:12px 14px;border-radius:14px;background:var(--pkbg);font-size:13.5px;font-weight:600;letter-spacing:-.3px}.dd{color:var(--acc);font-weight:800}
.tp .pn{margin:0 0 6px;font-size:11px;line-height:1.5;color:var(--sub)}.tp .k{color:var(--acc);font-size:12px;font-weight:800;letter-spacing:.2px}.tp h2{margin:6px 0 2px;font-size:23px;line-height:1.3;font-weight:800;letter-spacing:-.8px}.tp .d{color:var(--sub);font-size:13px;margin:0 0 6px}
.pk{display:grid;grid-template-columns:16px 64px minmax(0,1fr) auto;align-items:center;gap:10px;padding:14px 0;border-top:1px solid var(--pkln)}.pk:first-of-type{border-top:0}
.pk .rk{color:var(--acc);font-size:17px;font-weight:800;text-align:center}.pk .im{width:64px;height:64px;border-radius:16px;font-size:30px}
.pk h3{margin:3px 0 2px;font-size:14.5px;line-height:1.35;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.pk h3 a{text-decoration:none}
.pk .pr{font-size:18px;font-weight:800;letter-spacing:-.6px;line-height:1.3}.pk .go{display:flex;align-items:center;height:44px;padding:0 14px;border-radius:12px;background:var(--pk);color:#fff;font-size:14px;font-weight:700;text-decoration:none;white-space:nowrap}
.mc{display:inline-block;padding:1px 6px;border-radius:6px;background:var(--chip);color:var(--sub);font-size:11.5px;font-weight:600;letter-spacing:-.2px}
.ex{color:var(--acc);font-size:12px;font-weight:700}.u{color:var(--sub);font-size:12px;line-height:1.45}
.im{position:relative;display:grid;place-items:center;overflow:hidden;background:var(--c,var(--chip));text-decoration:none}.im img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#fff}.ci{display:block;width:1em;height:1em;background:var(--ci,var(--sub));-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat}.deal .im .ci{width:.7em;height:.7em}
.im.bg{grid-template-columns:1fr 1fr;grid-auto-rows:1fr;gap:2px;place-items:stretch;background:#fff}.im.bg img{position:static;min-height:0}.bn{position:absolute;left:6px;bottom:6px;padding:2px 7px;border-radius:999px;background:rgba(17,17,17,.78);color:#fff;font-size:11px;font-weight:800;line-height:16px}
.sq>b{display:block;margin:0 2px 6px;font-size:12.5px;font-weight:800;color:var(--sub)}.srl{list-style:none;margin:14px 0;padding:0}.srl li a{display:block;padding:14px 4px;border-top:1px solid var(--line);color:inherit;text-decoration:none}.srl b{display:block;font-size:16px}.srl span{font-size:13px;color:var(--sub)}.srn{margin:12px 0 0;font-size:13.5px;line-height:1.7}.srn a{margin-left:6px;font-weight:700}
.bl{list-style:none;margin:14px 0 0;padding:0}.bi{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid var(--line)}.bi img,.bi .bx{flex:none;width:84px;height:84px;border-radius:12px;object-fit:contain;background:#fff}.bi .bx{background:var(--chip)}.bi div{min-width:0;flex:1}.bi b{display:block;font-size:15px;line-height:1.35}.bi .pr{display:block;margin-top:4px;font-size:17px;font-weight:800}.bi small{display:block;color:var(--sub);font-size:12.5px}.bi p{margin:4px 0 0;font-size:13.5px;color:var(--sub)}.bi>div>a{margin-top:8px;padding:9px 12px;font-size:14px}
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:12px 0 0}
.tile{display:flex;flex-direction:column;align-items:center;gap:6px;padding:12px 2px 10px;border-radius:18px;background:var(--card);box-shadow:0 1px 0 var(--line);text-decoration:none;font-size:13px;font-weight:600;letter-spacing:-.4px;white-space:nowrap}
.tile i{display:grid;place-items:center;width:40px;height:40px;border-radius:12px;background:var(--c);font-style:normal;font-size:22px}
.sec{margin:28px 0 0}.sec>h2{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin:0 2px 2px;font-size:19px;font-weight:800;letter-spacing:-.6px}.sec>h2 small{color:var(--sub);font-size:13px;font-weight:600;letter-spacing:-.2px}.sec>.t{margin:0 2px}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:12px}
.g{position:relative;display:flex;flex-direction:column;min-width:0;padding:8px 8px 12px;border-radius:20px;background:var(--card);box-shadow:0 1px 0 var(--line)}
.g .im{height:118px;border-radius:14px;font-size:46px}.g .bdg{position:absolute;top:8px;left:8px;padding:3px 7px;border-radius:8px;font-size:11px;font-weight:800;letter-spacing:-.2px;background:var(--card);color:var(--ink)}.g .bdg.f{background:var(--accf);color:#fff}.g .bdg.w{background:rgba(20,22,27,.72);color:#fff}
.g .mc{margin:9px 2px 0;align-self:flex-start}.g h3{margin:5px 2px 4px;font-size:14px;line-height:1.4;font-weight:600;letter-spacing:-.3px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.g h3 a{text-decoration:none}.g h3 a::after{content:"";position:absolute;inset:0;border-radius:20px}
.g .pr{margin:0 2px;font-size:17px;font-weight:800;letter-spacing:-.6px;line-height:1.3}.g .u,.g .ex{margin:1px 2px 0}
.like{position:absolute;z-index:2;top:12px;right:12px;display:grid;place-items:center;width:34px;height:34px;padding:0;border:0;border-radius:17px;background:rgba(255,255,255,.86);color:#6B7180;cursor:pointer}.like::before{content:"";position:absolute;inset:-5px}.like svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.like[aria-pressed=true]{color:var(--acc)}.like[aria-pressed=true] svg{fill:currentColor}
.g .im{background:#F3F4F6;padding:4px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.04)}.g .im img{top:4px;left:4px;width:calc(100% - 8px);height:calc(100% - 8px);border-radius:6px;background:transparent;mix-blend-mode:multiply}.g .im.bg{gap:2px}.g .im.bg img{width:100%;height:100%;object-fit:contain}.g .im.tim img{mix-blend-mode:normal}.g .im.tim.ld img{background:#fff}.g .im.sk .ci,.g .im:has(img) .ci{display:none}.g .im.sk:not(.ld){background:linear-gradient(100deg,#F3F4F6 30%,#E6E8EC 50%,#F3F4F6 70%) 0 0/200% 100%;animation:sk 1.4s ease-in-out infinite}@keyframes sk{from{background-position:100% 0}to{background-position:-100% 0}}@media(prefers-reduced-motion:reduce){.g .im.sk{animation:none}}.g .cr2{display:flex;align-items:center;gap:6px;min-height:32px;margin:6px 2px 0}.g .cr2 .mc{margin:0;align-self:center}.g .cr2 .bdg{position:static;padding:2px 7px;border-radius:6px;font-size:11px;font-weight:800;line-height:16px;background:var(--chip);color:var(--sub)}.g .cr2 .bdg.f{background:rgba(229,57,53,.16);color:#ff7a70}.g .cr2 .like{position:relative;top:auto;right:auto;flex:none;margin-left:auto;width:32px;height:32px;background:none;color:#9aa0a6}.g .cr2 .like svg{width:17px;height:17px}.g .cr2 .like[aria-pressed=true]{color:var(--acc)}
.g .s,.g .bd,.g .go,.g .rx,.g .sv{margin:2px 2px 0;font-size:12px;color:var(--sub)}.g .go{position:relative;z-index:1}.g:not(:has(.im)) h3{padding-right:36px}.g .go a{display:block;margin-top:8px;padding:9px 0;border-radius:10px;background:var(--chip);text-align:center;text-decoration:none;font-weight:700}
.all{display:flex;align-items:center;justify-content:center;min-height:52px;margin:12px 0 0;border-radius:14px;background:var(--btn);color:var(--btnt);text-decoration:none;font-weight:700;font-size:15px;letter-spacing:-.3px}
.btn{display:flex;align-items:center;justify-content:center;min-height:54px;margin-top:14px;padding:10px 12px;border-radius:14px;background:var(--accf);color:#fff;text-decoration:none;font-weight:800;font-size:17px;letter-spacing:-.4px;text-align:center}
.btn2{display:flex;align-items:center;justify-content:center;min-height:48px;margin-top:8px;padding:8px 12px;border-radius:14px;background:var(--card);border:1px solid var(--line);text-decoration:none;font-weight:700;text-align:center}
.chips{display:flex;gap:6px;margin:14px -16px 0;padding:0 16px 2px;overflow-x:auto;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}.chips a{flex:none}.chips a{display:flex;align-items:center;min-height:40px;padding:0 12px;border-radius:18px;background:var(--card);border:1px solid var(--line);text-decoration:none;font-size:13.5px;font-weight:600}.chips a[aria-current=page]{background:var(--btn);border-color:var(--btn);color:var(--btnt)}
.pg{display:flex;gap:8px;margin:16px 0 0}.pg a{flex:1}
h1.h{margin:18px 2px 2px;font-size:22px;font-weight:800;letter-spacing:-.8px;line-height:1.3}
.nav{position:fixed;left:0;right:0;bottom:0;z-index:9;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));padding:4px calc(4px + env(safe-area-inset-right)) calc(6px + env(safe-area-inset-bottom)) calc(4px + env(safe-area-inset-left));background:var(--card);border-top:1px solid var(--line)}
.nav a{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;min-height:52px;color:var(--sub);text-decoration:none;font-size:11.5px;font-weight:600}.nav a[aria-current=page]{color:var(--ink)}.nav a[aria-current=page] svg{stroke-width:2.4}
.inapp .nav{position:static;margin:10px -16px 0;padding:0;background:none;border:0}.inapp .hr .ib{display:none}.inapp main{padding-bottom:calc(32px + env(safe-area-inset-bottom))}
.card,.deal{background:var(--card);border-radius:20px;padding:16px;margin:14px 0;box-shadow:0 1px 0 var(--line)}.card h2{margin:0 0 8px;font-size:18px;letter-spacing:-.5px}
.deal .im{height:220px;border-radius:16px;font-size:80px;margin:-4px -4px 12px}.deal .dn{margin:6px 0 10px;font-size:20px;line-height:1.4;letter-spacing:-.6px}.deal .dn a{text-decoration:none}.hero{display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 8px}.hero .pr{font-size:28px;font-weight:800;letter-spacing:-.8px}.ship{font-size:13px;color:var(--sub)}
.deal .note{font-size:12px;color:var(--sub);text-align:center;margin:8px 0 0}.why{font-size:14px;color:var(--sub);font-weight:700;margin:18px 0 6px;padding-top:16px;border-top:1px solid var(--line)}.deal p{margin:0;font-size:15px;line-height:1.65}.deal p a{color:var(--acc)}
.bd{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0 2px}.bd b{font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px;line-height:1.5;background:var(--chip);color:var(--sub)}.b1{color:#15803d!important}.b2{color:var(--acc)!important}.b4{color:#d9480f!important}
.pick{display:flex;align-items:center;gap:8px;min-height:56px;padding:6px 10px;margin:8px 0;border-radius:14px;background:var(--card);box-shadow:0 1px 0 var(--line);text-decoration:none;font-weight:600}.pick b{color:var(--acc);font-size:19px;min-width:22px}.pick .pn{flex:1;min-width:0;line-height:1.3;font-size:14.5px}.pick .nm{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.pick .pu{display:block;width:max-content;max-width:100%;margin-top:1px;padding:0 6px;border-radius:999px;background:var(--chip);color:var(--ink);font-size:10.5px;font-weight:500;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;vertical-align:top}.pick .pt{position:relative;display:grid;place-items:center;width:48px;height:48px;margin:-4px 0;flex:none;border-radius:10px;overflow:hidden;background:var(--chip);font-style:normal;font-size:30px}.pick .pt>img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#fff}.pick .pt .lw{--s:30px;margin:0}.pick .pd{position:absolute;left:0;bottom:0;padding:0 4px;border-radius:0 6px 0 0;background:var(--accf);color:#fff;font-size:10.5px;font-weight:800;line-height:1.45;text-decoration:none}.pick em{display:flex;flex-direction:column;align-items:flex-end;gap:3px;font-style:normal;white-space:nowrap}.pick em i{font-style:normal;color:var(--ink);font-weight:800;font-size:16px;line-height:1.2}.pick em u{padding:2px 10px;border-radius:999px;background:var(--accf);color:#fff;font-size:12px;font-weight:700;line-height:1.5;text-decoration:none}.pick.ch em{color:var(--sub);font-size:13px}.alt{display:block;margin:-4px 0 8px 94px;font-size:14px;padding:10px 0}#today .d1{margin:2px 0 6px;font-size:12px;color:var(--sub)}.pch .u{display:inline-block;padding:12px 0}#today .dn{margin:12px 0 0;font-size:11px;line-height:1.55;color:var(--sub)}#today details{margin-top:10px}#today summary,.mo summary{cursor:pointer;min-height:44px;padding:10px 0;font-weight:700;color:var(--sub)}
.recs{display:flex;flex-wrap:wrap;gap:6px;margin:14px 0 4px}.recs h3{width:100%;margin:4px 2px 2px;font-size:15px}.recs a{display:flex;align-items:center;min-height:38px;padding:0 12px;border-radius:19px;background:var(--card);border:1px solid var(--line);text-decoration:none;font-size:13.5px}
.rec h3{font-size:16px;margin:18px 2px 2px}.stat{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}.stat div{background:var(--card);border-radius:14px;padding:12px;font-size:12px;color:var(--sub);box-shadow:0 1px 0 var(--line)}.stat b{display:block;font-size:20px;font-weight:800;color:var(--ink);letter-spacing:-.4px}
.tw{overflow-x:auto;margin:14px 0 8px;background:var(--card);border-radius:14px;box-shadow:0 1px 0 var(--line)}.tw table{width:100%;border-collapse:collapse;font-size:13px}.tw th,.tw td{padding:9px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}.tw th{color:var(--sub);font-weight:600;white-space:nowrap}.tw td:nth-child(-n+2),.tw td:nth-child(n+4){white-space:nowrap}.tw tr.min td{background:rgba(255,212,59,.18)}
.inst{position:fixed;z-index:8;left:0;right:0;bottom:calc(70px + env(safe-area-inset-bottom));display:flex;align-items:center;gap:4px;max-width:528px;margin:0 auto;padding:2px 0 2px 12px;min-height:48px;border-radius:14px;background:var(--card);border:1px solid var(--line);box-shadow:0 6px 20px rgba(20,22,27,.14);font-size:13px;line-height:1.35}@media(max-width:560px){.inst{left:10px;right:10px}}.inapp .inst{bottom:calc(10px + env(safe-area-inset-bottom))}main:has(>#inst:not([hidden])){padding-bottom:calc(150px + env(safe-area-inset-bottom))}.inst span{flex:1;min-width:0}.inst button{min-height:44px;border:0;border-radius:10px;font:inherit;font-weight:700;cursor:pointer;white-space:nowrap}#instb{background:var(--accf);color:#fff;padding:0 12px;font-size:14px}#instx{min-width:44px;background:none;color:var(--sub);font-size:16px}
footer{font-size:12px;color:var(--sub);text-align:center;padding:24px 44px 8px}footer a{color:var(--sub)}
#sr .t{margin:12px 2px 0}.sg{padding:2px 0 8px}.sg b{display:block;margin:0 2px 6px;font-size:12px;font-weight:700;color:var(--sub)}.sg div{display:flex;flex-wrap:wrap;gap:6px}.sg button{max-width:100%;padding:6px 12px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink);font:inherit;font-size:13.5px;font-weight:600;cursor:pointer;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#sr .sg{margin-top:10px}
@media(max-width:359px){main{padding-left:12px;padding-right:12px}.hd{margin:0 -12px;padding-left:12px;padding-right:12px}.tile{font-size:12px}.tp h2{font-size:21px}.pk{grid-template-columns:14px 56px minmax(0,1fr) auto;gap:8px}.pk .im{width:56px;height:56px}.pk .go{padding:0 10px}}
.mb{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:6px;margin:10px 0 0}.m{display:flex;align-items:center;justify-content:center;height:36px;border-radius:12px;text-decoration:none;font-size:13.5px;font-weight:700;letter-spacing:-.3px;white-space:nowrap}
.coupang.m,.coupang.mt{background:var(--cpb);color:var(--cpt)}.toss.m,.toss.mt{background:var(--tsb);color:var(--tst)}.naver.m,.naver.mt{background:var(--nvb);color:var(--nvt)}.m.evt{background:var(--pkbg);color:var(--pkt)}
.lb,html.lay-b .la,html.lay-c .la{display:none}html.lay-b .lb,html.lay-c .lb{display:block}.qr .qc,html.lay-c .qr+.qr{display:none}html.lay-c .qr .qc{display:flex}
html:not(.lay-b) .hd{top:0}html:not(.lay-b) .hr{height:56px}html:not(.lay-b) .hr .lg{flex:none}html:not(.lay-b) .lg b,html:not(.lay-b) .lg h1{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
html:not(.lay-b) .hr .ib{margin-left:auto}html:not(.lay-b) .hr .ib+.ib{display:none}html:not(.lay-b) .sb{position:absolute;top:calc(env(safe-area-inset-top) + 8px);left:56px;right:62px;padding:0}html.inapp:not(.lay-b) .sb{right:16px}
html:not(.lay-b) .sb svg{top:10px;color:var(--sub)}html:not(.lay-b) .sb input{height:40px;border:1px solid var(--line);text-overflow:ellipsis}
.lsw,.thm{display:flex;align-items:center;justify-content:center;gap:6px;margin:18px 0 0;color:var(--sub);font-size:12.5px;font-weight:600}.lsw button,.thm button{min-height:44px;padding:0 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--sub);font:inherit;letter-spacing:-.3px;cursor:pointer}html:not(.lay-b):not(.lay-c) .lsw [data-l=a],html.lay-b .lsw [data-l=b],html.lay-c .lsw [data-l=c],.thm [aria-pressed=true]{background:var(--btn);border-color:var(--btn);color:var(--btnt)}
.tb{position:fixed;z-index:8;right:calc(10px + env(safe-area-inset-right));bottom:calc(80px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:8px}main:has(>#inst:not([hidden]))+.tb{bottom:calc(128px + env(safe-area-inset-bottom))}.inapp .tb{bottom:calc(96px + env(safe-area-inset-bottom))}@media(min-width:680px){.tb{right:calc(50% - 336px)}}.tb button{display:flex;flex-direction:column;align-items:center;justify-content:center;width:44px;height:44px;padding:0;border:1px solid var(--line);border-radius:22px;background:color-mix(in srgb,var(--card) 86%,transparent);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);box-shadow:0 2px 8px rgba(20,22,27,.16);color:var(--ink);font:inherit;font-size:8.5px;font-weight:800;letter-spacing:.2px;line-height:1;cursor:pointer}.tb svg{width:16px;height:16px}
.thm{flex-wrap:wrap;gap:4px;margin:12px 0 0}.thm button{padding:0 9px}
.mk{flex:none;margin-right:5px;font-weight:800;color:var(--sub)}.mk.coupang{color:var(--cpt)}.mk.toss{color:var(--tst)}.mk.naver{color:var(--nvt)}
.tiles.t6{grid-template-columns:repeat(var(--n,6),minmax(0,1fr));gap:8px 2px;margin:12px 0 0}.t6 .tile{gap:4px;padding:0;background:none;box-shadow:none;border-radius:0;font-size:11px;letter-spacing:-.5px}.t6 .tile i{width:38px;height:38px;font-size:21px}
.sec>h2>span{display:flex;align-items:baseline;gap:6px;min-width:0}.sec>h2 .more{flex:none;color:var(--sub);font-size:13px;font-weight:700;text-decoration:none}
.tabs{display:flex;gap:6px;margin:10px -16px 0;padding:0 16px 2px;overflow-x:auto;scrollbar-width:none}.tabs::-webkit-scrollbar{display:none}
.tabs button,.mf button{flex:none;min-height:36px;padding:0 12px;border-radius:18px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:13px;font-weight:600;cursor:pointer}.tabs button[aria-selected=true],.mf button[aria-pressed=true]{background:var(--btn);border-color:var(--btn);color:var(--btnt)}
.rows{list-style:none;margin:8px 0 0;padding:0 12px;background:var(--card);border-radius:18px;box-shadow:0 1px 0 var(--line)}.r a{display:grid;grid-template-columns:52px minmax(0,1fr);align-items:center;gap:10px;min-height:68px;padding:8px 0;border-top:1px solid var(--line);text-decoration:none}.r:first-child a{border-top:0}
.r .im{width:52px;height:52px;border-radius:12px;font-size:26px}.rt{display:flex;flex-direction:column;gap:1px;min-width:0}.r .l3{font-size:10.5px;line-height:1.2;color:var(--sub)}.l1{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:14px;font-weight:600;letter-spacing:-.3px}
.l2{display:flex;align-items:baseline;gap:0 6px;overflow:hidden;white-space:nowrap;font-size:12px;color:var(--sub)}.l2 b{font-size:15.5px;font-weight:800;color:var(--ink);letter-spacing:-.5px}.l2 i{flex:none;font-style:normal;font-weight:700;color:var(--pkt)}.l2 small{overflow:hidden;text-overflow:ellipsis;font-size:12px}.tl{margin:6px 2px 0;font-size:11.5px}
.t10{list-style:none;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(5,auto);grid-auto-flow:column;gap:0 12px;margin:8px 0 0;padding:6px 12px;background:var(--card);border-radius:18px;box-shadow:0 1px 0 var(--line)}
.t10 a{display:flex;align-items:center;gap:6px;min-width:0;min-height:34px;text-decoration:none;font-size:13px;font-weight:600;letter-spacing:-.3px}.t10 span{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.t10 .n{flex:none;width:16px;text-align:center;font-weight:800;color:var(--sub)}.t10 .n.r{color:var(--acc)}.t10 .mk{margin:0;font-size:11.5px}
.more2{display:block;margin:8px 2px 0;text-align:right;color:var(--sub);font-size:13px;font-weight:700;text-decoration:none}
.hs{display:flex;gap:10px;margin:10px -16px 0;padding:0 16px 4px;overflow-x:auto;scroll-snap-type:x proximity;scrollbar-width:none}.hs::-webkit-scrollbar{display:none}.hs>.g,.hs>.hc{flex:0 0 150px;min-width:0;scroll-snap-align:start}.hs .g .im{height:96px;font-size:40px}#pick .hs>.g{flex-basis:132px}#pick .hs .g .im{height:88px}
.hc{display:flex;flex-direction:column;gap:6px}.hc .cd{color:var(--pkt);font-size:11.5px;font-weight:800;letter-spacing:-.3px}.hc>.g{flex:1}.evc{gap:4px;padding:12px;border-radius:20px;background:var(--pkbg);color:var(--ink);text-decoration:none}.evc .em{font-size:30px}.evc small{color:var(--sub);font-size:12px}
.ch{margin:22px 2px 0;font-size:17px;font-weight:800;letter-spacing:-.5px}.mt3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0 0}.mt{display:flex;flex-direction:column;justify-content:center;gap:1px;height:96px;padding:0 12px;border-radius:18px;text-decoration:none}.mt b{font-size:16px;font-weight:800;letter-spacing:-.4px}.mt small{font-size:11.5px;font-weight:600}.mt>i{font-style:normal;font-size:11.5px}
.nav a{position:relative}.nav b{position:absolute;top:4px;left:calc(50% + 6px);min-width:16px;height:16px;padding:0 4px;border-radius:8px;background:var(--accf);color:#fff;font-size:10px;line-height:16px;text-align:center}.nav b:empty{display:none}.ib .dot{position:absolute;top:6px;right:6px;width:8px;height:8px;border-radius:4px;background:var(--accf)}
.chgs{margin:10px 0 0;padding:12px 14px;border-radius:14px;background:var(--pkbg);font-size:14px;font-weight:700}.g .chg{align-self:flex-start;margin:6px 2px 0;padding:2px 7px;border-radius:7px;background:var(--accf);color:#fff;font-size:11.5px;font-weight:800}
.chgb>.btn2{margin-top:14px}.chgb ul{list-style:none;margin:6px 0 0;padding:0}.chgb li a{display:flex;align-items:center;justify-content:space-between;min-height:48px;margin:6px 0 0;padding:0 14px;border-radius:14px;background:var(--card);box-shadow:0 1px 0 var(--line);text-decoration:none;font-weight:700}.chgb li b{color:var(--acc)}
@media(max-width:359px){.t6 .tile{font-size:10.5px}.t6 .tile i{width:34px;height:34px;font-size:19px}.m{font-size:12.5px}html:not(.lay-b) .sb{left:52px;right:58px}html.inapp:not(.lay-b) .sb{right:12px}}
html.lay-c:not(.inapp) .hr .ib+.ib{display:grid;margin-left:0}html.lay-c .sb{right:108px}html.lay-c .sb input{border:2px solid var(--acc)}html.lay-c .sb svg{color:var(--acc)}@media(max-width:359px){html.lay-c .sb{right:104px}}html.lay-c .evb{margin-top:6px}html.lay-c .qk{margin-top:6px}html.lay-c .q{gap:2px}html.lay-c .q i{width:42px;height:42px;font-size:20px}html.lay-c .lb~.dis{margin-top:4px!important;line-height:1.35}html.lay-c #fire{margin-top:8px}html.lay-c #fire .tabs{margin-top:6px}html.lay-c #fire .rows{margin-top:4px}html.lay-c #fire .r a{grid-template-columns:48px minmax(0,1fr);min-height:64px;padding:6px 0}html.lay-c #fire .r .im{width:48px;height:48px;font-size:24px}  /* C 혼합형(10/25): 헤더 1줄(A — 로고·검색 빨강·🔔·♡) + B 배너 + 바로가기 1줄 + 🔥 조금 촘촘히 — 390×660 첫 화면 = 배너 + 아이콘 1줄 + 🔥 4줄(아래 메뉴 위) */
.deal .s{margin:2px 0 0;font-size:12.5px;color:var(--sub)}.deal h2 a{text-decoration:none}.hero .sv,.g .sv{color:var(--acc);font-size:14px;font-weight:700}
.evb{position:relative;display:block;margin:8px 0 0}.evs{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;border-radius:16px}.evs::-webkit-scrollbar{display:none}.evs .ev{flex:0 0 100%;height:84px;min-height:0;border-radius:16px}.evn{position:absolute;right:10px;bottom:8px;padding:0 7px;border-radius:9px;background:rgba(20,22,27,.65);color:#fff;font-size:11px;font-weight:700;line-height:18px}.evs .ev:focus-visible,.qr .q:focus-visible,.myr .mi:focus-visible{outline-offset:-3px}
.qk{margin:10px -16px 0}.qr{display:flex;gap:4px;overflow-x:auto;padding:0 16px;scrollbar-width:none}.qr::-webkit-scrollbar{display:none}.qr+.qr{margin-top:6px}#fire{margin-top:12px}#fire .tabs{margin-top:8px}#fire .rows{margin-top:6px}
.q{position:relative;flex:0 0 max(50px,calc((min(100vw,560px) - 40px)/6.5));display:flex;flex-direction:column;align-items:center;gap:3px;min-width:0;padding-top:4px;color:var(--ink);text-decoration:none;font-size:11.5px;font-weight:600;letter-spacing:-.5px;white-space:nowrap}
.q i{display:grid;place-items:center;width:46px;height:46px;border-radius:50%;background:var(--c,var(--card));box-shadow:inset 0 0 0 1px var(--line);font-style:normal;font-size:22px;line-height:1}.q.coupang i{background:var(--cpb)}.q.toss i{background:var(--tsb)}.q.naver i{background:var(--nvb)}.q.evt i{background:var(--pkbg)}
.qb{position:absolute;top:0;left:50%;transform:translateX(-50%);padding:0 5px;border-radius:8px;background:var(--accf);color:#fff;font-size:9.5px;font-weight:800;line-height:15px;white-space:nowrap}
.myr{display:flex;gap:12px;margin:10px -16px 0;padding:2px 16px 4px;overflow-x:auto;scrollbar-width:none}.myr::-webkit-scrollbar{display:none}.mi{position:relative;flex:0 0 52px;display:flex;flex-direction:column;align-items:center;gap:4px;min-width:0;text-decoration:none}.mi .im{width:46px;height:46px;border-radius:50%;font-size:22px}.me .im{border:2px solid var(--acc);background:var(--card);color:var(--acc);font-size:13px;font-weight:800}.mi small{max-width:58px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:11.5px;color:var(--sub)}.mi b{position:absolute;top:34px;left:50%;transform:translateX(-50%);padding:0 5px;border-radius:8px;background:var(--accf);color:#fff;font-size:9.5px;font-weight:800;line-height:15px;white-space:nowrap}.mi b.d{background:#15803D}
@media(prefers-color-scheme:dark){.im,.tile i,.q i{background:color-mix(in srgb,var(--c,var(--chip)) 32%,var(--card))}.ci{--ci:#C9CED8}.g .im .ci{--ci:#9aa0a6}.like{background:rgba(26,28,33,.8);color:#9AA0AC}}
.lw{display:inline-grid;place-items:center;flex:none;width:var(--s,20px);height:var(--s,20px);margin-right:5px;border-radius:50%;background:#fff!important;box-shadow:inset 0 0 0 1px rgba(0,0,0,.1);font-style:normal;vertical-align:-5px}.lw{font-size:calc(var(--s,20px)*.56);line-height:1}.lw img{width:64%;height:64%;object-fit:contain}.lw svg{width:44%;height:44%}.q i.lw{width:46px;height:46px;margin:0}.h .lw{--s:30px;margin-right:7px;vertical-align:middle}.mt b .lw{--s:24px;vertical-align:-6px}.mt b,.tabs button{display:inline-flex;align-items:center}.tabs button .lw,.mt b .lw{vertical-align:0}
.mlg{display:inline-grid;place-items:center;flex:none;width:18px;height:18px;border-radius:50%;background:#fff;color:var(--m);font-style:normal;font-size:9.5px;font-weight:900;letter-spacing:-.5px;overflow:hidden}.mlg img{width:12px;height:12px;object-fit:contain}
.pvs{flex:none;padding:0 6px;border-radius:6px;font-size:10.5px;font-weight:800;line-height:17px;white-space:nowrap}.pvs.end{background:#E5303F;color:#fff}.pvs.on{background:#DDF5C9;color:#2F6B0F}.pvs.soon{background:#14161B;color:#fff}.pvs.past{background:var(--chip);color:var(--sub)}
.pb{margin:10px 0 0}.pbt{display:flex;justify-content:space-between;align-items:baseline;margin:0 2px 8px}.pbt h2{margin:0;font-size:16px;font-weight:800}.pbt a{font-size:12.5px;font-weight:700;color:var(--sub);text-decoration:none}
.pbs{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;margin:0 -16px;padding:0 16px;scroll-padding:0 16px}.pbs::-webkit-scrollbar{display:none}
.pbi{position:relative;flex:0 0 250px;height:112px;box-sizing:border-box;display:flex;flex-direction:column;padding:11px 13px;border-radius:16px;background:var(--m);color:var(--mf);text-decoration:none;overflow:hidden;scroll-snap-align:start}
.pbi::after{content:"";position:absolute;right:-30px;top:-34px;width:104px;height:104px;border-radius:50%;border:16px solid currentColor;opacity:.12;pointer-events:none}
.pbh{display:flex;align-items:center;gap:5px;font-size:11.5px;font-weight:800;min-width:0}.pbh b:first-of-type{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pbw{margin-top:7px;font-size:25px;font-weight:900;line-height:1.05;letter-spacing:-.6px;white-space:nowrap}.pbn{margin-top:4px;font-size:13.5px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pbg{margin-top:2px;font-size:11.5px;font-weight:700;line-height:1.25;opacity:.92;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pb[data-st=nv]{margin-top:4px}.pb[data-st=nv] .pbr{position:relative;margin:0 -16px}.pb[data-st=nv] .pbs{gap:0;margin:0;padding:0;scroll-padding:0}.pb[data-st=nv] .pbi{flex:0 0 100%;height:190px;border-radius:0;padding:16px 18px 14px;scroll-snap-align:start;scroll-snap-stop:always}
.pnm{margin-top:12px;font-size:34px;font-weight:900;line-height:1.12;letter-spacing:-.8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pdt{margin-top:6px;font-size:15px;font-weight:700;opacity:.92;white-space:nowrap}
.pbe{margin-top:5px;font-size:13px;font-weight:700;opacity:.9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pb[data-st=nv] .pbp{right:18px;bottom:48px}.pb[data-st=nv] .pbx .pdt,.pb[data-st=nv] .pbx .pbe{max-width:calc(100% - 108px)}
.pbq{position:absolute;right:12px;bottom:12px;z-index:2;border:0;border-radius:999px;background:rgba(0,0,0,.45);color:#fff;font:inherit;font-size:12px;font-weight:700;line-height:1;padding:6px 11px;cursor:pointer}.pbq i{font-style:normal;margin-right:2px}.pbx .pbn{max-width:132px}.pbi .pvs.end{background:#fff;color:#E5303F}
.pgb::after{border-color:#fff;opacity:.45}.pgb .mlg{background:#16130A;font-size:10px}.pgb .pbn{margin-top:8px;font-size:28px;font-weight:900;line-height:1.05;letter-spacing:-1.2px}.pgb .pbg{margin-top:5px;font-size:13px;font-weight:800;color:#5A4A00;opacity:1}.pnv::after{opacity:.18}.pnv .mlg{border-radius:5px}.mlg svg{width:11px;height:11px}.pbi.pnv .pvs{background:rgba(255,255,255,.22);color:#fff}
.pbp{position:absolute;right:12px;bottom:11px;display:flex;flex-direction:row-reverse}.pbp img{width:38px;height:38px;margin-left:-10px;border-radius:50%;border:2px solid var(--m);background:#fff;object-fit:contain}
.pbd{display:flex;justify-content:center;gap:5px;margin-top:8px}.pbd i{width:6px;height:6px;border-radius:3px;background:var(--line);transition:width .2s}.pbd i.on{width:14px;background:var(--ink)}
.pcal{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:12px -16px 0;padding:0 16px}.pcal::-webkit-scrollbar{display:none}
.pcd{flex:none;display:flex;flex-direction:column;gap:1px;min-width:78px;max-width:128px;padding:7px 10px;border-radius:12px;background:var(--card);box-shadow:inset 0 0 0 1px var(--line);color:var(--ink);text-decoration:none}
.pcd b{font-size:12.5px;font-weight:800;white-space:nowrap}.pcd span{font-size:11px;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pcd i{font-style:normal;font-size:10.5px;font-weight:800;color:var(--acc)}
.pcd.k{background:#14161B;box-shadow:none;color:#fff}.pcd.k span{color:#C9CED8}.pcd.k i{color:#FF8A8F}
.pf{display:flex;gap:6px;margin:12px 0 10px}.pf button{font:inherit;font-size:12.5px;font-weight:700;padding:6px 12px;border-radius:16px;border:0;box-shadow:inset 0 0 0 1px var(--line);background:var(--card);color:var(--ink);cursor:pointer}.pf button[aria-pressed=true]{background:var(--btn);color:var(--btnt);box-shadow:none}
.pv{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;min-height:110px;box-sizing:border-box;margin:0 0 8px;padding:11px 12px;border-radius:16px;background:var(--mb,color-mix(in srgb,var(--m) 7%,var(--card)))}
.pvh{display:flex;align-items:center;gap:5px;min-width:0}.pvm{font-size:11.5px;font-weight:800;color:var(--mt);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pvn{margin:5px 0 0;font-size:15.5px;font-weight:800;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pvi{margin:2px 0 0;font-size:11.5px;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pvc{display:inline-block;margin-top:6px;font-size:11.5px;font-weight:800;color:var(--mt);text-decoration:none}.pvr{display:flex;gap:5px}
.pvp{display:flex;flex-direction:column;align-items:center;gap:2px;width:48px}.pvp>span{display:grid;place-items:center;width:48px;height:48px;border-radius:10px;background:#fff;overflow:hidden}.pvp img{width:44px;height:44px;object-fit:contain}.pvp small{font-size:10px;font-weight:700;color:var(--ink);white-space:nowrap}
.pvd{min-width:84px;padding:8px 10px;border-radius:12px;background:#fff;text-align:center}.pvd b{display:block;font-size:17px;font-weight:800;color:var(--mt);white-space:nowrap}.pvd small{display:block;margin-top:2px;font-size:10px;color:#6B7180;white-space:nowrap}
.pvx summary{padding:8px 2px;font-size:13px;color:var(--sub);cursor:pointer}.pvx .pv{opacity:.72}.pvnote{margin-top:14px}
@media(prefers-color-scheme:dark){.pv{background:color-mix(in srgb,var(--m) 14%,var(--card))}.pvm,.pvc,.pvd b{color:color-mix(in srgb,var(--m) 62%,#fff)}.pvd{background:var(--chip)}.pvd small{color:var(--sub)}.pcd.k{background:#ECEEF2;color:#14161B}.pcd.k span{color:#4B5260}.pcd.k i{color:#C2202C}}"""
MASK = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.75' stroke-linecap='round' stroke-linejoin='round'>%s</svg>"
CSS += "".join('.ci%s{--m:url("data:image/svg+xml,%s")}' % ("-" + k if k else ",.ci-x", urllib.parse.quote(MASK % v.replace('"', "'"), safe="")) for k, v in sorted(CAT_ICON.items(), key=lambda kv: kv[0] != ""))  # 모르는 .ci-키(옛 검색 색인 이모지 등) = 쇼핑백(회색 네모 X)  # 품목 선 아이콘 = s.css 마스크 1번(쪽마다 SVG X — 홈 크기)
CSS += ".cin{margin:10px 2px 4px;font-size:14px;line-height:1.65}.cin p{margin:0 0 6px}.deal ul.tips{margin:0;padding-left:20px;font-size:14.5px;line-height:1.6}.lk li a{gap:10px}.lk li span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}.lk li b{flex:none;font-size:13px;font-weight:700}.tw.tt td:nth-child(2){white-space:normal;min-width:118px}.tw.tt td:nth-child(3){white-space:nowrap}.tw.tt small{display:block;margin-top:2px;color:var(--sub);font-size:11.5px}"  # TT-2 칸 소개·고르는 기준·같은 칸 다른 딜
CSS = theme_css(CSS)
CV = "?v=" + hashlib.md5(CSS.encode()).hexdigest()[:8]  # /s.css 주소에 내용 해시 — CSS 바뀐 배포만 새로 받음(서비스워커 = .css 캐시 먼저)
FONT_HEAD = '<link rel="preload" href="/fonts/hdpsans-v1.woff2" as="font" type="font/woff2" crossorigin>'  # 10/24 개편 글꼴 = Pretendard 줄인 판 'HDP Sans'(docs/fonts, OFL.txt — 이름은 OFL 예약 이름 규칙대로 바꿈) 1개 파일(317KB, 굵기 400~800) — 바꾸면 v2로(서비스워커 글꼴 캐시는 이름이 안 바뀌면 그대로 씀)

def to_html(text, entities):
    """텔레그램 text + text_link 엔티티(UTF-16 오프셋) -> HTML."""
    u, out, pos = text.encode("utf-16-le"), [], 0
    for e in sorted((e for e in entities or [] if e.get("type") == "text_link"), key=lambda e: e["offset"]):
        s, n = e["offset"] * 2, (e["offset"] + e["length"]) * 2
        out.append(html.escape(u[pos:s].decode("utf-16-le")))
        out.append(f'<a href="{html.escape(e["url"])}" rel="nofollow {"sponsored " if aff(e["url"]) else ""}noopener" target="_blank">'
                   f'{html.escape(u[s:n].decode("utf-16-le"))}</a>')
        pos = n
    out.append(html.escape(u[pos:].decode("utf-16-le")))
    return "".join(out).replace("\n", "<br>")


NOTE_STARTS = ("이 포스팅은", "이 콘텐츠는", "[광고]")  # 대가성 문구 줄 시작(쿠팡·링크프라이스·네이버 = 이 포스팅은, 토스 = 이 콘텐츠는)
MALL_HEAD = re.compile(r"(💙 토스(?: 특가)?|🚀 쿠팡(?: 로켓)?|📦 쿠팡)(?: · [^\n]*)? ([🔥🛒👍])$")  # 👍 = 꾸준템(10/22 20:0x 진우) · 10/22 진우 '토스·쿠팡 한눈에': 몰별 개별 글 머리 줄 -> 다음 줄 상품명, 그다음 줄 가격  # 10/24 17:5x 진우: 토스 꾸준템(👍, 특가 아님) = '💙 토스 · 꾸준히 팔리는 상품 👍'(특가 글은 '💙 토스 특가 · …' 그대로)
MALL_TAG = {"💙 토스 특가": "토스", "💙 토스": "토스", "🚀 쿠팡 로켓": "쿠팡", "🚀 쿠팡": "쿠팡", "📦 쿠팡": "쿠팡"}  # 로켓 근거 없는 쿠팡 딜 = '📦 쿠팡'(10/22 진우 '사실 아닌 표기 X' · 10/23 🚀 -> 📦, 그 전 글 '🚀 쿠팡'도 읽음)


def mall_title(lines, i):
    """lines[i]가 몰별 머리 줄이면 '[몰] 상품명 (가격)'(예전 제목 모양 — 사이트·카드·리스트가 그대로 읽게), 아니면 None.
    가격 = 셋째 줄 금액(' → 1개 …'·' (60%↓)' 앞) + 나머지 ' · ' 조각(쿠폰가·회원가 등, ⭐ 평점 X) + 배송 조각(' · 무료' -> '/무료', 카드 배송 칸) = 예전 제목 가격 그대로."""
    m = MALL_HEAD.fullmatch(lines[i])
    if not m or len(lines) < i + 3 or not lines[i + 1].strip():
        return None
    seg = [s.strip() for s in lines[i + 2].split(" · ")]
    ship = next((s for s in seg[1:] if re.search(r"무료|무배|배송", s) and not s.startswith("⭐")), "")
    price = " · ".join([re.split(r" → | \(\d+%↓\)| \(\d{1,2}/\d{1,2} \d{1,2}시 확인\)", seg[0])[0].strip()] + [s for s in seg[1:] if s and s != ship and not s.startswith("⭐") and not re.match(r"(?:한 달|리뷰) ", s)]) + (f"/{ship}" if ship else "")
    return f"[{MALL_TAG[m[1]]}] {lines[i + 1].strip()}" + (f" ({price})" if price else "")


def steady_st(text):
    """👍 꾸준템 가격 줄의 '한 달 N명+ 구매 · 리뷰 N' — 제목(mall_title)엔 안 넣으니 딜 페이지·설명에 따로(10/22 리뷰)."""
    m = re.search(r"^(?:🚀|📦) 쿠팡[^\n]* 👍\n[^\n]*\n([^\n]*)", text, re.M)
    return " · ".join(s.strip() for s in m[1].split(" · ") if re.match(r"(?:한 달|리뷰) ", s.strip())) if m else ""


def split_title(text):
    """(제목, 제목 아래 본문, 잘라낸 UTF-16 길이). 본문에 제목이 한 번 더 나오지 않게 제목 줄까지 잘라냄.
    몰별 글(💙 토스 특가 · … / 🚀 쿠팡 로켓 · …)은 머리·상품명·가격 세 줄 = 제목 '[몰] 상품명 (가격)'."""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        t = re.sub(r"^[^\w가-ퟣ\[]+", "", line).strip()  # 앞 이모지 제거
        if t and not t.startswith(NOTE_STARTS):  # 대가성 문구 줄(쿠팡·토스·기타 제휴)은 제목이 아님
            mt = mall_title(lines, i)
            t, i = (mt, i + 2) if mt else (t, i)
            rest = "\n".join(lines[i + 1:]).lstrip("\n")
            return t, rest, (len(text.encode("utf-16-le")) - len(rest.encode("utf-16-le"))) // 2
    return TITLE, text, 0


def title_of(text):
    return split_title(text)[0]


MY = '<section class="sec" id="my" aria-labelledby="myh" hidden><h2 id="myh"><span>♡ 내가 찜·본 딜</span></h2><div class="myr" id="myr"></div></section>'  # 홈 🔥 아래(포털형 2차 ④) — 비면 숨김, MY_JS가 채움
MY_JS = """<script>(function(){var r=document.getElementById('myr'),A=[];try{A=(JSON.parse(localStorage.getItem('likes'))||[]).concat(JSON.parse(localStorage.getItem('seen'))||[])}catch(e){}if(!r||!A.length)return;
function draw(j){var C=j&&j.items||{},a=j&&j.a||{},u={},o=[],t=document.createElement('template');A.forEach(function(x){var k=x&&(a[x.i]||x.i),c=k&&C[k],b=!c?'':c.k.indexOf('deadline')>=0?'⏰ 오늘':c.k.indexOf('drop')>=0?'▼'+c.p+'%':c.k.indexOf('rehot')>=0?'🔁':'',m,e,s;if(!k||u[k])return;
t.innerHTML=x.h||x.im||'';m=t.content.querySelector('.im');if(!m)return;u[k]=1;[].forEach.call(m.querySelectorAll('.bdg'),function(z){z.remove()});
e=document.createElement('a');e.className='mi';e.href='/p/'+k+'.html';e.setAttribute('data-gc','my/'+(b?'chg':'p'));e.appendChild(m);if(b){s=document.createElement('b');s.textContent=b;if(b[0]==='▼')s.className='d';e.appendChild(s)}
s=document.createElement('small');s.textContent=x.n||(t.content.querySelector('h3')||{}).textContent||'';e.appendChild(s);o.push([b?0:1,o.length,e])});
o.sort(function(p,q){return p[0]-q[0]||p[1]-q[1]});r.innerHTML='<a class="mi me" href="/saved/" data-gc="my/saved"><span class="im">MY</span><small>찜 전체</small></a>';o.slice(0,12).forEach(function(x){r.appendChild(x[2])});if(!r.parentNode.dataset.sh)r.parentNode.hidden=!o.length}
draw();window.hdpMy=draw})()</script>"""  # ♡ 내가 찜·본 딜: likes(카드 HTML)·seen(딜 쪽 썸네일) — 바뀐 것(⏰ 오늘·▼N%·🔁, changes.json은 DOT_JS가 받아 hdpMy(j)) 먼저, 12개 · 저장소 막힘·비었음 = 숨김
SEEN_JS = """<script>(function(){try{var d=document.querySelector('.deal'),i=(location.pathname.match(/(\\d+)(?:\\.html)?$/)||[])[1],S;if(!d||!i)return;S=JSON.parse(localStorage.getItem('seen'))||[];
localStorage.setItem('seen',JSON.stringify([{i:i,n:d.querySelector('.dn').textContent,im:d.querySelector('.im').outerHTML}].concat(S.filter(function(x){return x&&x.i!==i})).slice(0,20)))}catch(e){}})()</script>"""  # 딜 쪽 본 기록(최근 20개 — 홈 ♡ 내가 찜·본 딜)


def page(title, body, desc="", canonical="", note="", top="", head="", cur="", og="", noindex=False, kind="website", lead="", dis="", ogt=""):
    """모든 쪽 틀(10/24 진우 개편 A → 포털형 2차 N+스토어): 헤더 = 로고 + 핫딜픽 + 🔔 + ♡(위로 밀리면 사라짐) / 검색칸(빨강 2px — 위에 붙어 있음) + lead(홈 = 기획전 넘김 배너·둥근 바로가기 2줄) + 대가성 문구(dis = 홈 짧은 문구) + 본문 + 아래 메뉴 5개(🔔 = 찜 변경 빨간 점 — 선 아이콘 그대로)."""
    t, d = html.escape(title), html.escape(desc[:150])
    wh = (m := re.search(r"/thumbnails/remote/(\d+)x(\d+)", og)) and m.groups() if og else (1200, 630)  # og 크기: 기본 그림 1200×630 · 상품 사진 = 쿠팡 썸네일 주소에 적힌 크기(657x657 등 — 정사각) · 크기 안 적힌 사진(파트너스 image1 등) = 안 넣음(카톡·페북이 그림을 받아 읽음)
    nav = '<nav class="nav" aria-label="메뉴">' + "".join(f'<a href="{u}"' + (' aria-label="찜한 딜 보기"' if k == "saved" else "") + (' aria-current="page"' if k == cur else "") + f">{svg(k)}{n}"
                                                       + ('<b id="lc"></b>' if k == "saved" else "") + "</a>" for k, n, u in NAV) + "</nav>"
    return cp_swap(f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{t}</title><meta name="description" content="{d}">{'<meta name="robots" content="noindex,follow">' if noindex else ''}
{"".join(f'<meta name="naver-site-verification" content="{v}">' for v in NAVER_VERIFY)}{f'<meta name="google-site-verification" content="{html.escape(GOOGLE_VERIFY)}">' if GOOGLE_VERIFY else ""}
<meta property="og:site_name" content="{TITLE}"><meta property="og:title" content="{html.escape(ogt) if ogt else t}"><meta property="og:description" content="{d}"><meta property="og:type" content="{kind}"><meta property="og:locale" content="ko_KR"><meta property="og:image" content="{html.escape(og or OG_IMG)}">{f'<meta property="og:image:width" content="{wh[0]}"><meta property="og:image:height" content="{wh[1]}">' if wh else ''}<meta name="twitter:card" content="summary_large_image">
{f'<meta property="og:url" content="{canonical}"><link rel="canonical" href="{canonical}">' if canonical else ''}<link rel="alternate" type="application/rss+xml" title="{TITLE}" href="{BASE}rss.xml">{PWA_HEAD}{THEME_JS}<link rel="stylesheet" href="/s.css{CV}">{FONT_HEAD}{INAPP_JS}{LAYOUT_JS}{gc_tag()}{head}</head><body><main>
<header class="hd"><div class="hr"><a class="lg" href="{BASE}" aria-label="{TITLE} 홈"><img class="logo" src="/icons/logo-64.png{IV}" width="32" height="32" alt="" aria-hidden="true">{"<b>" + TITLE + "</b>" if "<h1" in body else "<h1>" + TITLE + "</h1>"}</a><a class="ib" href="{BASE}alarm/" aria-label="알림 받기" data-gc="hd/alarm">{svg("alarm")}<i class="dot" id="adot" role="img" aria-label="찜한 딜 바뀜" hidden></i></a><a class="ib" href="{BASE}saved/" aria-label="찜 목록 열기" data-gc="hd/saved">{svg("saved")}</a></div><form class="sb" role="search" action="{BASE}">{svg("search")}<input id="q" name="q" type="search" placeholder="상품명 또는 브랜드 — 휴지, 라면, 가습기" aria-label="딜 검색" autocomplete="off" enterkeyhint="search"></form>{nav}</header>
{top}{lead}<p class="dis"{' style="font-size:10.5px;margin-top:6px"' if dis == HOME_DIS else ""}>{html.escape(note) + "<br>" if note else ""}{dis or DISCLOSURE}</p>{body}
<footer>딜 정보는 게시 시점 기준이며 가격·재고는 변동될 수 있어요.<br><a href="{BLOG}">네이버 블로그</a> · <a href="{INSTA}">인스타그램</a> · <a href="{THREADS}">Threads</a> · <a href="{CHANNEL}">텔레그램</a> · <a href="{BASE}privacy/">개인정보처리방침</a>{THM}</footer></main>{TB}{LIKE_JS}{SEARCH_JS}{END_JS}{DOT_JS}</body></html>""", SITE_SUB)  # GGG 사이트 쿠팡 링크 = site 채널 링크


SEARCH_JS = """<script>(function(){var q=document.getElementById('q');if(!q)return;var D=null,G=null,sg=null,sr=null,tm=0,M=document.querySelector('main'),H='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>';
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function card(x){return "<article class='g'><div class='im"+(x.g?" sk":"")+"' style='--c:"+esc(x.c)+"'><i class='ci ci-"+esc(x.m||'x')+"' aria-hidden='true'></i>"+(x.g?"<img src='"+esc(x.g)+"' alt='"+esc(x.n)+"' loading='lazy' referrerpolicy='no-referrer' onload='this.parentNode.classList.add(\\"ld\\")' onerror='this.parentNode.classList.remove(\\"sk\\");this.remove()'>":"")+"</div><div class='cr2'><span class='mc'>"+esc(x.s)+"</span>"+(x.b||"")+"<button class='like' type='button' data-i='"+x.i+"' aria-pressed='false' aria-label='"+esc(x.n)+" 찜'>"+H+"</button></div><h3><a href='/p/"+x.i+".html'>"+esc(x.n)+"</a></h3>"+(x.p?"<div class='pr'>"+esc(x.p)+"</div>":"")+(x.e?"<div class='ex'>"+esc(x.e)+"</div>":"")+(x.u?"<div class='u'>"+esc(x.u)+"</div>":"")+"</article>"}
function hide(on){[].forEach.call(M.children,function(e){if(/^(HEADER|FOOTER|SCRIPT)$/.test(e.tagName)||e.id==='sr'||e.className==='dis')return;if(on){if(!e.hidden){e.hidden=true;e.dataset.sh=1}}else if(e.dataset.sh){e.hidden=false;delete e.dataset.sh}})}
function go(v){return /가격\\s*내림|내려간|^내림$/.test(v)?'/c/drop/':/마감/.test(v)?'/c/today/':''}
function chips(){return G&&G.length?"<div class='sg' role='group' aria-label='추천 검색어'><b>추천 검색어</b><div>"+G.map(function(w){return "<button type='button' class='sgc' data-gc='suggest/"+esc(w)+"'>"+esc(w)+"</button>"}).join('')+"</div></div>":''}
function sug(on){if(!on||q.value.trim()){if(sg)sg.hidden=true;return}if(!G){fetch('/suggest.json').then(function(r){return r.json()}).then(function(j){G=Array.isArray(j)?j.slice(0,8):[];sug(document.activeElement===q)}).catch(function(){G=[]});return}if(!G.length)return;if(!sg){sg=document.createElement('div');sg.id='sg';q.form.insertAdjacentElement('afterend',sg);sg.addEventListener('pointerdown',function(e){e.preventDefault()})}sg.innerHTML=chips();sg.hidden=false}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.sgc');if(!b)return;q.value=b.textContent;run();q.blur()});q.addEventListener('focus',function(){sug(true)});q.addEventListener('blur',function(){sug(false)});
function run(){var v=q.value.trim().toLowerCase();sug(document.activeElement===q);if(!v){if(sr){sr.remove();sr=null}hide(false);return}
if(!D){fetch('/search.json').then(function(r){return r.json()}).then(function(j){D=j;run()}).catch(function(){});return}
var w=v.split(/\\s+/),r=D.filter(function(x){return w.every(function(k){return x.k.indexOf(k)>=0})});
if(!sr){sr=document.createElement('section');sr.id='sr';sr.className='sec';M.querySelector('.dis').insertAdjacentElement('afterend',sr);scrollTo(0,0)}hide(true);
var g=go(v);sr.innerHTML="<h2>검색 결과</h2>"+(g?"<a class='btn2' href='"+g+"'>"+(g==='/c/drop/'?'📉 가격 내려간 상품 보기 →':'⏰ 오늘 마감 보기 →')+"</a>":'')+"<p id='qn' class='t' role='status'>"+(r.length?r.length+'개 찾았어요':'찾는 딜이 없어요 · 다른 말로 찾아보세요')+"</p>"+(r.slice(0,60).some(function(x){return x.s==='토스'})?"<p class='t'>토스 가격 = 올린 날 가격 · 지금 가격은 링크에서 확인</p>":'')+(r.length?"<div class='cards'>"+r.slice(0,60).map(card).join('')+"</div>":chips());if(window.hdpLike)hdpLike()}
q.addEventListener('input',function(){clearTimeout(tm);tm=setTimeout(run,120)});q.form.addEventListener('submit',function(e){e.preventDefault();q.blur();var g=go(q.value.trim().toLowerCase());if(g)return location.assign(g);run()});
var nv=document.querySelector('.nav a[href$="#q"]');if(nv)nv.addEventListener('click',function(e){e.preventDefault();q.focus()});var u=new URLSearchParams(location.search).get('q');if(u){q.value=u;run()}})()</script>"""  # 10/24 개편: 홈이 TOP 4만 담아서 검색은 사이트 색인(search.json, 진열 상품 전부 — 처음 입력 때 1번 받음) — 🔥 먼저(목록 순서 그대로)·같은 상품 1번, 결과는 그 쪽 본문 자리에(지우면 그대로) · 아래 메뉴 '검색' = 새 쪽 X, 머리글 검색칸 초점(10/30)


ALIAS = lambda name: " ".join(w for r, w in ((r"화장지|두루마리|키친타[월올]|각티슈|미용티슈", "휴지"), (r"세제|섬유유연제", "빨래"), (r"햇반|즉석밥", "밥")) if re.search(r, name))  # 검색 다른 말(검색칸 예시 '휴지' = 상품 이름은 화장지)


PWA_BG, PWA_DARK = "#F6F7F9", "#0F1013"  # 사이트 바탕(CSS body·다크) = 앱 실행 화면·상단 줄 색
OG_IMG = BASE + "og-v4.png"  # 사이트 기본 공유 그림(10/29 진우 'A로 해 보자' — 고양이+리트리버, 1200×630) · 새 이름 = 카톡이 옛 og.png를 캐시해서(그림 바꾸면 이름도 바꿈) · cards.og_image는 og.png만 만듦(이 파일 안 건드림)
IV, SV = "?v=5", "?v=1"  # 앱 아이콘(IV)·바로가기 아이콘(SV, sc-*) 그림 바꾸면 올림(cards.app_icons) -> 주소가 바뀌어 폰·크롬·서비스워커가 새 파일로 받음 · 2 = 10/23 'A 레드' · 3 = 10/29 새 로고(삼색 고양이 '딜') · 4 = 11/19 앱 아이콘 띠 정리(빨강 한 색 + 고양이만) · 5 = 11/19 밤 고양이 크기 그대로(logo_sq) · maskable 0.76
MANIFEST = {"id": "/", "name": "핫딜픽 — 매일 살 만한 핫딜", "short_name": "핫딜픽", "description": "매일 살 만한 핫딜만 골라드려요", "lang": "ko", "dir": "ltr",  # 10/23 진우 '웹앱으로'(앱스토어 X)
            "start_url": "/?src=app", "scope": "/", "display": "standalone", "background_color": PWA_BG, "theme_color": PWA_BG, "categories": ["shopping"],
            "icons": [{"src": f"/icons/icon-192.png{IV}", "sizes": "192x192", "type": "image/png", "purpose": "any"}, {"src": f"/icons/icon-512.png{IV}", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                      {"src": f"/icons/icon-512-maskable.png{IV}", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
            "shortcuts": [{"name": n, "short_name": n[2:], "url": f"/#{k}", "icons": [{"src": f"/icons/sc-{k}-96.png{SV}", "sizes": "96x96", "type": "image/png", "purpose": "any"},
                                                                             {"src": f"/icons/sc-{k}.png{SV}", "sizes": "192x192", "type": "image/png", "purpose": "any"}]}
                          for n, k in (("🔥 지금 특가", "fire"), ("⏳ 특가 대기", "wait"), ("🧻 생필품", "life"))]}  # 바로가기 아이콘 = cards.SC_ICONS(10/24 진우 'V1 파스텔 이모지')
PWA_HEAD = (f'<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/favicon.ico{IV}" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="/icons/favicon-32.png{IV}">'
            f'<link rel="icon" type="image/png" sizes="16x16" href="/icons/favicon-16.png{IV}"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png{IV}">'
            f'<meta name="theme-color" content="{PWA_BG}" media="(prefers-color-scheme: light)"><meta name="theme-color" content="{PWA_DARK}" media="(prefers-color-scheme: dark)">'
            '<meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="핫딜픽">'
            '<meta name="apple-mobile-web-app-status-bar-style" content="default">'
            "<script>if('serviceWorker'in navigator)addEventListener('load',function(){if(!document.documentElement.classList.contains('inapp'))navigator.serviceWorker.register('/sw.js').catch(function(){})})</script>")  # 앱 안 브라우저는 설치 X -> 미리 받기(약 150KB)도 X
SW_JS = r"""var V='hdp-%s',F='hdp-font-1',PRE=['/','/s.css{CV}','/icons/icon-192.png{IV}','/icons/icon-512.png{IV}','/icons/apple-touch-icon.png{IV}','/favicon.ico{IV}'];
self.addEventListener('install',function(e){e.waitUntil(caches.open(V).then(function(c){return c.addAll(PRE)}).then(function(){return self.skipWaiting()}))});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(ks){return Promise.all(ks.filter(function(k){return k!==V&&k!==F}).map(function(k){return caches.delete(k)}))}).then(function(){return self.clients.claim()}))});
self.addEventListener('fetch',function(e){var r=e.request,u=new URL(r.url);
if(r.method!=='GET'||u.origin!==location.origin)return;
if(/^\/icons\/|^\/favicon\.ico$|\.(css|woff2?|otf|ttf)$/.test(u.pathname)){e.respondWith(caches.match(r).then(function(c){return c||fetch(r).then(function(res){if(res.ok){var x=res.clone();caches.open(/\.woff2?$/.test(u.pathname)?F:V).then(function(k){k.put(r,x)})}return res})}));return}
e.respondWith(fetch(r).then(function(res){if(res.ok&&r.mode==='navigate'){var x=res.clone();caches.open(V).then(function(k){k.put(r,x)})}return res}).catch(function(){return caches.match(r).then(function(c){return c||(r.mode==='navigate'?caches.match('/'):Response.error())})}))});
""".replace("{IV}", IV).replace("{CV}", CV)  # 웹앱 서비스워커(최소): 같은 출처 GET만 — 쿠팡·토스·네이버·제휴 리다이렉트·GoatCounter는 안 건드림 · 아이콘·폰트·CSS = 캐시 먼저 · HTML·딜 데이터 = 네트워크 먼저(옛 가격 X, 오프라인일 때만 저장해 둔 쪽) · V = 배포(홈 내용)마다 바뀜 -> 옛 캐시 지움
INSTALL = ('<div class="inst" id="inst" hidden><span id="instt"></span><button type="button" id="instb">📲 앱으로 설치</button><button type="button" id="instx" aria-label="닫기">✕</button></div>'
           "<script>(function(){var b=document.getElementById('inst'),t=document.getElementById('instt'),ok=document.getElementById('instb'),ev=null,ua=navigator.userAgent,ios=/iPhone|iPad|iPod/.test(ua)||/Macintosh/.test(ua)&&navigator.maxTouchPoints>1;"
           "if(matchMedia('(display-mode: standalone)').matches||navigator.standalone)return;try{if(Date.now()-(+localStorage.getItem('instx')||0)<6048e5)return}catch(e){}"
           "var v=0;try{if(!sessionStorage.getItem('hv')){sessionStorage.setItem('hv','1');localStorage.setItem('hv',(+localStorage.getItem('hv')||0)+1)}v=+localStorage.getItem('hv')||0}catch(e){}if(v<2)return;"  # 10/24 Cowork: 첫 방문엔 X, 두 번째 방문부터 아래쪽 얇은 띠
           "function show(m,btn){t.innerHTML=m;ok.hidden=!btn;if(!scrollY&&location.pathname=='/')return addEventListener('scroll',function(){show(m,btn)},{once:true});b.hidden=false}"  # 홈 첫 화면(🔥 2줄↑ — 390×660)은 안 가림 -> 처음 밀 때 띠(2차 리뷰)
           "document.getElementById('instx').onclick=function(){b.hidden=true;try{localStorage.setItem('instx',Date.now())}catch(e){}};"
           "if(document.documentElement.classList.contains('inapp')||/Telegram|; wv\\)/.test(ua)||ios&&!/Safari\\//.test(ua))return show('📲 크롬·사파리에서 열면 앱으로 설치할 수 있어요',0);"
           "if(ios)return show('📲 앱으로 설치: <b>공유</b>(⬆︎ · 안 보이면 <b>···</b> 안)<br>→ <b>홈 화면에 추가</b>',0);"
           "addEventListener('beforeinstallprompt',function(e){e.preventDefault();ev=e;show('홈 화면에서 바로 열기',1)});"
           "ok.onclick=function(){if(!ev)return;ev.prompt();ev.userChoice.then(function(){ev=null;b.hidden=true})};addEventListener('appinstalled',function(){b.hidden=true;show=function(){}})})()</script>")  # 홈 맨 위 작게: 안드로이드 크롬 = 바로 설치, 아이폰·아이패드 = 2줄 안내(공유 위치는 브라우저마다 달라 안 씀), 앱 안 브라우저(.inapp·텔레그램·안드로이드 WebView·사파리 아닌 iOS 앱) = 브라우저 안내만, 설치됨 = 숨김, 닫으면 7일 X
LAYOUT_JS = "<script>(function(){var l;try{l=localStorage.getItem('hp_layout');if(!/^[abc]$/.test(l)){l='abc'.charAt(Math.floor(Math.random()*3));localStorage.setItem('hp_layout',l);localStorage.setItem('hp_lc','3')}}catch(e){l='a'}document.documentElement.classList.add('lay-'+l)})();addEventListener('pageshow',function(e){if(e.persisted)try{var l=localStorage.getItem('hp_layout'),d=document.documentElement;if(/^[abc]$/.test(l)){d.classList.remove('lay-a','lay-b','lay-c');d.classList.add('lay-'+l)}}catch(x){}})</script>"  # 홈 윗부분 A 목록형(1차)·B 아이콘형(2차)·C 혼합형(10/25 진우 '둘의 장점을 합친 화면' = B 헤더·배너 + 바로가기 1줄 + A 🔥) — 첫 방문 무작위 1/3(이미 고른·배정된 A·B는 그대로), 저장소 막힘 = A(10/24 Cowork·진우 '고객이 선택')
LSW = '<div class="lsw" role="group" aria-label="화면 고르기">화면:' + "".join(f'<button type="button" data-l="{l}" data-gc="layout/switch/{l.upper()}" aria-pressed="false">{n}</button>' for l, n in (("a", "목록형"), ("b", "아이콘형"), ("c", "혼합형"))) + "</div>"
LSW_JS = """<script>(function(){var B=document.querySelectorAll('.lsw button');function cur(){var c=document.documentElement.classList;return c.contains('lay-b')?'b':c.contains('lay-c')?'c':'a'}
function sync(){[].forEach.call(B,function(b){b.setAttribute('aria-pressed',b.dataset.l===cur())})}sync();addEventListener('pageshow',sync);
[].forEach.call(B,function(b){b.addEventListener('click',function(e){var d=document.documentElement,n=b.dataset.l;if(n===cur())return e.stopPropagation();d.classList.remove('lay-a','lay-b','lay-c');d.classList.add('lay-'+n);try{localStorage.setItem('hp_layout',n)}catch(e){}sync();
if(document.querySelector('main > .la'))scrollTo(0,0)})})})()</script>"""  # 화면: 목록형 · 아이콘형 · 혼합형(지금 화면 = 눌림) — 고르면 기억(막히면 이 쪽에서만) · 홈 = 윗부분이 바뀌니 맨 위로 · GoatCounter layout/switch/A·B·C
TB = ('<div class="tb" hidden><button type="button" data-gc="nav/top" aria-label="맨 위로"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M6 14l6-6 6 6"/></svg>TOP</button>'
      '<button type="button" data-gc="nav/end" aria-label="맨 아래로"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M6 10l6 6 6-6"/></svg>END</button></div>'
      "<script>(function(){var b=document.querySelector('.tb'),u=b.children[0],d=b.children[1],R=matchMedia('(prefers-reduced-motion: reduce)'),E=document.documentElement;"
      "function f(){var y=scrollY,h=innerHeight,i=document.getElementById('inst'),t;b.hidden=y<h;d.style.visibility=y+h>E.scrollHeight-160?'hidden':'';b.style.bottom='';"
      "if(!b.hidden&&i&&!i.hidden&&(t=i.getBoundingClientRect().top)<b.getBoundingClientRect().bottom+8)b.style.bottom=(h-t+8)+'px'}"  # 설치 띠가 글자 크기 등으로 높아도 그 위로(10/25 리뷰)
      "addEventListener('scroll',f,{passive:true});addEventListener('resize',f);f();"
      "function go(t){scrollTo({top:t,behavior:R.matches?'auto':'smooth'})}u.onclick=function(){go(0);var l=document.querySelector('.lg');if(l)l.focus({preventScroll:true})};d.onclick=function(){go(E.scrollHeight);u.focus({preventScroll:true})}})()</script>")  # TOP/END(10/25 진우 '맨 위로 올라가는 버튼 — 있으면 의외로 좋더라'): 모든 쪽 오른쪽 아래(아래 메뉴·설치 띠 위 · 앱 안 브라우저 = 앱 툴바 위) · 100vh 넘게 내렸을 때만 · 맨 아래 근처 = ↓ 숨김(자리는 그대로 — 두 번 눌러 ↑로 X) · 누른 뒤 초점 = ↑·로고 · 움직임 줄이기 = 바로 · GoatCounter nav/top·nav/end
THEME_JS = ("<script>(function(){var d=document.documentElement,M=document.querySelectorAll('meta[name=theme-color]'),C=[].map.call(M,function(m){return m.content});"  # head(theme-color 뒤·첫 그림 전) — 깜빡임 X
            "window.hpTheme=function(t){t=t==='light'||t==='dark'?t:'';t?d.setAttribute('data-theme',t):d.removeAttribute('data-theme');[].forEach.call(M,function(m,i){m.content=t?C[t==='dark'?1:0]:C[i]})};"  # 고름 = 상단 줄 색 둘 다 그 색 · 폰 설정 = 원래(light·dark)
            "function f(){var t;try{t=localStorage.getItem('hp_theme')}catch(e){}hpTheme(t)}f();addEventListener('pageshow',function(e){if(e.persisted)f()})})()</script>")  # AAA 테마 고르기(10/27 진우): hp_theme = light·dark(없음 = 폰 설정) · 저장 막힘 = 폰 설정 · 뒤로 가기(bfcache)도 다시
THM = ('<div class="thm" role="group" aria-label="화면 테마">' + "".join(f'<button type="button" data-th="{k}" data-gc="theme/{k or "auto"}" aria-pressed="false">{n}</button>' for k, n in (("light", "☀️ 밝게"), ("dark", "🌙 어둡게"), ("", "📱 폰 설정대로"))) + "</div>"
       "<script>(function(){var B=document.querySelectorAll('.thm button');function sync(){var t=document.documentElement.getAttribute('data-theme')||'';[].forEach.call(B,function(b){b.setAttribute('aria-pressed',b.dataset.th===t)})}sync();addEventListener('pageshow',sync);"
       "[].forEach.call(B,function(b){b.addEventListener('click',function(){var t=b.dataset.th;hpTheme(t);try{t?localStorage.setItem('hp_theme',t):localStorage.removeItem('hp_theme')}catch(e){}sync()})})})()</script>")  # 꼬리말 ☀ 밝게 · 🌙 어둡게 · 📱 폰 설정대로(지금 = 눌림) — 상단 🔔·♡ 옆 X(모바일 좁음) · GoatCounter theme/light·dark·auto(GC_JS data-gc)
INAPP_JS = "<script>if(/Barcelona|Instagram|FBAN|FBAV|KAKAOTALK|NAVER\\(inapp|Line\\/|DaumApps/i.test(navigator.userAgent))document.documentElement.classList.add('inapp')</script>"  # 10/13 진우: 앱 안 브라우저(Threads=Barcelona·인스타·페북·카톡·네이버 등)는 아래 고정 바가 앱 툴바에 가려서 -> 검색창 아래 한 줄 메뉴 + 아래 여백
TOSS_HOSTS = ("toss.im", "toss.shopping")  # 쉐어링크 단축(toss.shopping/_m/.. — API·앱 발급 모두 이 모양, toss.im/_m/..)·원본(toss.shopping/t/..?k=)
NAVER_HOSTS = ("naver.me",)  # 쇼핑커넥트 '링크 발급' 주소 (naver.me 단축)
OY_HOSTS = ("oy.run",)  # 올리브영 쇼핑 큐레이터 링크(10/10 진우 가입, 앱에서 발급)
AFF_HOSTS = ("click.linkprice.com", "lpweb.kr", "linkmoa.kr", "lase.kr", "bestmore.net", "newtip.net", "s.click.aliexpress.com")  # 쿠팡(link.coupang.com) 외 제휴 링크 도메인


def parse(title):
    """'[롯데온] 삼양 파스타 32봉 (14,490원/무료)' -> ('롯데온', '삼양 파스타 32봉', '14,490원/무료')"""
    store = re.match(r"\s*\[(.+?)\]", title)
    prices = re.findall(r"\(([^()]*원[^()]*)\)", title)  # 괄호 안에 '원' 들어간 마지막 묶음 = 가격
    name = title[store.end():] if store else title
    if prices:
        name = name.replace(f"({prices[-1]})", " ")
    elif tail := re.search(r"\s*/\s*(\d[\d,]*\s*원.*)$", name):  # 루리웹식 '…1개/ 9,730원' 꼬리(10/8 카드 03번에 가격이 제목에 붙어 나옴)
        prices, name = [tail.group(1)], name[:tail.start()]
    return (store.group(1) if store else "", re.sub(r"\s+", " ", name).strip() or title, prices[-1] if prices else "")


SAVE_STORES = r"쿠팡|네이버|G마켓|지마켓|11번가|이마트|롯데온|올리브영|오늘의집|컬리|토스"


OTHER_STORES = r"쿠팡|네이버|G마켓|지마켓|11번가|이마트|롯데온|올리브영|오늘의집|컬리|다이소|옥션|위메프|티몬"  # 토스 딜 글에서 빼는 다른 몰 이름(10/12 토스 비즈니스 '타 쇼핑몰과의 가격 비교 없이')


CMP_WORDS = r"보다|대비|차이|같은 상품|더 싸|더 쌈|비싸|최저가는"  # 다른 몰 비교 말


def strip_cmp(text, ents=()):
    """토스 딜 글에서 다른 쇼핑몰 가격 비교를 뺀 (text, entities): 다른 몰 이름 + 비교 말(보다·대비·차이·같은 상품 등)이 든 줄을 지움 — '🤔 솔직히 특가로는 약한 제품 — …'·'💡 단위가격: … — …'는
    ' — ' 앞만 남기고, '[광고] …' 첫 줄은 훅만 뺌. entities(텔레그램 UTF-16 오프셋)는 지운 만큼 당기고 바뀐 줄 안의 것은 뺌."""
    u = lambda s: len(s.encode("utf-16-le")) // 2
    out, spans, pos, lines = [], [], 0, text.split("\n")
    heads = [i for i in range(len(lines)) if mall_title(lines, i)]
    keep = {i + k for i in heads for k in (1, 2)}  # 몰별 글 상품명·가격 줄 = 제목(상품명에 몰 이름이 있어도 그대로)
    for i, line in enumerate(lines):
        new = line
        if i in heads:  # 머리 줄 '· …' 칸에 다른 몰(예 '쿠팡 판매 1위')이면 칸만 뺌(머리 줄은 남겨야 제목이 읽힘)
            m = MALL_HEAD.fullmatch(line)
            new = f"{m[1]} {m[2]}" if re.search(OTHER_STORES, line) else line
        elif i in keep:
            pass
        elif line.startswith("[광고]") and re.search(OTHER_STORES, line) and re.search(CMP_WORDS, line):
            new = re.sub(rf"\s*—\s*({OTHER_STORES})보다 [\d,]+원 쌈", "", re.sub(rf"💸 ({OTHER_STORES})보다 [\d,]+원 (싼 |쌈 · )", "🔥 ", line))
        elif re.search(OTHER_STORES, line) and not re.match(r"(?:🔥|🛒) (?:<b>)?\[|출처:|\[광고\]", line) and not line.startswith(NOTE_STARTS):  # 10/13 진우 '토스 글 전부 다른 몰 이름·가격 비교 없이'(제목·고지문·출처 줄은 그대로)
            m = re.match(r"((?:💡|🤔|⚠️|👉|💰)\s*(?:[가-힣 ]{1,8}:\s*)?)(.*)$", line)
            if m and not line.startswith("💡 참고"):  # 💡·🤔·⚠️ 줄 = ' — '·' · ' 조각 중 다른 몰 이름이 든 조각과 비교만 남는 조각(절반·비교·차이 등)을 빼고, 남는 게 없으면 줄째
                tok = re.split(r"( — | · )", m[2])
                kept = [(tok[i - 1] if i else "", tok[i]) for i in range(0, len(tok), 2) if tok[i].strip() and not re.search(OTHER_STORES, tok[i]) and not re.search(CMP_WORDS + "|절반|비교", tok[i])]
                new = m[1] + kept[0][1] + "".join(sep + p for sep, p in kept[1:]) if kept else None
            else:  # '💡 참고: 쿠팡 …'·다른 몰 이름이 든 다른 줄 = 줄째
                new = None
        if new != line:
            spans.append((pos, u(line) + 1, 0 if new is None else u(new) + 1))
        if new is not None:
            out.append(new)
        pos += u(line) + 1
    if not spans:
        return text, list(ents or [])
    res = []
    for e in ents or []:
        o = e["offset"]
        if any(s <= o < s + old for s, old, _ in spans):
            continue
        res.append({**e, "offset": o - sum(old - new for s, old, new in spans if s + old <= o)})
    return "\n".join(out), res


def saving(text):
    """글의 비교 문장 -> ('쿠팡', '7,210원'): '쿠팡 같은 상품(18,200원)보다 7,210원 쌈'(진우 링크 글·Claude 코멘트). 없으면 None (10/11 진우 '얼마나 싼지')."""
    m = re.search(rf"({SAVE_STORES})[^\n—]*?보다\s*([\d,]+원)\s*쌈", text)
    return m and (m.group(1), m.group(2))


def unit_of(p):
    """단위가격: Claude가 매긴 unit, 없으면 글의 '💡 단위가격: 10매당 31원 — …' 줄 앞부분."""
    m = re.search(r"💡 단위가격:?\s*([^—\n]+)", p["text"])
    return p.get("unit") or (m.group(1).strip() if m else "")


def buy_label(title, p=None, cur=None):
    """구매 버튼에 가격(10/10 진우 'UI 편하게' → 가격·구매 먼저): '[쿠팡] 휴지 (9,900원/무료)' -> '🛒 9,900원 구매하기'. 가격 모르면 예전 문구.
    p = 사이트 딜 쪽(11/5 Cowork C — p/3085 버튼 16,580원 · 지금 18,480원): 지금 가격(진열 cur · 글 now) 있으면 그것 · 없으면 글 가격 + '(M/D 가격)' · 진열이 가격을 숨김(cur '') = 가격 X."""
    if p is not None and cur == "":
        return "🛒 구매하러 가기"
    now = p is not None and (cur if cur and p.get("now") else (re.match(r"[\d,]+원", p.get("now") or "") or [None])[0])
    if now:
        return f"🛒 {now.replace(' ', '')} 구매하기"
    m = re.search(r"\d[\d,]*\s*원", parse(title)[2])
    day = f" ({int(p['t'][5:7])}/{int(p['t'][8:10])} 가격)" if p is not None and re.match(r"\d{4}-\d\d-\d\d", p.get("t") or "") else ""
    return f"🛒 {m.group(0).replace(' ', '')} 구매하기{day}" if m else "🛒 구매하러 가기"


def toss_share(url):
    """토스 쉐어링크(수수료)인지: 단축(/_m/) 또는 원본(/t/번호?k=). k= 없는 상품 주소(/t/번호)는 아님 — 발급 실패로 사본용으로 남은 주소(10/9 확인)."""
    p = urllib.parse.urlsplit(url or "")
    return p.netloc in TOSS_HOSTS and (p.path.startswith("/_m/") or "k" in urllib.parse.parse_qs(p.query))


def aff(url):
    """제휴(수수료) 링크인지: 쿠팡 파트너스·토스 쉐어링크·네이버 쇼핑커넥트·링크프라이스 등."""
    host = urllib.parse.urlsplit(url or "").netloc
    return host in CP_SHORT or toss_share(url) or host in NAVER_HOSTS + AFF_HOSTS + OY_HOSTS


SITE_AFF_ONLY = True  # 10/26 SS 진우 '수익 안 주는 제품은 과감하게 빼고'(10/25 '품목은 무조건 다 올려'보다 먼저) = 수수료 링크만 — False = 예전처럼 모든 딜(셀프체크 옛 가짜 주소용)
SITE_KEEP_HOSTS = ("coupang.com", "auction.co.kr", "gmarket.co.kr", "lotteon.com", "emart.ssg.com",  # 기획전 몰 바로 가기(promo_link) = 수수료 길이 있는 몰 주소 — 딜 카드는 site_ok(수수료 링크만)
                   "ppomppu.co.kr", "shopping.naver.com", "brand.naver.com", "smartstore.naver.com")


def keep_host(url):
    """SITE_KEEP_HOSTS 주소(하위 도메인 포함)인지."""
    h = urllib.parse.urlsplit(url or "").netloc.lower()
    return any(h == k or h.endswith("." + k) for k in SITE_KEEP_HOSTS)


def site_ok(p):
    """사이트(목록·칸·검색·RSS·사이트맵)에 보일 딜 = 수수료 링크만(aff — 쿠팡 파트너스·토스 쉐어링크·네이버 쇼핑커넥트 naver.me·올리브영 oy.run·링크프라이스, 10/26 SS)
    / 그 밖(쿠팡 변환 전·400 생 주소·네이버 직접·뽐뿌 원글·11번가 등) = 사이트 X — 데이터 그대로(빌드에서만 숨김: 나중에 수수료 링크로 바뀌면 다시 보임) · 채널 옛 글 그대로."""
    return not p.get("nosite") and not p.get("tid") and (not SITE_AFF_ONLY or aff(p.get("url")))  # tid = 토스 API 상품 글(hotdeal.toss_site) = /c/toss/ 카드만(tapi_ok — 홈·품목·검색·딜 쪽·사이트맵 X, Q 11/5) · nosite = link_swap 'none'(진우가 쇼핑커넥트 '참여 안 함' 확인, 10/25 21:4x)


CARD_DIS = "제휴 링크로 수수료를 받을 수 있어요(토스·쿠팡·네이버)"  # WW ④ 카드 딜 칸 맨 위 한 줄(3사 문구 전체는 목록 아래 — SHOP_NOTES)
CARD_N = 5  # 카드 한 장에 들어가는 딜 수 = 인스타 캡션·사이트 맨 위 번호 수(10/11 — 카드 5·캡션 6·사이트 6으로 어긋나던 것)
STEM = re.compile(r"(\d{4}-\d{2}-\d{2})(?:_(\d{2}))?")  # 카드 이름: 하루 카드 = 날짜, 시간대 카드(10/11~ · 10/23 11·13·15·17·19시) = 날짜_시(두 자리)
SLOT_NAMES = {"09": "오전 9시", "11": "오전 11시", "13": "낮 1시", "15": "오후 3시", "17": "오후 5시", "19": "저녁 7시", "12": "낮 12시", "18": "저녁 6시"}  # 시간대 카드 이름(hotdeal.IG_SLOTS와 같은 시각 + 10/23 전 칸 이름)


def day_deals(posts, day):
    """그날 딜의 카드 순서 [(posts 번호, 글)]: 점수 높은 순, 같은 점수면 제휴 링크 딜 먼저(10/8 진우 '쿠팡·토스 잘 팔리게'), 그다음 게시 순.
    카드·인스타 캡션·사이트 맨 위 카드 딜(앞 CARD_N개)·릴스(앞 3개) 번호가 모두 이 순서."""
    ev = ev_info()
    ds = [(i, p) for i, p in enumerate(posts) if p["t"].startswith(day) and not p["text"].startswith("📋") and not p.get("shelf") and parse(title_of(p["text"]))[2] and naver_dc_ok(p, ev)]  # 사이트 진열(shelf) = 카드·인스타·릴스·Threads X · HH: 가격 못 읽은 딜 = 카드 X(다음 딜로)
    return sorted(ds, key=lambda x: (-x[1].get("s", 0), not aff(x[1].get("url")), x[1]["t"]))


def card_order(posts, stem, out="docs"):
    """카드 번호 순서: 카드를 만들 때 정해 둔 순서(docs/cards/카드이름.json = posts 번호 목록)가 있으면 그대로 — 카드가 나간 뒤 딜이 더 올라오거나
    점수가 바뀌어도 인스타 카드·캡션과 사이트 번호가 안 어긋남. 없으면 하루 카드는 day_deals, 시간대 카드는 없음."""
    f = f"{out}/cards/{stem}.json"
    if os.path.exists(f):
        return [(i, posts[i]) for i in json.load(open(f)) if i < len(posts)]
    return day_deals(posts, stem) if len(stem) == 10 else []


def card_stems(out):
    """사이트 맨 위 카드: 인스타에 올리는 카드(docs/cards/ig.json — 컨테이너 만든 실행에 기록, 다음 실행에 발행 -> 사이트가 먼저) + 하루 카드(.png — 인스타 없이도 Threads·봇 채팅용)
    -> 가장 최근 카드부터 24시간 안 카드들, 시각 순(하루 카드 = 21시). 만들기만 하고 인스타에 안 올리는 시간대 카드는 안 보임(인스타 번호와 어긋나지 않게)."""
    d = f"{out}/cards"
    if not os.path.isdir(d):
        return []
    live = list(json.load(open(f"{d}/ig.json"))) if os.path.exists(f"{d}/ig.json") else []
    daily = [f[:-4] for f in os.listdir(d) if f.endswith(".png") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", f[:-4])]
    at = lambda x: calendar.timegm(time.strptime(x[:10], "%Y-%m-%d")) + 3600 * int(STEM.fullmatch(x).group(2) or 21)
    stems = sorted({x for x in live + daily if STEM.fullmatch(x)}, key=at)
    return [x for x in stems if at(stems[-1]) - at(x) < 86400]  # 가장 최근 카드부터 24시간 안 카드(어제 저녁·밤 카드도 다음 날 낮까지 접어서 — 늦게 본 사람도 같은 번호)

COMMUNITY = ("ppomppu.co.kr", "ruliweb.com", "clien.net")  # 구매 버튼이 커뮤니티 원글인 딜(상품 주소를 못 꺼냄) -> 원글이 지워지면 안 열림(10/8 01번)


def community(url):
    return urllib.parse.urlsplit(url or "").netloc.endswith(COMMUNITY)


def find_url(title):
    """원글이 지워져도 살 길: 네이버쇼핑 검색('[몰]'·가격 괄호·'/ 가격' 꼬리 뺀 상품명)."""
    q = " ".join(re.sub(r"\[[^\]]*\]|\([^()]*\)|/\s*\d[\d,]*\s*원.*$", " ", title).split())
    return "https://search.shopping.naver.com/search/all?query=" + urllib.parse.quote(q[:60])


CARD_NAMES = "docs/cards/names.json"  # 인스타 피드 카드 이름(hotdeal.card_names_put — 10/26 H·L: 테마·형식 제목 · c/칸 slug)


def card_names():
    try:
        m = json.load(open(CARD_NAMES))
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError):
        return {}


def card_name(stem):
    """사이트 맨 위 카드 칸 이름 '10월 12일 낮 12시 카드 딜' / 하루 카드 '10월 12일 카드 딜' / 인스타 피드 카드(names.json) '10월 26일 {제목}' — 인스타·Threads 캡션이 이 이름 그대로 가리킴."""
    t = (card_names().get(stem) or {}).get("title")
    return f"{int(stem[5:7])}월 {int(stem[8:10])}일 " + (t if t else (SLOT_NAMES.get(stem[11:], stem[11:] + "시") + " " if len(stem) > 10 else "") + "카드 딜")


def ig_top(posts, out, now_ts):
    """I-2(10/26): IG_TOP 채움 — c/칸 맨 위 = 그 칸 최근 인스타 구매 링크 게시물(theme·one·top · 가격 맞히기는 정답 뒤) 1~N번(인스타 번호 = 사이트 번호) ·
    인스타에 올린(ig.json) 어제·오늘 피드 카드, 칸마다 최근 3개 따로(최근 것 위 — 앞 글 댓글 번호도 그대로)."""
    IG_TOP.clear()
    live, since = (set(json.load(open(f"{out}/cards/ig.json"))) if os.path.exists(f"{out}/cards/ig.json") else set()), time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600 - 86400))
    for x, v in sorted(card_names().items(), reverse=True):
        if isinstance(v, dict) and v.get("slug") and (v.get("kind") in ("theme", "one", "top") or v.get("ans")) and x in live and x[:10] >= since and (ps := card_order(posts, x, out)[:CARD_N]):
            xs = IG_TOP.setdefault(v["slug"], [])
            if len(xs) < 3:
                xs.append((card_name(x), ps))


def card_picks(posts, out):
    """홈 맨 위: 가장 최근 인스타·Threads 카드의 딜을 카드와 같은 번호로, 누르면 바로 구매 페이지(인스타 캡션 링크는 안 눌려서 프로필 링크 -> 여기서 한 번에, 10/8 진우).
    인스타 하루 3번(10/11~): 가장 최근 카드는 펼치고, 24시간 안 앞선 카드(어제 밤·오늘 낮 12시 등)는 접어서 — 앞 게시물을 보고 온 사람도 같은 번호로."""
    stems = card_stems(out)
    blocks = [(x, card_order(posts, x, out)[:CARD_N]) for x in reversed(stems)]  # 카드·캡션에 나온 CARD_N개만(나머지는 아래 격자) — 스크롤 짧게
    blocks = [(x, ps) for x, ps in blocks if ps]
    if not blocks:
        return ""
    x0, name = blocks[0][0], card_name
    rest = name(x0).split(" ", 2)[2]  # '10월 27일 ' 뒤 = 시간대·테마 이름(인스타 캡션이 가리키는 이름 — 부제에 그대로)
    head = f"🔥 {'오늘의' if x0[:10] == time.strftime('%Y-%m-%d', time.gmtime(time.time() + 9 * 3600)) else '최근'} 카드 딜 · {int(x0[5:7])}/{int(x0[8:10])}"  # WW: 어제 카드(0~11시) = '오늘의' X
    first = f'<div class="t">{html.escape("인스타·Threads 카드 번호 그대로" + ("" if rest == "카드 딜" else " · " + rest))}</div><p class="d1">{CARD_DIS}</p>{pick_rows(blocks[0][1])}'
    more = "".join(f'<details><summary>{html.escape(name(x))}</summary>{pick_rows(ps)}</details>' for x, ps in blocks[1:])
    return (f'<section class="card" id="today" aria-labelledby="today-h"><h2 id="today-h">{head}</h2>{first}{more}'
            f'<p class="dn">가격은 게시 시점 기준이라 바뀔 수 있어요. {" ".join(SHOP_NOTES.values())}'
            + (f" {PHOTO_CREDIT}" if any(shop_of(p) == "toss" and toss_img(p) for _, ps in blocks for _, p in ps if site_ok(p)) else "") + '</p></section>')  # 11/9 토스 사진 = 목록 아래 출처 한 줄  # WW ④: 맨 위 한 줄 + 3사 문구 전체는 목록 아래(지우지 X)


CARD_BRAND = r"(?:[가-힣A-Za-z]+전자|삼성|LG|엘지|애플|Apple|APPLE)"  # 11/6 진우 '뭔지 안 써 있다': 카드 이름 첫 낱말이 회사 이름뿐이면 뺌(모델명이 상품을 말함 — 갤럭시·그램·아이패드)


def card_title(nm):
    """카드 이름(인스타 카드·사이트 카드 딜 줄): 브랜드뿐인 첫 낱말(삼성전자·LG전자 등) 빼고 모델명 먼저 — '삼성전자 갤럭시탭 S12 울트라 …' -> '갤럭시탭 S12 울트라 …'(뒤에 2낱말↑ 남을 때만)."""
    m = re.match(rf"\s*{CARD_BRAND}\s+(\S.*)", nm or "")
    return m[1] if m and len(m[1].split()) >= 2 else nm


def pick_name(p):
    """카드 딜 줄 이름 '[몰] 상품명'(가격은 오른쪽 칸 — 이름은 2줄까지만, 사진이 들어가도 줄 높이 그대로 · 10/25 진우 '칸 더 안 잡아먹게')
    · 11/6: 브랜드뿐인 첫 낱말 X(card_title) · 사진 없는 쿠팡·토스·네이버 줄 = '[몰]' 빼고 이름 2줄 다(몰은 왼쪽 로고가 알려 줌)."""
    st, nm, _ = parse(title_of(p["text"]))
    return (f"[{st}] " if st and (img_of(p) or shop_of(p) not in MALL_KO) else "") + card_title(nm) if nm else title_of(p["text"])  # 3사 밖 몰 = 로고 X(품목 아이콘) -> [몰] 그대로


def pick_thumb(p):
    """WW 카드 딜 줄 왼쪽 48px 칸: 몰 로고(아래 — 사진 없거나 못 불러오면 보임 · 3사 밖 = 품목 아이콘) + 실제 사진(img_of — 쿠팡만, 토스·네이버 X 규칙)
    + 할인 % 빨간 배지 = 봇이 쓴 ' · ' 칸 'N% 할인'만(📦/🚀/💙/토스 줄 — 문장 속·⚠️ 줄·'정가 기준'·쿠폰/카드 조건 % X, 리뷰)."""
    s, u = shop_of(p), site_img(p) or toss_img(p)  # 11/9 진우 '썸네일에 제품 사진': 토스 = own_end가 1일 안 확인한 토스 원본 사진(toss_noimg X) — 원본 비율(contain)·위에 배지 X · 카드 딜 목록 아래 '사진: 토스쇼핑'
    m = None if s == "toss" and u else next((m for l in p["text"].split("\n") for c in l.split(" · ") if (m := re.fullmatch(r"(?:💰 )?(?:토스 |쿠팡 )?([1-9]\d?)% 할인(?: 🔥)?", c.strip()))), None)
    return (f'<i class="pt" aria-hidden="true">{mall_logo(s) if s in MALL_KO else ci(p)}'
            + (f'<img src="{html.escape(u)}" alt="{alt_of(p)}" width="48" height="48" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if u else "")
            + (f'<s class="pd">{m[1]}%</s>' if m else "") + "</i>")


def pick_rows(picks):
    """카드 딜 번호 버튼들(누르면 구매 주소 바로, 원글 딜은 같은 상품 찾기도) · sponsored = 제휴 링크만 · WW(10/27 진우 '좀 더 눈에 들어오게'): 48px 사진/몰 로고 · 가격 크게 + 단위가 칩 · 빨간 '구매 →' 알약
    · 사이트에서 뺀 딜(site_ok X) = 번호·이름만(링크 X — 카드 번호 그대로) 맨 아래 접기 '📲 나머지 N개는 텔레그램에서'."""
    rows, ch = [], []
    for n, (i, p) in enumerate(picks, 1):
        if not site_ok(p):
            ch.append(f'<a class="pick ch" aria-disabled="true"><b>{n:02d}</b><span class="pn"><span class="nm">{html.escape(title_of(p["text"]))}</span></span><em>채널에서</em></a>')
            continue
        pr, un = parse(title_of(p["text"]))[2].split("/")[0].strip(), (unit_pair(p) or [""])[0]
        rows.append(f'<a class="pick" href="{html.escape(f"{BASE}p/{i}.html" if urllib.parse.urlsplit(p.get("url") or "").netloc in OY_HOSTS else p.get("url") or f"{BASE}p/{i}.html")}" rel="nofollow {"sponsored " if aff(p.get("url")) else ""}noopener" target="_blank" '
                    f'aria-label="{n}번 {html.escape(title_of(p["text"]))} {"원글에서 구매 링크 보기" if community(p.get("url")) else "구매하러 가기"}"><b>{n:02d}</b>{pick_thumb(p)}'
                    f'<span class="pn"><span class="nm">{html.escape(pick_name(p))}</span>' + (f'<small class="pu">{html.escape(un)}</small>' if un else "")
                    + "</span><em>" + (f"<i>{html.escape(pr)}</i>" if pr else "") + f'<u>{"원글 →" if community(p.get("url")) else "구매 →"}</u></em></a>'
                    + (f'<a class="alt" href="{html.escape(find_url(title_of(p["text"])))}" rel="nofollow noopener" target="_blank">🔎 {n}번 원글이 안 열리면 같은 상품 찾기</a>' if community(p.get("url")) else ""))
    return "".join(rows) + (f'<details class="pch"><summary>📲 {"나머지" if rows else "이 카드"} {len(ch)}개는 텔레그램에서</summary>{"".join(ch)}'
                            f'<a class="u" href="{CHANNEL}" rel="noopener" target="_blank">텔레그램 채널에서 보기 →</a></details>' if ch else "")


def react(p):
    """반응 수치 글자(게시 때 뽐뿌·클리앙 수치, 10/9~): '분당 조회 13.5회 · 추천 1'. 10/9 이 표시 배포 전 글은 합친 값(pop)만 있어서 '반응 18.5'."""
    if p.get("vpm") is not None:
        return f"분당 조회 {p['vpm']:g}회" + (f" · 추천 {p['rec']}" if p.get("rec") else "")
    return f"반응 {p['pop']:g}" if p.get("pop") else ""


BRAND = r"설화수|더\s?후|헤라|라네즈|아이오페|이니스프리|에스티\s?로더|랑콤|키엘|SK-?II|디올|샤넬|조말론|라로슈포제|아벤느|피지오겔|세타필|닥터지|다이슨|필립스|브라운|나이키|아디다스"  # 이름 있는 브랜드(10/10 진우 '브랜딩 파워 있는 제품도 꼭')
FOOD = r"쌀|라면|햇반|생수|샘물|우유|계란|달걀|구운란|특란|삼겹|목살|한우|갈비|닭|족발|감귤|사과|망고|바나나|단감|반시|양파|과일|김치|만두|떡|커피|콜드브루|음료|(?<!워싱)(?<!과탄산)소다|주스|과자|초코|견과|새우|오징어|감자탕|소스|올리브(?!영)|파운드"


def badges(p):
    """카드 배지(10/10 진우 'UI 편하게'): 🏆 인기(커뮤니티 반응, 10/11 몰·시각 줄에서 옮김 — 좁은 칸에서 시각이 잘려서) · 본사 정품(예약 글 tag) · 오늘 밤 12시 마감(토스 선착순특가, 오늘 올린 글만) · 약한 딜."""
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    return ([("b4", "🏆 인기")] if p.get("hot") else []) + ([("b1", "✅ 본사 정품")] if p.get("tag") == "정품" else []) + ([("b2", "⏰ 오늘 밤 12시 마감")] if day_end(p, today) else []) \
        + ([("b3", "🛒 약한 딜")] if "특가로는 약한 제품" in p["text"] else [])


def day_end(p, today):
    """오늘 밤 12시에 끝나는 딜(10/24 Cowork '오늘 마감'): 오늘 올린 글 중 '밤 12시까지' 또는 토스 하루특가·선착순(커뮤니티 '선착순 쿠폰' 같은 다른 몰 X) — 확인 뒤 대기(st wait·out)면 X."""
    return p.get("t", "")[:10] == today and p.get("st", "hot") == "hot" and ("밤 12시까지" in p["text"] or shop_of(p) == "toss" and bool(re.search(DAY_ONLY, p["text"])))


def end_at(p):
    """토스 선착순특가 마감 = 올린 날 밤 12시(KST) -> epoch 초 (배지가 '마감까지 1시간 25분'으로 줄어듦, END_JS)."""
    return calendar.timegm(time.strptime(p["t"][:10], "%Y-%m-%d")) + 86400 - 9 * 3600


def badge_html(p, skip=()):
    return "".join(f'<b class="{c}"' + (f' data-end="{end_at(p)}"' if c == "b2" else "") + f">{t}</b>" for c, t in badges(p) if c not in skip)


END_JS = """<script>(function(){function f(){var n=Date.now()/1000;[].forEach.call(document.querySelectorAll('[data-end]'),function(b){var s=b.dataset.end-n,h=Math.floor(s/3600),m=Math.floor(s%3600/60),k=b.dataset.k,c=k&&b.closest('.hc');
if(c&&s<=0){c.hidden=true;delete c.dataset.sh;var x=c.closest('section');if(x&&!x.querySelector('.hc:not([hidden])')){x.hidden=true;delete x.dataset.sh}return}
b.textContent=k?'⏰ '+(s<60?'곧 마감':(h?h+'시간 ':'')+m+'분 남음')+' · '+k:s<=0?'⏰ 마감됐어요':s<60?'⏰ 곧 마감':'⏰ 마감까지 '+(h?h+'시간 ':'')+m+'분'});[].forEach.call(document.querySelectorAll('[data-qend]'),function(b){if(n>+b.dataset.qend)b.remove()})}f();setInterval(f,30000)})()</script>"""  # 오늘 마감 칸(data-k) = 남은 시간 · 종류, 자정 지나면 카드·빈 칸·⏰ 'N개 남음'(data-qend) 숨김(10/24 Cowork — 빌드 시각 X, 브라우저 시계)
DOT_JS = """<script>(function(){var L,s=0;try{L=JSON.parse(localStorage.getItem('likes'))||[];s=+localStorage.getItem('chgseen')||0}catch(e){return}if(!L.length&&!window.hdpMy||/^\\/alarm\\//.test(location.pathname))return;
function on(j){if(window.hdpMy)hdpMy(j);if(L.some(function(x){var c=j.items[j.a[x.i]||x.i];return c&&c.d*1000>s&&c.k.some(function(k){return k!=='new'})})){var d=document.getElementById('adot');if(d)d.hidden=false}}
try{var c=JSON.parse(sessionStorage.getItem('chg'));if(c&&Date.now()-c.t<6e5)return on(c.j)}catch(e){}
fetch('/changes.json').then(function(r){return r.json()}).then(function(j){try{sessionStorage.setItem('chg',JSON.stringify({t:Date.now(),j:j}))}catch(e){}on(j)}).catch(function(){})})()</script>"""  # 아래 메뉴 🔔 빨간 점 = 마지막으로 알림 탭 본 뒤 찜한 상품이 바뀜(changes.json, 10분 한 번 받음 · 찜 0개·저장소 막힘 = 아무것도 안 함)


def keys(p):
    """검색 칩 필터용 키(data-k): 몰(쿠팡·토스) · 생필품·식품·화장품 · 브랜드 · 마감."""
    title = title_of(p["text"])
    return " ".join([{"toss": "토스", "coupang": "쿠팡", "naver": "네이버"}[k] for k in [shop_of(p)] if k] + [n.split()[-1] for _, n, rx in CATS if re.search(rx, title)]
                    + (["식품"] if re.search(FOOD, title) else []) + (["브랜드"] if p.get("tag") == "정품" or re.search(BRAND, title) else [])
                    + (["마감"] if any(c == "b2" for c, _ in badges(p)) else []))


def price_won(title):
    """제목 가격(원): '(1,950원 · 5천원 쿠폰가)' -> 1950, '(10,000/무료)' -> 10000, 못 읽으면 None."""
    m = re.search(r"(\d[\d,]*)\s*원", parse(title)[2]) or re.search(r"\((\d{1,3}(?:,\d{3})+)\s*/", title)
    return m and int(m[1].replace(",", ""))


DAY_ONLY = r"하루\s*특가|선착순|밤 12시까지"  # 토스 하루특가·선착순특가 = 올린 날 밤 12시 마감
TOSS_LINE = "토스 가격 = 올린 날 가격 · 지금 가격은 링크에서 확인"  # 토스 카드 1줄('M/D 가격') 안내 — 칸 머리에 한 번(10/24 Cowork)
EVENTS = "events.json"
EVENTS_OLD = "events_old.json"  # 12/8 운영: events.json 2MiB 넘으면 GitHub 웹 편집기가 못 엶 → 봇이 앞쪽 오래된 항목을 여기 끝으로 옮김(hotdeal.ev_archive) · 읽기 = 이것 + events.json(= 예전 events.json 그대로)
AUTO_EVENTS, PLAN = "auto_events.json", "docs/plan.json"  # 봇이 만든 진열·예약(10/30 Cowork 크롬 이관) · Cowork 계획(품목 돌림·💡 한 줄·행사·검색어 — 봇은 이것만 읽음)
CP_LINKS = "cp_links.json"  # {쿠팡 상품 주소: 파트너스 링크} — 봇이 딥링크 API로 만듦(쿠팡 키 있을 때만 생김, 10/23 hotdeal.cp_links). events 그 주소 대신 씀
CP_PROD = r"https://(?:www\.|m\.)?coupang\.com/vp/products/(\d+)"  # 쿠팡 상품 주소(번호 = pid). 진우 단축 링크(link.coupang.com)는 그대로
CP_SHORT = ("link.coupang.com", "coupa.ng")  # 쿠팡 파트너스 링크 도메인(딥링크 API 단축 주소 = coupa.ng일 수도 — 공식 샘플)
CP_SUB = "cp_sub.json"  # GGG(10/29 진우 '응 달라고 하자' — 쿠팡 보고서 '채널 ID' 탭): {쿠팡 상품 주소: {"b": 처음 링크, 채널(subId): 링크}} — 봇이 딥링크 subId로 만듦(hotdeal.cp_ch)
CP_LINK_RE = re.compile(r"https://(?:link\.coupang\.com/(?:a/[A-Za-z0-9]+|re/[^\s\"'<>]+)|coupa\.ng/[A-Za-z0-9]+)")  # 쿠팡 파트너스 링크(단축 /a/ · API 긴 링크 /re/)
SITE_SUB = {}  # GGG {봇 쿠팡 링크: site 채널 링크} — build()가 cp_sub.json에서 채움 · page()·write()가 바꿔 씀


def cp_swap(s, m):
    """s(글·HTML·버튼 JSON) 속 쿠팡 링크 -> m[링크](m에 없으면 그대로 · HTML 속 &amp; 그대로)."""
    def one(x):
        u = m.get(html.unescape(x[0]))
        return x[0] if not u else html.escape(u) if "&amp;" in x[0] else u
    return CP_LINK_RE.sub(one, s) if m else s


def site_subs():
    """GGG: {봇 쿠팡 링크(처음 링크·cp_links.json 값): site 채널 링크} — cp_sub.json(없거나 깨지면 {})."""
    try:
        sub = json.load(open(CP_SUB)) if os.path.exists(CP_SUB) else {}
        cl = json.load(open(CP_LINKS)) if os.path.exists(CP_LINKS) else {}
    except ValueError:
        return {}
    return {b: e["site"] for r, e in sub.items() if isinstance(e, dict) and e.get("site") for b in {e.get("b"), cl.get(r)} if isinstance(b, str)}


DAYS_JSON = "docs/days.json"  # 기념일 줄(hotdeal DAYS_FILE) — 11/18 행사 쪽 이름(ev_title)·고르는 기준 줄 끔(ev_rule)도 여기


def ev_list(path=None):
    """events.json(Cowork 예약) 그대로 + auto_events.json(봇이 만든 진열·예약 — 10/30 크롬 이관, events.json은 Cowork 것 그대로) — 쿠팡 상품 주소만 cp_links.json의 파트너스 링크로(pid 없으면 주소의 상품 번호 · 행사 목록 글 items도). 깨진 파일 = []."""
    path = path or EVENTS
    evs = []
    for f in (EVENTS_OLD, path, AUTO_EVENTS) if path == EVENTS else (path,):
        try:
            x = json.load(open(f)) if os.path.exists(f) else []
        except ValueError:
            x = []
        evs += x if isinstance(x, list) else []
    try:
        cl = json.load(open(CP_LINKS)) if os.path.exists(CP_LINKS) else {}
    except ValueError:
        cl = {}
    for e in evs if isinstance(evs, list) and isinstance(cl, dict) else []:
        for x in [e] + (e["items"] if isinstance(e, dict) and isinstance(e.get("items"), list) else []):  # items = 행사 목록 글(list)의 상품들
            if isinstance(x, dict) and isinstance(x.get("url"), str) and isinstance(cl.get(x["url"]), str) and (m := re.match(CP_PROD, x["url"])):
                x.setdefault("pid", m[1])
                x["url"] = cl[x["url"]]
    return evs


def ev_info(evs=None):
    """events.json 진우 항목 -> {url: {now, chk, end, why, target, pid, item, img}}(같은 url 여러 항목이면 뒤 항목이 덮음 — now·chk만 확인 늦은 쪽, 글자 칸만 — img = 상품 사진 주소, 글에 넣는 건 hotdeal.own_end·쓰는 건 img_of 허용 목록만). 깨진 파일 = {}(사이트 빌드가 멈추면 그 실행의 기록·커밋이 안 남음)."""
    evs, out = ev_list() if evs is None else evs, {}  # evs = 옛 커밋 events(가격 추적 백필)
    for e in evs if isinstance(evs, list) else []:
        if isinstance(e, dict) and isinstance(e.get("url"), str):
            o, d = out.setdefault(e["url"], {}), {k: e[k] for k in ("now", "chk", "end", "why", "target", "pid", "item", "img", "tag") if isinstance(e.get(k), str)}
            if o.get("chk", "") > d.get("chk", ""):  # 11/21 Cowork: 같은 링크가 events·auto_events 둘 다 = 확인(chk) 늦은 쪽 now·chk(뒤에 붙는 auto_events의 옛 확인이 Cowork 새 확인을 덮던 것) · 다른 칸은 뒤 항목 그대로
                d.pop("now", None), d.pop("chk", None)
            o.update(d | ({"dc": e["dc"]} if isinstance(e.get("dc"), (int, float)) and not isinstance(e.get("dc"), bool) else {})
                     | ({"tev": e["at"]} if e.get("name") and str(e.get("at", "")) >= TOSS_EV_CH_FROM and toss_share(e["url"]) else {}))  # 12/4 진우 토스 예약 시각(shelf)  # 11/6 네이버 할인 근거(Cowork 커넥트 툴 v8 — 판매가 대비 할인)
    return out


def naver_dc_ok(p, ev):
    """11/6 진우 '네이버의 경우 저런 걸 핫딜로 보는 게 맞아?'(갤럭시탭 S12 울트라 = 출고가 그대로): 진우·Cowork 네이버 딜(own)은 events "dc" > 0일 때만
    카드 딜·🔥 — dc 0·없음 = 일반 🛒 글·사이트 네이버 모음엔 그대로 · 쿠팡·토스·커뮤니티 딜 = 지금 그대로(진우 '네이버만')."""
    if shop_of(p) != "naver" or not p.get("own"):
        return True
    dc = p.get("dc", (ev.get(p.get("url")) or {}).get("dc"))
    return isinstance(dc, (int, float)) and dc > 0


def md_h(chk):
    """'YYYY-MM-DD HH:MM' -> 'M/D H시'(못 읽으면 그대로)."""
    m = re.match(r"\d{4}-(\d\d)-(\d\d) (\d\d)", chk)
    return f"{int(m[1])}/{int(m[2])} {int(m[3])}시" if m else chk


def icon_of(text):
    """글 아이콘: 몰별 틀 머리 줄 끝(🔥·🛒·👍) 또는 예전 틀 제목 줄 앞('🔥 [몰] …'), 없으면 ''."""
    for l in text.split("\n"):
        if m := MALL_HEAD.fullmatch(l):
            return m[2]
        if m := re.match(r"([🔥🛒👍]) \[", l):
            return m[1]
    return ""


REHOT_DAYS = 3  # 🔁 다시 특가 배지 기간(⏳ -> 🔥 된 날부터)
CHK_OLD, NOCHK = 3, "가격 확인 안 됨"  # XX(10/27 Cowork '못 찾으면 가격 확인 안 됨'): 진우 쿠팡 상품 마지막 확인(chkt — 없으면 올린 날)이 3일 넘고 + 봇이 못 찾음(events pid 없음 · 그 뒤 검색 실패 cpx) -> '지금 가격' X, 마지막 확인가 + 'M/D H시 가격 · 가격 확인 안 됨'(차례만 못 온 상품 = 그대로)


def hist_last(p, ev):
    """11/18 Cowork ③ 가격 기록(PH = price_hist) 마지막 확인 줄 — 같은 pid·item만: events 그 링크(ph_key) · 없으면 그 링크의 쿠팡 상품 주소(cp_links·cp_sub 거꾸로 — pid·itemId 둘 다)
    -> [처음, 가격, 표시, 출처(, 마지막 확인, 수)] / None."""
    u = p.get("url") or ""
    k = ph_key(ev.get(u) or {}, u) or ((m := re.match(CP_PROD + r"\?itemId=(\d+)", CPI.get("raw:" + u) or "")) and f"{m[1]}:{m[2]}")
    rows = k and PH.get(k)
    return max(rows, key=ph_last) if rows else None


def shelf(p, ev, today):
    """진열 상태(10/23 진우 '진열 = 기본 유지' · '지금 특가가 아닌 제품은 특가를 기다릴 제품으로 알려주고, 나중에 특가가 되면 다시 특가 제품으로'):
    -> (단계 0 🔥 특가 중 · 1 ⏳ 특가 대기 중 👍 꾸준템 · 2 ⏳ 특가 대기 · 3 일시 품절, 가격(None = 올린 때 · '' = 숨김 · 'N원' = 마지막 확인), 가격 아래 줄, 배지들, 🔁 다시 특가?)
    / None = 목록에서 뺌(진우 상품만 — 글 st gone: 토스 조회 안 됨 서로 다른 날 3번 · events end + why gone/issue).
    진우 상품 상태는 hotdeal.own_end가 글에 씀(st·tgt·now·chk·stdy·rehot) — 아직 안 본 글은 아이콘대로(🔥 = 특가 중, 토스 하루특가·선착순 날 지남·🛒·👍 = 대기).
    토스 지금 가격은 사이트에 안 씀(API 신청 범위 — 10/23 Cowork 정정): 토스 카드 = 올린 가격 + 'M/D 가격 · 지금 가격은 링크에서 확인', 대기면 가격 숨기고 '특가 때 M원 · 특가 기다리는 중'.
    쿠팡·네이버 = events now·chk(Cowork 확인 가격)로 '지금 N원 (M/D H시 확인)'. 커뮤니티 딜 = 🔥면 0 아니면 2(표시 그대로)."""
    ic = icon_of(p["text"])
    if not p.get("own"):
        return (0 if ic == "🔥" else 2), None, "", [], False
    toss = shop_of(p) == "toss" and toss_share(p.get("url"))
    if toss and not TOSS_PROD and (tev := (ev.get(p.get("url")) or {}).get("tev")):  # 12/4 운영: 진우 토스 예약 = at 날짜부터 🔥 · 하루특가(M/D만) = 그날 24시 · BEST = at + TOSS_EV_DAYS일 24시 · 품절(events end) = 바로
        e0, dm = ev.get(p.get("url")) or {}, re.search(r"하루\s*특가\s*\((\d{1,2})/(\d{1,2})\s*만\)", p["text"])
        end = f"{tev[:4]}-{int(dm[1]):02d}-{int(dm[2]):02d}" if dm else time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(tev[:10], "%Y-%m-%d")) + TOSS_EV_DAYS * 86400))
        if not tev[:10] <= today <= end or p.get("st") == "gone" or e0.get("end", "") >= tev[:10] and e0.get("why", "gone") in ("gone", "issue"):
            return None
        ck = re.search(r"(\d{1,2}/\d{1,2} \d{1,2}시) 확인 가격", html.unescape(p["text"]))
        return 0, None, f"{ck[1]} 확인 가격" if ck else f"{int(p['t'][5:7])}/{int(p['t'][8:10])} 가격", [], False
    if toss and not TOSS_PROD and p["t"][:10] < today:  # 12/4 운영 b: 상품 API 끔 = own_end(상태·품절 확인) 안 돎 -> 진우 토스 가격·🔥는 올린 날만, 다음 날부터 목록에서 내림
        return None
    st = p.get("st") or ("hot" if ic == "🔥" and not (toss and re.search(DAY_ONLY, p["text"]) and p["t"][:10] < today) else "wait")
    e = ev.get(p.get("url"), {})
    st = "wait" if st == "hot" and not naver_dc_ok(p, ev) else st  # 11/6 네이버 할인 근거(dc) 없음 = 🔥 X(대기로 — 네이버 모음엔 그대로)
    if st == "gone" or e.get("end", "") >= p["t"][:10] and e.get("why", "gone") in ("gone", "issue"):  # events end는 봇이 st로 옮기기 전에도 바로
        return None
    if not p.get("now") and shop_of(p) == "coupang" and (r := hist_last(p, ev)):  # 11/18 Cowork ③: 글에 now·chk 없음 = 가격 기록 마지막 확인가·시각(같은 pid·item — 다르면 확인가가 앞)
        t = ph_last(r)
        p = {**p, "now": f"{r[1]:,}원" + {"w": " 와우가", "c": " 쿠폰가"}.get(r[2], ""), "chk": f"{int(t[2:4])}/{int(t[4:6])} {int(t[6:8])}시", "chkt": f"20{t[:2]}-{t[2:4]}-{t[4:6]} {t[6:8]}:00"}
    tgt, now, chk = p.get("tgt", ""), p.get("now", ""), p.get("chk", "")
    since = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - (REHOT_DAYS - 1) * 86400))
    rehot = st == "hot" and p.get("rehot", "") >= since
    bd = [("b2", "🔁 다시 특가")] * rehot + [("b1", "👍 꾸준템")] * bool(p.get("stdy") and st == "wait")
    md = f"{int(p['t'][5:7])}/{int(p['t'][8:10])}"
    if st == "out":
        return 3, None, f"{md} 가격 · 다시 들어오면 링크에서 확인", bd + [("b3", f"일시 품절 ({chk.split()[0] if chk else md} 확인)")], False
    nochk = (shop_of(p) == "coupang" and (p.get("chkt") or p["t"])[:10] < time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - CHK_OLD * 86400))
             and (not e.get("pid") or (p.get("cpx") or "") > (p.get("chkt") or "")))
    seen_at = (f"{chk} 가격" if chk else "") if now else f"{md} 가격"  # 못 찾은 상품 = 보이는 가격(마지막 확인가 · 없으면 올린 가격)의 날짜 그대로
    if st == "hot":
        return 0, now or None, " · ".join(x for x in (seen_at, NOCHK) if x) if nochk else (f"지금 가격 ({chk} 확인)" if chk else "지금 가격") if now else "", bd, rehot
    wait = f"특가 때 {tgt} · 특가 기다리는 중" if tgt else f"{md} 가격 · 특가 기다리는 중"  # 목표가 없으면 올린 가격을 날짜와 같이(지금 가격처럼 안 보이게)
    return (1 if p.get("stdy") else 2), (now or ("" if tgt else None)), (" · ".join(x for x in (seen_at, NOCHK, wait if tgt else "특가 기다리는 중") if x) if now and nochk else f"지금 가격{f' ({chk} 확인)' if chk else ''} · {wait}" if now else wait if toss else f"{wait} · {NOCHK if nochk else '지금 가격은 링크에서 확인'}"), bd + [("b3", "⏳ 특가 대기")], False


def shelf_gone(posts):
    """같은 url 진우 글이 뒤에 또 올라온 사이트 진열(shelf) 글 번호 — 사이트엔 글 하나로(10/24 진우 '합치기' — home_pool과 같은 기준: url마다 최신 진우 글)."""
    last = {p.get("url"): i for i, p in enumerate(posts) if p.get("own")}
    return {i for i, p in enumerate(posts) if p.get("shelf") and (last.get(p.get("url"), i) != i or not site_ok(p))}  # 수수료 없는 진열 글(쿠팡 생 주소 — 10/25 20시 진우 '빼자') = 같이 보기·목록·사이트맵 X


def home_pool(posts, days, ok=None):
    """홈 몰·품목·브랜드 칸에 둘 딜 -> {posts 번호: shelf 상태}(10/23 진우 '우리가 업로드한 제품들을 리스트에서 그냥 빼지 않기' · '진열 = 기본 유지'):
    커뮤니티 딜 = 최근 3일 그대로(판매 확인 방법 없음), 진우 상품(own) = 날짜 상관없이 같은 url 최신 글 1개(같은 url 커뮤니티 글이 더 새로 칸에 있으면 그것만) — 빼는 건 shelf가 None인 것뿐."""
    today, ev = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)), ev_info()
    recent = lambda p: p["t"][:10] in days[:3] and not p["text"].startswith("📋")
    last = {p.get("url"): i for i, p in enumerate(posts) if p.get("own")}
    newer = {p.get("url"): i for i, p in enumerate(posts) if not p.get("own") and recent(p) and not bundle_of(p)}  # 같은 url 커뮤니티 글이 더 새로 칸에 있으면 그것만(같은 상품 두 번 X)
    out, bl = {}, bundle_live(posts, time.time())
    for i, p in enumerate(posts):
        if bundle_of(p) and i not in bl:  # 지난 묶음(오늘 것 아닌 골드박스·같은 종류 옛 묶음·사진 없는 묶음) = 목록 X(딜 쪽 = 기록만 — 10/31 진우)
            continue
        if p["text"].startswith("📋") or (last.get(p.get("url")) != i or newer.get(p.get("url"), -1) > i if p.get("own") else not recent(p)) or not (ok or site_ok)(p):  # ok = 사이트 규칙 대신(SS 하루 로그 — 숨긴 수)
            continue  # 사이트 = 제휴 링크 딜(+ 당분간 뽐뿌·네이버 검색) — 쿠팡 생 주소 진열은 바뀌면 그때(site_ok)
        if (s := shelf(p, ev, today)) is not None:
            out[i] = s
    return out


LINER = r"(?<!아이)(?<!립)라이너(?![^,+]*?\d\s*(?:ml|g)(?![a-z]))"  # 팬티라이너(매·개) — 아이·립·용량(ml·g) 붙은 화장품 라이너 X(리퀴드 디파인 라이너 2.5ml)
CATS = (("life", "🧻 생필품", r"휴지|화장지|티슈|키친타[월올]|세제|유연제|퍼실|다우니|피죤|스너글|샴푸|린스|컨디셔너|트리트먼트|바디워시|핸드워시|손세정|비누|치약|칫솔|가글"
                              r"|리스테린|생리대|" + LINER + r"|기저귀|면도|마스크(?!팩)|KF\d|크린랩|위생[백랩장]|니트릴|지퍼백|쿠킹호일|종량제|쓰레기봉투|수세미|고무장갑|행주|탈취|방향제"
                              r"|페브리즈|제습제|건전지|락스|세정제"),
        ("beauty", "💄 화장품", r"화장품|올리브영|스킨케어|토너|에센스(?!웨어)|세럼|앰플|로션|[수영]분크림|아이크림|선크림|핸드크림|바디크림|재생크림|선케어|선스틱|선쿠션|자외선"
                               r"|클렌징|클렌저|폼클렌|마스크팩|시트팩|토너패드|각질|화장솜|립스틱|립밤|립글로|틴트|쿠션팩트|에어쿠션|파운데이션|컨실러|미스트|향수|메이크업"
                               r"|마스카라|아이섀도|네일|올인원|헤어\s*(?:스프레이|왁스|오일|에센스|미스트)|슬리핑\s*마스크|립\s*마스크|모공\S*\s*마스크|크림\s*\+\s*마스크"))  # 제목 키워드(10/9 실제 딜 121개로 맞춤 — 크림·팩·쿠션·립·패드 단독은 음식·가구랑 겹쳐서 뺌)


HEAT = r"핫팩|손난로|발난로|보온대|온열|전기\s*(?:요|매트|장판|담요|방석)|온수\s*매트|난로|히터|발열\s*(?:내의|조끼)|방한|온풍기|라디에이터|컨벡(?:터|션)|찜질기|스토브"  # 10/25 21시 Cowork 난방 진열 115개(전기담요 USB = 가전 X)
HOME_RX = (r"모기|살충|홈키파|에프킬라|킨칸|퇴치|샤워기|샤워\s*헤드|수전|조리\s*도구|프라이팬|후라이팬|냄비|도마|주방|수저|젓가락|텀블러|밀폐\s*용기|보관\s*용기|정수|필터|수납|정리함|옷걸이|빨래|건조대|"
           r"청소포|물걸레|밀대|청소\s*(?:솔|도구)|매트(?!리스)|러그|이불|베개|커튼|전구|LED|가위|집게|휴지통|분리수거|화분|방충|문풍지|단열|"
           r"(?:중성|볼|형광|사인|네임|젤)\s*펜|연필|샤프(?!란)|쿠루토가|지우개|복사\s*용지|A4\s*용지|카드\s*슬리브|방수\s*스티커|포스트잇|메모지|바인더|고리\s*자석|자석\s*고리|도어벨|액막이|안경\s*닦이|발\s*비닐")  # YY(10/27 Cowork): 문구·소품 = 생활·살림
FASHION = (r"양말|스타킹|레깅스|팬티|속옷|브라(?!운)|티셔츠|셔츠|바지|청바지|후드|맨투맨|패딩|자켓|재킷|코트|모자|비니|장갑|목도리|머플러|운동화|슬리퍼|신발|가방|백팩|지갑|벨트|우산|내의|잠옷|파자마|조끼"
           r"|가디건|(?<![가-힣])니트(?!릴)|스웨터|후리스|플리스|실내화|타이즈|점퍼")  # 여성 가을·겨울 옷 = 패션(여성용품 칸 = 생리대 등만 — 10/25 21시 Cowork)
WEAR_FIRST = r"양말|가디건|(?<![가-힣])니트(?!릴)|스웨터|후리스|플리스|실내화|슬리퍼|타이즈"  # 옷 낱말이 분명하면 식품·간식보다 먼저(10/25 '파스텔 과일 플라워 수면 양말'이 '과일'로 식품 칸에) — 난방(온열 양말 등)은 그대로 먼저
DIGI = (r"충전기|케이블|보조\s*배터리|이어폰|헤드폰|헤드셋|블루투스|마우스|키보드|모니터|노트북|태블릿|아이패드|갤럭시|스마트\s*워치|SSD|USB|메모리|카메라|청소기|에어\s*프라이어|전기\s*포트|드라이기|"
        r"가습기|공기\s*청정|선풍기|제습기|밥솥|믹서|블렌더|토스터|면도기|멀티탭|스피커|TV|프린터|전동")
FOOD7 = FOOD + (r"|잡곡|현미|귀리|오트|돼지|돈육|소고기|우삼겹|차돌|불고기|닭가슴살|볶음밥|주먹밥|도시락|동그랑땡|떡갈비|돈까스|돈가스|너겟|간식|젤리|사탕|쿠키|비스킷|빵|베이글|두유|녹차|홍차|티백|보리차|"
                r"옥수수|참치|스팸|(?<!폴)햄(?!스터)|소시지|피자|떡볶이|어묵|곤약|요거트|요구르트|치즈|버터|꿀|잼|시리얼|그래놀라|두부|고구마|감자(?!탕)|토마토|딸기(?!향)|귤|포도|키위|블루베리|아몬드|호두|땅콩|"
                r"김밥|라떼|아메리카노|원두|탄산수|콜라(?!겐)|사이다|식혜|국수|우동|냉면|파스타|소면|당면|밀키트|밀가루|설탕|식용유|참기름|간장|된장|고추장|케첩|마요|분유|이유식")
KITCHEN = (r"프라이팬|후라이팬|냄비|도마|칼\s*세트|식칼|주방|조리\s*도구|뒤집개|국자|수저|숟가락|젓가락|식기|그릇|접시|머그|컵\s*세트|밀폐\s*용기|보관\s*용기|유리\s*용기|내열\s*유리|곰솥|락앤락|글라스락|"
           r"크린랩|위생[백랩장]|지퍼백|쿠킹\s*호일|종이\s*호일|키친타[월올]|수세미|고무장갑|행주|설거지|퐁퐁|자연퐁|트리오|텀블러|보온병|물병")
LAUNDRY = (r"세탁(?!기)|세탁조|세제|유연제|퍼실|다우니|피죤|스너글|(?<!무)표백|과탄산|옥시크린|빨래|건조대|드라이\s*시트|건조기\s*시트|얼룩\s*제거|울샴푸|리큐|(?:테크|비트)\s*(?:액체|세제|파워)|옷걸이")
WOMEN = r"생리|탐폰|" + LINER + r"|오버\s*나이트|위생\s*팬티|여성\s*(?:청결|세정|용품)|쏘피|좋은\s*느낌|위스퍼|순수한면|템포|시크릿\s*데이|입는\s*오버"
SNACK = (r"과자|초코|쵸코|견과|간식|젤리|사탕|캔디|쿠키|비스킷|스낵(?!면)|칩(?!셋)|웨하스|크래커|양갱|(?<![가-힣])껌|마시멜로|프레첼|팝콘|아이스크림|빼빼로|오예스|"
         r"새우깡|허니버터|에너지\s*바|단백질\s*바|약과|강정|육포|쥐포")
SEASON = (r"감귤|(?<![가-힣])귤|한라봉|천혜향|레드향|고구마|단감|홍시|(?<![가-힣])반시|대봉|곶감|햇밤|군밤|(?<![가-힣])밤\s*\d|햅쌀|사과|부사|샤인\s*머스캣|생굴|석화|(?<![가-힣])굴(?!비|소스)|방어|꼬막|"
          r"과메기|대게|홍게|전어|유자|호빵|김장|절임\s*배추|배추|(?<![가-힣])무\s*\d|동치미|딸기(?!향|맛)|붕어빵|호떡|팥죽")
PET = (r"강아지|고양이|애견|애묘|반려(?:견|묘|동물)|(?<![가-힣\d])펫(?!트)|펫\s*푸드|사료|덴탈\s*껌|개껌|배변\s*(?:봉투|패드|판)|스크래[쳐처]|캣\s*타워|캣닢|츄르|"
       r"(?<![A-Za-z])(?:DOG|CAT)(?![A-Za-z\d])")  # YY(10/27 Cowork) 반려동물 칸 — 카펫·페트병 X · CAT6 랜선 X · 강아지 털 슬리퍼 = 패션(WEAR_FIRST)
SPORT = (r"(?:무릎|손목|팔꿈치|발목|허리|슬개골|슬개건|어깨)[가-힣\s]{0,6}보호대|짐볼|요가\s*(?:매트|링|블록|볼)|필라테스|폼\s*롤러|풀업\s*바|턱걸이|푸[쉬시]업(?!\s*브라)|팔굽혀펴기|아령|덤벨|케틀벨|바벨|"
         r"악력|자이로\s*볼|줄넘기|훌라\s*후프|스텝퍼|헬스(?!케어)|홈트|운동\s*(?:기구|용품|밴드|매트)|저항\s*밴드|스트레칭(?!\s*(?:크림|오일|마스크|팩))|십자봉|폐활량")  # YY 운동 칸 — 모서리 보호대 X(부위 보호대만)
CAR = r"요소수|워셔액|엔진|차량용|자동차|타이어|와이퍼|콘솔\s*(?:쿠션|박스|트레이)|헤드레스트|블랙박스|불스원|유막|햇빛\s*가리개|[선썬]\s*쉐이드"  # 10/26 Cowork 자동차 칸 — 콘솔 = 차 콘솔만(게임기 X) · 방향제 단독 X(집 방향제 = 생필품, 차 방향제는 '차량용'으로)
COFFEE = (r"커피|카누|네스프레소|돌체\s*구스토|원두|콜드\s*브루|아메리카노|에스프레소|라떼|모카\s*골드|(?:보리|옥수수(?:\s*수염)?|둥굴레|헛개|우엉|여주|호박팥|결명자|율무|유자|생강|대추|도라지|모과|오미자|전통)\s*차(?![가-힣])"
          r"|유자청|생강청|쌍화|녹차(?![가-힣])|홍차|티백|(?:밀크|아이스|허브|캐모마일|루이보스|히비스커스|얼그레이|페퍼민트)\s*티(?!셔)|보이차|핫\s*초코|코코아|(?<![가-힣])제티|(?<![가-힣])미떼")  # AAA(10/27 진우) 커피·차·핫초코
COFFEE_NOT = r"머신(?!\s*호환)|메이커|그라인더|드리퍼|여과지|필터|(?:전기|티|드립|커피)\s*포트|텀블러|보온병|머그\s*컵|커피\s*(?:잔|맛|향|땅콩|증정)|캔디|사탕|쿠키|아이스크림|초코\s*파이|백팩|가방|치약|비누|샴푸|워시|세제|탈취|방향|테이블|스크럽"  # 커피·차 칸 X(도구·커피맛 과자·커피색 가방·녹차 치약 같은 생필품 — 그다음 맞는 칸으로)
SHELF_CATS = (("life", "🧻 생필품", CATS[0][2] + "|" + WOMEN), ("kitchen", "🍳 주방", KITCHEN), ("laundry", "🧺 세탁", LAUNDRY), ("beauty", "💄 화장품·뷰티", CATS[1][2]),
              ("food", "🍚 식품·음료", FOOD7), ("coffee", "☕ 커피·차", COFFEE), ("snack", "🍪 과자·간식", SNACK), ("season", "🍠 제철 먹거리", SEASON), ("home", "🏠 생활·살림", HOME_RX),
              ("fashion", "🧦 패션·잡화", FASHION), ("digital", "🔌 가전·디지털", DIGI), ("heat", "🔥 겨울 난방", HEAT), ("car", "🚗 자동차", CAR), ("pet", "🐶 반려동물", PET), ("sport", "🏋️ 운동", SPORT))  # 10/23 진우 7칸 -> 10/24 '수백 개로 늘어나니 세분(주방·세탁·여성용품·과자·계절음식)' 12칸 — 이 순서로 보임(겨울 난방·제철 = 계절 칸, 없으면 안 보임)
CAT_ORDER = ("heat", "car", "pet", "sport", "beauty", "coffee", "kitchen", "laundry", "life", "snack", "season", "food", "home", "fashion", "digital")  # 제목이 여러 칸에 맞으면 이 순서(핫팩 = 난방, 크림·클렌징 = 화장품, 커피·차 = 주방 앞(카누 + 머그 증정) — 도구·커피맛 과자 = COFFEE_NOT, 생리대 = 생필품(AAA 여성용품 칸 합침), 주방 세제·크린랩 = 주방, 세제 = 세탁, 휴지 = 생필품, 과자 > 제철 > 식품)


HOME_FIRST = r"모기|홈매트|훈증|살충|킨칸|에프킬라"  # 모기향 '히터'(리퀴드 훈증기)는 겨울 난방 X -> 생활·주방(10/23 리뷰)
SEASON_ITEMS = (("summer", r"선풍기|서큘레이터|서큐레이터|써큘레이터|쿨\s*매트|아이스\s*(?:박스|팩|쿨|매트|조끼|넥|머플러|토시)|모기|홈매트|선크림.*대용량|대용량.*선크림"),
                ("winter", HEAT + r"|가습기|기모(?![듬둠])|패딩"), ("between", r"가디건|카디건|제습제"))  # Z(10/26 진우 '우리나라는 4계절'): 여름템(모기향 '히터'도 — 먼저 봄)·겨울템·환절기템
SEASON_NOT = r"오븐|프라이어|캠핑|안대"  # 겨울템 아님(HEAT의 컨벡션 오븐·캠핑 스토브·온열 안대 = 사철)


def season_item(name):
    """상품 이름 -> 'summer'·'winter'·'between'·None(계절 상품 아님). '써큘레이터형 온풍기'·'서큘레이터 히터' = 겨울(AA 리뷰 — 모기향 히터는 여름 그대로)."""
    heat = re.search(r"온풍|히터|난로", name or "") and not re.search(HOME_FIRST, name or "")
    return next((k for k, rx in SEASON_ITEMS if re.search(rx, name or "") and not (k == "winter" and re.search(SEASON_NOT, name)) and not (k == "summer" and heat)), None)


def season_off(kind, m, tmin=None, tmax=None):
    """Z 계절 상품이 지금 철 지났는지 — 금지어와 같은 기준: 여름템 = 10~3월 또는 최고 22도 아래 · 겨울템 = 5~8월 또는 최저 15도 위(기온 없으면 달만)."""
    return kind == "summer" and (m in (10, 11, 12, 1, 2, 3) or tmax is not None and tmax < 22) or kind == "winter" and (m in (5, 6, 7, 8) or tmin is not None and tmin > 15)


def cat_of(p):
    """품목 칸 1개: 제목 정규식(HOME_FIRST -> CAT_ORDER 순) -> 안 맞으면 글 cat(hotdeal.cat_fill이 Claude 한 단어로 채움 — etc = 칸 없음) -> ''."""
    t, rx = title_of(p["text"]), {k: r for k, _, r in SHELF_CATS}
    return ("home" if re.search(HOME_FIRST, t) else "fashion" if re.search(WEAR_FIRST, t) and not re.search(HEAT, t)
            else next((k for k in CAT_ORDER if re.search(rx[k], t) and not (k == "coffee" and re.search(COFFEE_NOT, t))), p.get("cat") if p.get("cat") in rx else ""))


PRICE_ITEMS = (  # 10/17 진우 '유입 늘리기 ② 최저가 기록 페이지'(/c/주소.html): (주소, 품목, 제목 낱말, 비교 단위, 그 단위로 보는 '…당' 낱말 — 1L당 = 'l') — 같은 단위끼리만
    ("ramen", "라면", r"라면|너구리|짜파게티|안성탕면|컵누들|사발면", "개당", ("개", "봉", "봉지")),
    ("water", "생수", r"생수|샘물|삼다수|아이시스|백산수", "1L당", ("l",)),  # 병당·개당은 병 크기(500ml·2L)가 달라서 X
    ("toilet-paper", "화장지", r"화장지|두루마리|휴지(?!통)", "롤당", ("롤",)),
    ("detergent", "세탁세제", r"세탁\s*세제|액체\s*세제|퍼실|리큐|(?:테크|비트)\s*(?:액체|세제|파워)", "1L당", ("l",)),
    ("coffee-mix", "커피믹스", r"커피\s*믹스|모카\s*골드|화이트\s*골드", "개당", ("개", "개입", "t", "스틱")),
    ("wet-wipes", "물티슈", r"물티슈", "팩당", ("팩",)),
    ("eggs", "계란", r"(?:계란|달걀)(?!\s*(?:말이|과자|빵|스낵|찜|장조림))|특란|왕란|대란|구운란|반숙란|완숙란|맥반석(?=.*(?:란|달걀))|유정란|훈제란", "개당", ("개", "구", "알")),  # NN(10/26) 바로 먹는 계란(반숙란·완숙란·맥반석)·유정란도 — 계란말이·계란과자·맥반석 오징어 X
    ("instant-rice", "즉석밥", r"햇반|즉석밥|오뚜기\s*(?:밥|흑미밥|잡곡밥)", "개당", ("개",)),
    ("shampoo", "샴푸", r"샴푸", "100ml당", ("100ml",)),
    ("milk", "우유", r"(?:멸균|바나나|커피|흰|저지방|무지방|딸기|초코)\s*(?:맛\s*)?우유|우유\s*\d+\s*(?:ml|mL|L)", "100ml당", ("100ml",)),  # NN(10/26 Cowork) 멸균·바나나·커피·흰 우유 — 우유식빵·우유맛 과자 X
    ("rice", "쌀", r"햅쌀|백미|쌀\s*\d+\s*kg|\d+\s*kg\s*쌀", "1kg당", ("kg",)))
PRICE_NOT = r"냄비|그릇|용기|포트|머신|거치대|케이스|홀더|디스펜서|정리함|브러시|브러쉬|의자"  # 품목 낱말이 들어도 그 품목 아님(라면 냄비·샴푸 의자 등)
PRICE_MIN = 3  # 기록이 이보다 적으면 페이지·투표 X
REC_KEEP = ("ramen", "water", "toilet-paper", "coffee-mix", "wet-wipes", "eggs", "rice")  # SS(10/26) 전에 있던 기록 쪽(구글 색인 — c/water·c/coffee-mix) = 3개 밑이어도 1개↑면 그대로 · 0개 = 안내 쪽(404 X)
PAIR = re.compile(r"((?:\d+(?:\.\d+)?\s*)?[^\d\s(),·~/]+?)\s*당\s*(?:약\s*|평균\s*)?(\d[\d,]*(?:\.\d+)?)\s*원")  # '개당 약 496원 (1L당 248원)' -> ('개','496'), ('1L','248')


def price_item(p):
    """이 딜의 최저가 기록 품목(PRICE_ITEMS 줄) — 토스 딜은 None(토스 요청 '타 쇼핑몰과의 가격 비교 없이': 다른 몰과 한 표에 놓는 것도 비교)."""
    title = title_of(p["text"])
    if p["text"].startswith("📋") or shop_of(p) == "toss" or re.search(PRICE_NOT, title):
        return None
    return next((it for it in PRICE_ITEMS if re.search(it[2], title)), None)


def rec_lab(p, it):
    """이 글의 기록 값 (단위가격, '1L당 248원') — it = PRICE_ITEMS 줄, 그 단위가 글에 없으면 None · TT-2: 진열 글 '💰 1개당 610원꼴'·'💡 1개 566원꼴'도(전엔 '💡 단위가격'만)."""
    u = unit_of(p) if PAIR.search(unit_of(p)) else (lambda t: t if PAIR.search(t) else UNIT2.sub(r"\1\2당 \3원", t))((unit_pair(p) or ("",))[0])
    return next(((float(v.replace(",", "")), f"{it[3]} {v}원") for lb, v in PAIR.findall(u) if re.sub(r"^1(?=\D)|\s", "", lb).lower() in it[4]), None)


def price_records(posts, shelf=True, skip=(), least=PRICE_MIN):
    """최저가 기록 {주소: (품목, 단위, [(단위가격, '1L당 248원', i, p), …] 싼 순)} — 품목 딜 중 💡 단위가격에 그 단위가 있는 것만, PRICE_MIN개↑ 품목만.
    같은 상품이 같은 단위가격으로 다시 올라오면 최근 1개(숫자는 글에 적힌 그대로 — 단위 바꿔 셈 X)."""
    rows = {}
    for i, p in enumerate(posts):
        it = (shelf or not p.get("shelf")) and i not in skip and price_item(p)  # shelf=False = 채널 글만(Threads 투표) · skip = 사이트에서 뺀 비제휴 딜
        lab = it and rec_lab(p, it)
        if lab:
            rows.setdefault(it[0], {})[(parse(title_of(p["text"]))[1], lab[0])] = (*lab, i, p)
    return {k: (it[1], it[3], sorted(rows[k].values(), key=lambda r: (r[0], -r[2]))) for it in PRICE_ITEMS for k in [it[0]] if len(rows.get(k, ())) >= least}


def rec_nav(recs, skip=""):
    """최저가 기록 페이지 링크 줄(홈 생필품 칸·기록 페이지 아래) — 검색 로봇이 /c/ 페이지를 찾게."""
    ls = [f'<a href="{BASE}c/{k}.html">{n} {u}</a>' for k, (n, u, _) in recs.items() if k != skip]
    return ls and f'<nav class="recs" aria-label="가격 기록"><h3>📈 {"다른 " * bool(skip)}가격 기록</h3>{"".join(ls)}</nav>'


def record_page(k, rec, recs):
    """/c/{k}.html 본문·설명: 지금(24시간 안) 올라온 딜(맨 위) → 기록 최저·평균 → 표(날짜·몰·상품·가격·단위가격, 상품 = 딜 페이지 링크) → 토스 탭 → 다른 기록.
    날짜 = 실제 게시 날짜, 숫자 = 글에 적힌 단위가격 그대로(평균만 계산)."""
    name, unit, rows = rec
    md = lambda p: f'{int(p["t"][5:7])}/{int(p["t"][8:10])}'
    low, avg, first = rows[0], round(sum(r[0] for r in rows) / len(rows)), min(r[3]["t"][:10] for r in rows)
    since = time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600 - 86400))
    now = sorted((r for r in rows if r[3]["t"] >= since), key=lambda r: r[3]["t"], reverse=True)[:4]
    tr = "".join(f'<tr{" class=min" if r is low else ""}><td>{md(r[3])}</td><td>{html.escape(parse(title_of(r[3]["text"]))[0] or "-")}</td>'
                 f'<td><a href="{BASE}p/{r[2]}.html">{html.escape(parse(title_of(r[3]["text"]))[1])}</a></td>'
                 f'<td>{f"{w:,}원" if (w := price_won(title_of(r[3]["text"]))) else ""}</td><td>{html.escape(r[1].split()[-1])}</td></tr>' for r in rows)
    body = (f'<section class="day rec" aria-labelledby="rech"><h2 id="rech">📈 {name} 가격 기록 — {unit} 가격</h2>'
            f'<div class="t">핫딜픽이 {md({"t": first})}부터 올린 {name} 딜 {len(rows)}개를 {unit} 가격으로 모았어요. 단위가 다른 기록은 섞지 않아요 · 날짜 = 게시 날짜</div>'
            + (f'<h3>🔥 지금 올라온 {name} 딜</h3><div class="t">최근 24시간 · 가격·재고는 바뀔 수 있어요</div><div class="cards">{"".join(card(r[2], r[3], st0(r[3])) for r in now)}</div>' if now else "")
            + f'<div class="stat"><div><b>{html.escape(low[1].split()[-1])}</b>기록 최저 · {md(low[3])} {html.escape(parse(title_of(low[3]["text"]))[0])}</div><div><b>{avg:,}원</b>평균 · 기록 {len(rows)}개</div></div>'
            + f'<div class="tw"><table><thead><tr><th>날짜</th><th>몰</th><th>상품</th><th>가격</th><th>{unit}</th></tr></thead><tbody>{tr}</tbody></table></div>'
            + f'<p class="t">💙 토스 특가는 이 표에 넣지 않아요 — <a href="{BASE}c/toss/">토스 특가 모음 보기</a></p>{rec_nav(recs, k) or ""}</section>')
    note = " ".join(dict.fromkeys(r[3]["text"].split("\n", 1)[0] for r in now if urllib.parse.urlsplit(r[3].get("url") or "").netloc in NAVER_HOSTS + OY_HOSTS and r[3]["text"].startswith(NOTE_STARTS)))  # 네이버·올영 링크 = 그 문구 맨 앞(딜 페이지와 같게)
    nm3 = list(dict.fromkeys(parse(title_of(r[3]["text"]))[1][:24] for r in rows))[:3]  # 11/7 Cowork(네이버 검색어 '신라면 개당 가격'): 설명 첫 줄 = 기록에 있는 상품 이름 2~3개
    return body, f"{name} {unit} 가격 비교: {' · '.join(nm3)} — 기록 {len(rows)}개 · 최저 {low[1].split()[-1]} ({md(low[3])}) · 평균 {avg:,}원 · {TITLE}", note


SHOP_NOTES = {  # 몰 칸 맨 위 대가성 문구 — hotdeal.py DISCLOSURE·TOSS_NOTE·NAVER_NOTE와 같은 글자(변형 금지, 셀프체크로 맞춤)
    "toss": "이 콘텐츠는 토스쇼핑 쉐어링크 활동의 일환으로, 링크를 통한 구매가 발생하면 일정 수수료를 지급받습니다.",
    "coupang": "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
    "naver": "이 포스팅은 네이버 쇼핑 커넥트 활동의 일환으로, 판매 발생 시 수수료를 제공받습니다."}


def shop_of(p):
    """3사 몰('toss'·'coupang'·'naver', 아니면 ''): 제목 [몰] 또는 구매 링크 주소(토스 = 쉐어링크)."""
    tag, url = parse(title_of(p["text"]))[0], p.get("url") or ""
    host = urllib.parse.urlsplit(url).netloc
    return ("toss" if toss_share(url) or "토스" in tag else "coupang" if "쿠팡" in tag or host in ("link.coupang.com", "coupa.ng")
            else "naver" if re.search("네이버|스마트스토어", tag) or host in NAVER_HOSTS + ("smartstore.naver.com", "brand.naver.com") else "")


SAVED = ('<h1 class="h">♡ 찜한 딜</h1><div class="t">이 폰(브라우저)에만 저장돼요<span id="savn"> · 가격은 올린 때 기준이라 바뀌었을 수 있어요</span></div><p class="chgs" id="chgsum" hidden></p>'
         '<section id="saved" aria-label="찜한 딜"><div class="cards" id="savedg"></div><p id="saved0" class="t">아직 찜한 딜이 없어요. 상품 카드의 ♡를 누르면 여기 모여요.</p></section>')  # 10/24 개편: /saved/ 쪽(아래 메뉴 ♡ 찜·헤더 ♡) — 옛 카드 HTML도 그대로 보임
ALARM = (f'<h2 class="ch">📲 새 특가 알림 받기</h2><div class="t">새 특가·다시 특가를 바로 받아 보세요</div><a class="btn" href="{CHANNEL}">📲 텔레그램 채널에서 실시간 알림 받기</a>'
         f'<a class="btn2" href="{THREADS}">Threads에서 팔로우</a><a class="btn2" href="{INSTA}">인스타그램에서 팔로우</a>')  # 아래 메뉴 🔔(웹 푸시 전까지 텔레그램 채널)
HOME_DIS = "쿠팡 파트너스·토스 쉐어링크·네이버 쇼핑 커넥트 등 제휴로 수수료를 받을 수 있어요."  # 홈 대가성 문구 1~2줄(10/24 Cowork 포털형 — 몰 바로 가는 링크 옆엔 그 몰 문구 그대로)
CHG_JS = """<script>document.addEventListener('DOMContentLoaded',function(){var L=[];try{L=JSON.parse(localStorage.getItem('likes'))||[]}catch(e){}
var g=document.getElementById('savedg'),sum=document.getElementById('chgsum'),cn=document.getElementById('chgn'),al=/^\\/alarm\\//.test(location.pathname);
function lab(c){var k=c.k;return k.indexOf('gone')>=0?'판매 종료':k.indexOf('deadline')>=0?'⏰ 오늘 밤 마감':k.indexOf('drop')>=0?'▼ '+c.p+'% 내림 · '+(c.t.split(' ')[0]||'')+' 확인':k.indexOf('rehot')>=0?'🔁 다시 특가':k.indexOf('ended')>=0?'⏳ 특가 끝남':''}
function deco(j){var n={drop:0,deadline:0,rehot:0,ended:0,gone:0},m=0;
if(g){var C=[].slice.call(g.querySelectorAll('.g')),ch=[];C.forEach(function(c){var b=c.querySelector('.like'),i=b&&b.dataset.i,x=i&&j.items[j.a[i]||i],t=x&&lab(x),o=c.querySelector('.chg');if(o)o.remove();if(!t)return;
var d=document.createElement('div');d.className='chg';d.textContent=t;var h=c.querySelector('h3');if(h)h.parentNode.insertBefore(d,h);ch.push(c);x.k.forEach(function(k){if(k in n)n[k]++})});
ch.concat(C.filter(function(c){return ch.indexOf(c)<0})).forEach(function(c){g.appendChild(c)});m=ch.length;
var w=[['drop','가격 내려간'],['deadline','오늘 마감'],['rehot','다시 특가'],['ended','특가 끝난'],['gone','판매 종료']].filter(function(x){return n[x[0]]}).map(function(x){return x[1]+' '+n[x[0]]+'개'});
if(sum){sum.textContent=w.length?'찜한 딜 중 '+w.join(' · '):'';sum.hidden=!w.length}}
else{m=L.filter(function(x){var c=j.items[j.a[x.i]||x.i];return c&&lab(c)}).length}
if(cn)cn.textContent=m;if(al){try{localStorage.setItem('chgseen',Date.now())}catch(e){}var d=document.getElementById('adot');if(d)d.hidden=true}}
function get(){fetch('/changes.json').then(function(r){return r.json()}).then(deco).catch(function(){})}
get();if(g)document.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.like'))setTimeout(get,0)})})</script>"""  # 찜 쪽 = 바뀐 카드에 배지·맨 위 요약·바뀐 것 먼저(안내 문구는 바뀐 게 없을 때만) · 알림 탭 = '내 찜 변경 N' + 본 시각(빨간 점 끔) — 찜 0개·변경 0개·저장소 막힘 = 그대로


def alarm_body(ch):
    """알림 탭(10/24 Cowork '변경 찾기'): 맨 위 '♡ 내 찜 변경 N'(CHG_JS) + '오늘 바뀐 것' 줄(📉 가격 내려감·⏰ 오늘 마감·🔁 다시 특가 → 그 쪽, GoatCounter changes/종류) + 아래 텔레그램·SNS(ALARM)."""
    n = ch.get("n") or {}
    rows = [(c_url("drop"), "drop", "📉 가격 내려감"), (c_url("today"), "deadline", "⏰ 오늘 마감"), (c_url("rehot"), "rehot", "🔁 다시 특가")]
    return ('<h1 class="h">🔔 알림</h1><section class="chgb" aria-label="바뀐 것">'
            f'<a class="btn2" href="{BASE}saved/" data-gc="changes/saved"><span>♡ 내 찜 변경 <b id="chgn">0</b>개 보기 →</span></a><h2 class="ch">오늘 바뀐 것</h2><ul>'
            + "".join(f'<li><a href="{u}" data-gc="changes/{k}"><span>{t}</span><b>{n.get(k, 0)}개 →</b></a></li>' for u, k, t in rows) + "</ul></section>" + ALARM)

LIKE_JS = """<script>(function(){var L;try{L=JSON.parse(localStorage.getItem('likes'))||[]}catch(e){L=[]}
function has(i){return L.some(function(x){return x.i===i})}
function sync(){[].forEach.call(document.querySelectorAll('.like'),function(b){b.setAttribute('aria-pressed',has(b.dataset.i)?'true':'false')});
var c=document.getElementById('lc'),g=document.getElementById('savedg');if(c)c.textContent=L.length?' '+L.length:'';
if(g){g.innerHTML=L.map(function(x){return x.h}).join('');document.getElementById('saved0').hidden=L.length>0;[].forEach.call(g.querySelectorAll('.like'),function(b){b.setAttribute('aria-pressed','true')})}}
window.hdpLike=sync;document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.like');if(!b)return;var i=b.dataset.i;
L=has(i)?L.filter(function(x){return x.i!==i}):[{i:i,h:b.closest('.g').outerHTML}].concat(L).slice(0,50);try{localStorage.setItem('likes',JSON.stringify(L))}catch(e){}sync()});sync()})()</script>"""

CAT_META = {  # 10/24 진우 개편: 품목 칸 -> (쪽 주소 /c/slug/, 이름, 이모지, 파스텔 바탕) — 홈 타일 8칸 = TILES(4×2), 나머지 4칸은 /c/ 카테고리 쪽에 · 주소는 영문(Threads 글에서 한글 주소가 링크로 안 이어질 수 있어서)
    "life": ("life", "생필품", "🧻", "#FFEFE6"), "food": ("food", "식품", "🍚", "#EAF6EE"), "beauty": ("beauty", "뷰티", "💄", "#FDEBF1"), "kitchen": ("kitchen", "주방", "🍳", "#EEF1FB"),
    "laundry": ("laundry", "세탁", "🧺", "#E9F5F8"), "snack": ("snack", "간식", "🍪", "#FFF6DD"), "coffee": ("coffee", "커피·차", "☕", "#F3ECE4"), "heat": ("winter", "겨울템", "❄️", "#E8F1FF"),
    "season": ("season", "제철 먹거리", "🍠", "#FFF1E6"), "home": ("home", "생활·살림", "🏠", "#F1F3F6"), "fashion": ("fashion", "패션·잡화", "🧦", "#F5EFEA"), "digital": ("digital", "가전·디지털", "🔌", "#EEF2F7"),
    "car": ("car", "자동차", "🚗", "#EEF1F4"), "pet": ("pet", "반려동물", "🐶", "#FBEFE4"), "sport": ("sport", "운동", "🏋️", "#E8F6F1")}  # YY(10/27 Cowork): 반려동물·운동 = 자동차 뒤  # 자동차 = 맨 끝(10/26 Cowork — /c/ 칸·홈 품목 줄)
TILES = ("life", "food", "beauty", "kitchen", "laundry", "snack", "coffee", "heat")
MALLS = (("coupang", "쿠팡", "🚀"), ("toss", "토스", "💙"), ("naver", "네이버", "💚"))
PER = 20  # 목록 쪽 한 쪽 상품 수(10/24 진우 '카테고리·전체 페이지는 20개씩') — 다음 쪽 = /c/이름/2/
PICK_N, PICK_HOUR = 3, 10  # 오늘의 픽 3개 · 하루 1번(KST 10시 뒤 첫 빌드 — Cowork 9:10 가격 확인 반영 뒤) 고정, 그 전엔 전날 픽
PICKS = "today/picks.json"  # docs/ 아래 {날짜: [글 번호]} — 하루 동안 픽이 안 바뀌게(빌드는 15분마다)
c_url = lambda slug, n=1: f"{BASE}c/{slug}/" + (f"{n}/" if n > 1 else "")
NAV = (("home", "홈", BASE), ("fire", "특가", f"{BASE}c/hot/"), ("cats", "카테고리", f"{BASE}c/"), ("search", "검색", f"{BASE}#q"), ("saved", "찜", f"{BASE}saved/"))  # 10/30 진우 5칸(알림 = 머리글 🔔 · 빨간 점도 거기로 · 가격 칸 → 검색 — 누르면 머리글 검색칸 초점, JS 없으면 홈 #q)
UI = {  # Lucide(ISC) 선 아이콘 — 아래 메뉴·헤더
    "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "fire": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "cats": '<rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/>',
    "saved": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "alarm": '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>'}
svg = lambda k: f'<svg viewBox="0 0 24 24" aria-hidden="true">{UI[k]}</svg>'
ICON_FIX = ((r"가습기|보조\s*배터리|충전기|이어폰|드라이기|선풍기|멀티탭|모니터", "digital"),)  # 10/26: 차량용·자동차·워셔액·요소수·햇빛 가리개 = 자동차 칸(CAR)으로  # 품목이 틀리게 잡히는 이름(미스트 가습기 필터 = 뷰티 X · 고양이 사료 = 식품 X · 차량용 = 쇼핑백)


def icon_key(p):
    """썸네일 선 아이콘 키(search.json m): ICON_FIX(이름) -> 품목(cat_of) -> '' (쇼핑백)."""
    c = cat_of(p)
    k = next((k for r, k in ICON_FIX if re.search(r, parse(title_of(p["text"]))[1]) and not (k == "" and c in ("heat", "fashion"))), c)  # 펫 낱말이어도 난방·패션 칸이면 그 칸(10/26 온수매트 강아지·고양이 털 슬리퍼)
    return k if k in CAT_ICON else ""


ci = lambda p: f'<i class="ci ci-{icon_key(p) or "x"}" aria-hidden="true"></i>'  # 품목 선 아이콘(CSS 마스크 .ci-품목 · 없으면 x = 쇼핑백)


def chip_of(p):
    """몰 칩: '쿠팡 · 로켓'(글 머리 줄 🚀 = API isRocket 근거 있을 때만 — 10/22 진우 '사실 아닌 표기 X') · '토스' · '네이버' · 그 밖 [몰] 이름."""
    s = shop_of(p)
    return {"coupang": "쿠팡 · 로켓" if re.search(r"^🚀 쿠팡", p["text"], re.M) else "쿠팡", "toss": "토스", "naver": "네이버"}.get(s) or parse(title_of(p["text"]))[0] or "핫딜"


MALL_IMG_HOSTS = {"지마켓": (".gmarket.co.kr",), "G마켓": (".gmarket.co.kr",), "옥션": (".auction.co.kr",), "11번가": (".011st.com", ".11st.co.kr"), "SSG": (".ssgcdn.com",), "이마트몰": (".ssgcdn.com",),
                  "롯데온": (".lotteon.com",), "올리브영": (".oliveyoung.co.kr",)}  # 글 머리 [몰] 이름 -> 그 몰 사진 서버  # 11/7: 그 글에 그 몰 사진 주소가 있을 때만(지어낸·다른 상품 사진 X · 네이버 = 규칙상 X)


def img_of(p):
    """상품 사진 주소(글 img): 쿠팡 = 파트너스 API productImage(hotdeal.cp_price) — https + 쿠팡 사진 주소만(HTML에 들어가는 값이라 허용 목록), 토스·네이버·그 밖 = ''(토스 = API 데이터 사이트 전시 X · 네이버 쇼핑 검색 API는 2026-07-31 종료)."""
    u, s = p.get("img") or "", shop_of(p)
    host = urllib.parse.urlsplit(u).netloc
    return u if u.startswith("https://") and (s == "coupang" and (host == "coupang.com" or host.endswith((".coupang.com", ".coupangcdn.com")))) else ""


PH = {}  # 11/18 Cowork ③: 빌드 때 price_hist(ph_load) — 진열 글에 now·chk 없을 때 가격 줄(hist_last)
CPI, CP_IMG_FILE = {}, "cp_img.json"  # 11/9 진우 '썸네일에 제품 사진': 빌드 때 쿠팡 사진 채움 — 글 주소 -> 사진(seen cpq i = 파트너스 API productImage) · 'pid:번호' -> 사진(cp_img.json) · 'raw:링크' -> 쿠팡 상품 주소(cp_links·cp_sub) · 'ev:링크' -> events pid


def cp_pid(p):
    """쿠팡 글 상품 번호(pid): 글 pid → events pid → 그 링크의 쿠팡 상품 주소(cp_links·cp_sub 거꾸로 · 생 주소면 그대로) / ''."""
    u = p.get("url") or ""
    return str(p.get("pid") or CPI.get("ev:" + u) or (re.match(CP_PROD, CPI.get("raw:" + u) or u) or [0, ""])[1] or "")


def cp_fill_img(p):
    """img 없는 쿠팡 글 사진(11/9): 같은 글 주소 API 사진(seen cpq i) → 같은 pid cp_img.json · 쿠팡 사진 주소만(img_of 규칙) / ''."""
    if shop_of(p) != "coupang" or p.get("img"):
        return ""
    u = CPI.get(p.get("url") or "") or ((pid := cp_pid(p)) and CPI.get("pid:" + pid)) or ""
    return img_of({**p, "img": u}) if u else ""


def cpi_load(sd):
    """CPI 채움(build 처음 1번): sd = seen 캐시(없으면 {}) · cp_img.json·cp_links·cp_sub·events = 공개 파일."""
    CPI.clear()
    CPI.update({k: v for k, v in ((sd.get("cpq") or {}).get("i") or {}).items() if isinstance(k, str) and isinstance(v, str)})
    for f, pick in ((CP_IMG_FILE, lambda k, v: {"pid:" + str(k): v} if isinstance(v, str) else {}),
                    (CP_LINKS, lambda k, v: {"raw:" + v: k} if isinstance(v, str) else {}),
                    (CP_SUB, lambda k, v: {"raw:" + x: k for x in v.values() if isinstance(x, str)} if isinstance(v, dict) else {})):
        try:
            m = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for k, v in (m.items() if isinstance(m, dict) else ()):
            CPI.update({a: b for a, b in pick(k, v).items() if a not in CPI})
    CPI.update({"ev:" + u: str(e["pid"]) for u, e in ev_info().items() if isinstance(e, dict) and e.get("pid")})


def site_img(p):
    """사이트 카드·줄 사진: 쿠팡 = img_of → 11/9 img 없으면 cp_fill_img(같은 pid 사진) · 그 밖 몰(MALL_IMG_HOSTS) = 그 글에 그 몰 사진 주소가 있을 때만(사이트만 — 인스타·카드 그림은 img_of 그대로)."""
    u = p.get("img") or ""
    return img_of(p) or cp_fill_img(p) or (u if u.startswith("https://") and not re.search(r"[\s\"'<>]", u) and urllib.parse.urlsplit(u).netloc.endswith(MALL_IMG_HOSTS.get(parse(title_of(p.get("text") or ""))[0], ("\0",))) else "")


B_GOLD = "오늘의 쿠팡 골드박스 TOP"  # 아침 골드박스 묶음 글 머리(hotdeal.goldbox)
SERIES = (("dawn", "새벽 장바구니", "🌙", "01:00", "새벽에 생각난 김에 쟁여 둘 생필품·간식 묶음"), ("one", "오늘의 1개 값", "☀️", "07:30", "1개 값으로 따져 본 오늘의 숫자 한 줄"),
          ("toss", "토스 하루특가", "💙", "10:00", "토스 하루특가·생활용품 베스트 5~7개 — 토스 가격·할인율·순위"),
          ("vanity", "화장대·욕실 장바구니", "💄", "12:00", "화장대·욕실에서 자주 떨어지는 것들 묶음"), ("stock", "생필품 쟁여두기", "🧻", "15:00", "휴지·세제·물티슈 같은 생필품 1개 값 묶음"),
          ("commute", "퇴근길 장바구니", "🚗", "18:00", "차·운동·면도·디지털 묶음"), ("analysis", "핫딜픽 분석", "🔍", "20:30", "표기에 속지 않게 — 핫딜픽이 따져 본 분석"),
          ("weekly", "이번 주 가격", "📊", "일 20:30", "이번 주 가격 흐름 정리"))  # 10/31 진우 'Threads 글을 시리즈로 — 나중에 고객이나 우리가 찾기 좋게' (key, 이름, 이모지, 시각, 소개) -> docs/series.json
SERIES_BY, SERIES_EPS = {k: (n, e) for k, n, e, *_ in SERIES}, "series_eps.json"  # 회차 기록: 묶음 = posts.json series·no / 큐레이션(분석·1개 값·이번 주) = series_eps.json(hotdeal.curation)


def series_head(key, no):
    """글 머리 '[🧻 생필품 쟁여두기 #12]'(대가성 문구 바로 다음 줄)."""
    n, e = SERIES_BY[key]
    return f"[{e} {n} #{no}]"


def series_of(text):
    """글 안 시리즈 머리 -> (key, 회차) 또는 None(metrics 시리즈별 비교)."""
    m = re.search(r"^\[\S+ (.+?) #(\d+)\]$", text or "", re.M)
    return next(((k, int(m[2])) for k, (n, _) in SERIES_BY.items() if m and n == m[1]), None)


def series_pages(posts, out, today, toss=()):
    """/series/ 모음 + /series/<key>/ 회차 목록(최신 위 · 묶음 = 묶음 카드 · 큐레이션 = 사진·첫 줄·사이트 쪽 링크) + docs/series.json · 색인 O -> sitemap 주소들.
    toss = 토스 목록 [(i, p, 상태)] -> /series/toss/ 위에 진우 토스 링크 상품 카드(봇 API 상품 = 회차에 'Threads에서 보기'만 — 사이트에 가격·사진 X, TOSS_SITE False)."""
    eps = {k: [] for k in SERIES_BY}
    for i, p in enumerate(posts):
        if p.get("series") in eps and p.get("no"):
            eps[p["series"]].append((p["no"], p["t"], card(i, p, (0, None, "", [], False))))
    for e in json.load(open(SERIES_EPS)) if os.path.exists(SERIES_EPS) else []:
        if e.get("key") in eps and e.get("no"):
            im = img_of({"img": (e.get("img") or [""])[0], "url": GOLDBOX, "text": ""})
            eps[e["key"]].append((e["no"], e.get("t", ""), f'<article class="g"><a class="se" href="{html.escape(e.get("link") or BASE)}">' + (f'<div class="im"><img src="{html.escape(im)}" alt="{html.escape((e.get("title") or "시리즈 사진")[:60], quote=True)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()"></div>' if im else "")
                                  + f'<h3>{html.escape((e.get("title") or "Threads에서 보기")[:60])}</h3></a></article>'))  # 토스 회차 = 제목 없이 주소만(⑧)
    json.dump([{"key": k, "name": n, "emoji": e, "at": a, "desc": d, "n": len(eps[k])} for k, n, e, a, d in SERIES], open(f"{out}/series.json", "w"), ensure_ascii=False)
    urls = []
    for k, n, e, a, d in SERIES:
        xs = sorted(eps[k], key=lambda x: (-x[0], x[1]))
        body = (f'<h1 class="h">{e} {html.escape(n)}</h1><div class="t">{html.escape(d)} · 매일 {html.escape(a)} · 회차 {len(xs)}</div>'
                + (f'<h2 class="ch">💙 진우가 고른 토스 상품</h2><div class="cards">{"".join(card(i, p, sh) for i, p, sh in own)}</div>' if k == "toss" and (own := [x for x in toss if x[1].get("own") and not x[1].get("tid")][:12]) else "")
                + (f'<div class="cards">{"".join(f"<div class=sq><b>#{no} · {int(t[5:7])}/{int(t[8:10])}</b>{c}</div>" for no, t, c in xs)}</div>' if xs else '<p class="t">첫 회차를 준비하고 있어요</p>')
                + f'<p class="t"><a href="{BASE}series/">← 시리즈 모두 보기</a></p>')
        write(out, f"series/{k}/", page(f"{e} {n} — 핫딜픽 시리즈", body, f"핫딜픽 시리즈 {n}: {d}", f"{BASE}series/{k}/"))
        urls.append((f"{BASE}series/{k}/", max([x[1][:10] for x in xs] or [today])))
    body = '<h1 class="h">📚 핫딜픽 시리즈</h1><div class="t">회차마다 모아 봐요 — 지난 회차도 여기서</div><ul class="srl">' + "".join(
        f'<li><a href="{BASE}series/{k}/"><b>{e} {html.escape(n)}</b><span>{html.escape(d)} · {html.escape(a)} · 회차 {len(eps[k])}</span></a></li>' for k, n, e, a, d in SERIES) + "</ul>"
    write(out, "series/", page("핫딜픽 시리즈 — 새벽 장바구니·생필품 쟁여두기·핫딜픽 분석", body, "핫딜픽 시리즈 모음: 새벽 장바구니·화장대·욕실 장바구니·생필품 쟁여두기·퇴근길 장바구니·핫딜픽 분석·이번 주 가격", f"{BASE}series/"))
    return urls + [(f"{BASE}series/", today)]


def series_line(p, posts):
    """딜 쪽 '이 시리즈 다른 회차' 줄: 같은 시리즈 묶음 글 최근 3개(이 글 빼고) + 시리즈 쪽 링크."""
    if p.get("series") not in SERIES_BY:
        return ""
    n, e = SERIES_BY[p["series"]]
    os_ = sorted(((q.get("no"), j) for j, q in enumerate(posts) if q is not p and q.get("series") == p["series"] and q.get("no")), reverse=True)[:3]
    return (f'<nav class="srn" aria-label="이 시리즈 다른 회차"><b>{e} {html.escape(n)} #{p.get("no")}</b> · 이 시리즈 다른 회차 '
            + " ".join(f'<a href="{BASE}p/{j}.html">#{no}</a>' for no, j in os_) + f' <a href="{BASE}series/{p["series"]}/">모두 보기 →</a></nav>')


def bundle_of(p):
    """묶음 글 종류(10/31 진우 '제품 글을 올리되 묶어서 올리는 것도 좋다'): 'gold'(아침 골드박스 TOPn) · Threads 묶음 'th12'·'th15'·'th18'(hotdeal top_deals bundle 칸) · 아니면 ''."""
    return p.get("bundle") or ("gold" if B_GOLD in title_of(p["text"]) else "")


def b_items(p):
    """묶음 상품 [(이름, 가격, 1개 값, 사진, 링크, 한 줄)] — 사진 = 쿠팡 사진 주소만(img_of와 같은 허용 목록) · 링크 = 수수료 링크(aff)만."""
    return [(x.get("n") or "", x.get("p") or "", x.get("unit") or "", img_of({"img": x.get("img"), "url": GOLDBOX, "text": ""}), x.get("u") if aff(x.get("u")) else "", x.get("c") or "") for x in p.get("items") or []]


def bundle_head(p):
    """묶음 카드·쪽 머리: '쿠팡 골드박스 TOP5 · 10/31' / Threads 묶음 = 글 head(품목 이름 — '화장품·생필품 3') · 날짜."""
    k, n = bundle_of(p), len(p.get("items") or []) or (re.search(r"TOP(\d+)", title_of(p["text"])) or [0, ""])[1]
    return (f"쿠팡 골드박스 TOP{n}" if k == "gold" else p.get("head") or f"묶음 {n}") + f" · {int(p['t'][5:7])}/{int(p['t'][8:10])}"


def b_price(p):
    """묶음 카드 가격 칸 (보이는 값, 빨강 줄, 회색 줄) = ('N개 · 최저 X원', [], ['게시 시점 가격'])."""
    ws = [int(re.sub(r"\D", "", x[1])) for x in b_items(p) if re.search(r"\d", x[1])]
    return (f"{len(b_items(p))}개 · 최저 {min(ws):,}원" if ws else f"{len(b_items(p))}개", [], ["게시 시점 가격"])


def bundle_live(posts, now_ts):
    """목록(🔥·몰 칸·TOP 10·홈)에 둘 묶음 글 번호: 종류마다 가장 최신 1개만 · 골드박스 = 다음 날 07:00 전 · Threads 묶음 = 24시간 안 · 사진 2장↑(빈 사진 카드 X) — 나머지 = 딜 쪽(기록)만."""
    last, kst, out = {}, now_ts + 9 * 3600, set()
    for i, p in enumerate(posts):
        if k := bundle_of(p):
            last[k] = i
    for k, i in last.items():
        t0 = calendar.timegm(time.strptime(posts[i]["t"][:16], "%Y-%m-%d %H:%M"))
        if kst < (calendar.timegm(time.strptime(posts[i]["t"][:10], "%Y-%m-%d")) + 86400 + 7 * 3600 if k == "gold" else t0 + 86400) and sum(bool(x[3]) for x in b_items(posts[i])) >= 2:
            out.add(i)
    return out


TOSS_SITE_IMG, TOSS_NOIMG_FILE, SEEN_FILE, PHOTO_CREDIT = True, "toss_noimg.txt", "seen.json", "사진: 토스쇼핑"  # 11/5 Cowork A①(토스 고객센터 답 — 쉐어링크 웹 상품 썸네일 원본 = 웹사이트도 OK · 크롭·합성·글자 X)
TIMG = {}  # 빌드 때 seen 캐시에서(posts.json 등 공개 파일 X): 진우 토스 쉐어링크 상품 주소 -> 썸네일 원본 주소
TOSS_PROD = False  # 12/4 진우: 토스 상품 조회 API 5개 끔(hotdeal.toss도 이 값 — 토스가 인증 안내하면 True 한 줄 = 상품 조회·사이트 진우 토스 진열 원래대로)
TOSS_API_SITE = True  # 11/6 진우 결정으로 켬(hotdeal.TOSS_SITE 주석 — 끄면 다음 빌드 1번에 API 상품 다 빠짐) · Q 11/5 = hotdeal.TOSS_SITE(셀프체크로 같게 — 켤/끌 땐 둘 다): 토스 API 상품 글(tid)을 /c/toss/ 카드에 — 진우가 토스 CS 승인 받은 뒤(쉐어링크 API 문서: API 가격 커머스형 나열 X·캐시·노출 = 개별 승인)
TAPI_NAME_BLOCK = '분유|조제유|성인용품|^(?=.*성인)(?=.*(?:기저귀|패드))'  # 11/8 '성인' 하나로 X · = hotdeal.SHELF_BLOCK(셀프체크로 같게) · 11/7 진우 '상품명에 있는 건 고유명사': 효능 낱말 이름 거르기 X — 분유·성인만
TOSSM = {}  # 빌드 때 seen tossid m(hotdeal.own_end 확인 기록 [그룹 id, _, 확인 시각, ok/out, _, 가격, _, 옵션 id, 사진] — 공개 파일 X)


def noimg_ids():
    """toss_noimg.txt 상품 id(tacaId·tacaItemId 줄마다 · '#' 뒤 메모) = 판매자 요청 내림 — 사진·토스 API 진열 X."""
    try:
        return {l.split("#")[0].strip() for l in open(TOSS_NOIMG_FILE, encoding="utf-8")} - {""}
    except OSError:
        return set()


def tapi_ok(p, now=None):
    """토스 API 상품 글(tid — hotdeal.toss_site)이 /c/toss/ 카드에 보여도 되는지(Q 11/5): TOSS_API_SITE · 쉐어링크 · 판매 중 · toss_noimg.txt(판매자 요청) 상품 X ·
    맨 위 토스 대가성 문구 · 게시 시점 줄 · 가격 1일 안(글 24시간 안, 또는 1일 안 확인(own_end)에 판매 중·같은 가격 — 넘으면 내림)."""
    if not (TOSS_API_SITE and p.get("tid") and toss_share(p.get("url"))) or p.get("st") in ("out", "gone"):
        return False
    now, v = now or time.time(), TOSSM.get(p["url"])
    v = v if isinstance(v, list) else []
    if {str(p["tid"]), *(str(v[k]) for k in (0, 7) if len(v) > k)} & noimg_ids() or len(v) > 3 and v[3] == "out" or re.search(TAPI_NAME_BLOCK, parse(title_of(p["text"]))[1] or ""):
        return False
    ls = [l.strip() for l in p["text"].split("\n") if l.strip()]
    head = ls[:2] if ls and ls[0].startswith("[광고]") else ls[:1]
    if SHOP_NOTES["toss"] not in head or "게시 시점" not in p["text"]:
        return False
    w = re.match(r"[\d,]+", parse(title_of(p["text"]))[2] or "")
    return now - (calendar.timegm(time.strptime(p["t"][:16], "%Y-%m-%d %H:%M")) - 9 * 3600) < 86400 \
        or bool(w) and len(v) > 5 and v[3] == "ok" and now - (v[2] or 0) < 86400 and v[5] == int(w[0].replace(",", ""))


TOSS_IMG_HOST = "shopping.toss.im"  # 12/4 진우 '토스 상품 조회 네가 직접': Cowork가 쉐어링크 웹에서 읽어 events "img"에 넣는 토스 원본 사진 — https + 이 호스트만(GitHub 서버에서 받힘 12/4 linkcheck 200)


def toss_src(u):
    """토스 원본 사진 주소(https://shopping.toss.im/…) 그대로 / ''."""
    return u if isinstance(u, str) and u.startswith(f"https://{TOSS_IMG_HOST}/") and not re.search(r"[\s\"'<>]", u) else ""


def tev_img(p, ev=None):
    """진우 토스 예약 사진: 그 글 쉐어링크 url의 events img(toss_src) / ''(쉐어링크 아님·없음·다른 호스트)."""
    u = p.get("url") or ""
    return toss_src(((ev if ev is not None else ev_info()).get(u) or {}).get("img")) if toss_share(u) else ""


def toss_imgs(m, now=None):
    """진우 토스 상품 사진 {상품 주소: 썸네일 원본}: hotdeal own_end 상세 확인(seen tossid m[url] — [8] = thumbnailUrl)이 1일 안인 것만 · toss_noimg.txt 상품(tacaId·tacaItemId) X · TOSS_SITE_IMG 끄면 {}."""
    if not TOSS_SITE_IMG or not isinstance(m, dict):
        return {}
    no, now = noimg_ids(), now or time.time()
    return {u: v[8] for u, v in m.items() if isinstance(v, list) and len(v) > 8 and isinstance(v[8], str) and re.fullmatch(r"https://[^\s\"'<>]+", v[8])
            and now - (v[2] or 0) < 86400 and not {str(v[0]), str(v[7])} & no}


def toss_img(p):
    """진우 토스 상품(own · 쉐어링크 웹 링크)만 사진 — 봇 API 상품은 posts.json에 없음(TOSS_SITE False 그대로)."""
    return TIMG.get(p.get("url"), "") if shop_of(p) == "toss" and (p.get("own") or toss_share(p.get("url"))) else ""  # 11/7: 진우 쉐어링크 커뮤니티 토스 딜도(own_end tsite가 확인한 썸네일 원본 — toss_noimg·1일 안 그대로)


IMG_LD = ' onload="this.parentNode.classList.add(\'ld\')" onerror="this.parentNode.classList.remove(\'sk\');this.remove()"'  # 사진 뜨면 반짝임 멈춤(ld) · 못 불러오면 사진 지우고 sk 빼기(아이콘 다시 보임·반짝임 X)


def alt_of(p):
    """11/7 진우 '구글 노출' ②: 상품 사진 alt = 상품명(검색 로봇·화면 낭독 — 사진은 그대로) · 꾸밈 그림(로고·아이콘)은 alt="" 그대로."""
    return html.escape(parse(title_of(p.get("text") or ""))[1] or bundle_of(p) and bundle_head(p) or "상품 사진", quote=True)


def thumb(p, tp=False):
    """썸네일: 품목 파스텔 네모 + 품목 선 아이콘(CAT_ICON), 쿠팡 사진이 있으면 그 위에(contain · 못 불러오면 사진만 지워져 선 아이콘이 보임).
    U'(11/6 진우 '시안대로'): 상품 카드(.g) 사진 칸 = 회색 타일 #F3F4F6 · padding 4px · 쿠팡 사진만 multiply · 뜨기 전 반짝임(sk → 뜨면 ld) — 배지·찜은 사진 밖(card의 .cr2)."""
    if bundle_of(p) and any(x[3] for x in b_items(p)):  # 묶음 = 상품 사진 2×2 + 'N개 묶음'(빈 가방 아이콘 X)
        return ('<div class="im bg sk">' + "".join(f'<img src="{html.escape(x[3])}" alt="{html.escape(x[0], quote=True)}" loading="lazy" decoding="async" referrerpolicy="no-referrer"{IMG_LD}>' for x in [x for x in b_items(p) if x[3]][:4])
                + f'<b class="bn">{len(b_items(p))}개 묶음</b></div>')
    c, u = CAT_META.get(cat_of(p)), site_img(p)
    bg = f' style="--c:{c[3]}"' if c else ""
    if tp and (t := toss_img(p)):  # 토스 사진 = 원본 비율(contain)·섞기 X·위에 배지·글자 X(배지는 사진 밖 .cr2) · 바로 아래 '사진: 토스쇼핑' · src = 토스 주소 그대로
        return (f'<div class="im tim sk"><img src="{html.escape(t)}" alt="{alt_of(p)}" loading="lazy" decoding="async" referrerpolicy="no-referrer"{IMG_LD} style="mix-blend-mode:normal"></div>'  # 11/5 Cowork 17:1x: 토스 사진 = 뒤 아이콘 X·흰 바탕(뜬 뒤 .tim.ld img)·섞기(multiply) X — 인라인 = 쪽마다 다른 .im img 규칙보다 먼저
                f'<p class="pcr">{PHOTO_CREDIT}</p>')
    pic = f'<img src="{html.escape(u)}" alt="{alt_of(p)}" loading="lazy" decoding="async" referrerpolicy="no-referrer"{IMG_LD}>' if u else ""
    return f'<div class="im{" sk" if u else ""}"{bg}>{ci(p)}{pic}</div>'


def price_bits(p, sh):
    """(보이는 가격, 빨강 작은 줄, 회색 줄들): 가격 = 확인 가격(now) 또는 올린 가격 첫 조각, 빨강 = 쿠폰가·와우가·할인(올린 가격 보일 때만)·다른 몰보다 싼 금액·마감, 회색 = 단위가·진열 줄."""
    _, now, note, _, _ = sh
    main, _, _ = parse(title_of(p["text"]))[2].partition("/")
    seg = [s.strip() for s in main.split(" · ") if s.strip()]
    m = now and re.match(r"([\d,]+원)\s*(\S.*)", now)  # '13,910원 쿠폰가' -> 가격 + 빨강 '쿠폰가'(10/24 진우 '가격 800 + 쿠폰·할인 빨강 줄')
    shown = (seg[0] if seg else "") if now is None else m[1] if m else now
    sv = now is None and saving(p["text"])
    ex = (seg[1:] if now is None else [m[2]] if m else []) + ([f"{sv[0]}보다 {sv[1]}↓"] if sv else [])
    toss = shop_of(p) == "toss"
    old = not note and (p.get("own") or toss or p.get("api")) and f'{int(p["t"][5:7])}/{int(p["t"][8:10])}' + (f' {p["t"][11:16]} 게시 시점 가격' if p.get("tid") else " 가격") + ((f' · {p["chk"]} 다시 확인' if p.get("chk") and (sh[4] or sh[0] == 0 and fresh_day({"chk": p["chk"], "t": "0"}, td := time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)))
                                                       >= time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600 - TOSS_HOME_DAYS * 86400))) else "") if toss else " · 지금 가격은 링크에서 확인")  # 11/18 Cowork ②: 🔥도 확인(토스 API 표시 가격 = 목표가 +5% 안 — 가격까지 다시 봄)이 3일 안이면  # 토스 = 1줄(10/24 Cowork — '지금 가격은 링크에서 확인'은 칸 머리 TOSS_LINE 한 번)
    grey = [x for x in (note or old, unit_of(p) if now is None else "") if x]  # 날짜·상태 줄 먼저(픽 줄·검색은 첫 줄만 — 토스 = 게시 시점 표기 필수)
    return shown, ex, grey


def badge(p, sh):
    """카드 왼쪽 위 배지 1개: 🔁 다시 특가·🔥 특가(빨강) · 👍 꾸준템(흰) · ⏳ 대기·일시 품절(어두운) — 커뮤니티 딜은 🔥만."""
    st, rehot = sh[0], sh[4]
    if st == 0:
        return '<b class="bdg f">🔁 다시 특가</b>' if rehot else '<b class="bdg f">🔥 특가</b>'
    if not p.get("own"):
        return ""
    out = next((t for _, t in sh[3] if t.startswith("일시 품절")), "일시 품절")  # 'M/D 확인'까지
    return {1: '<b class="bdg">👍 꾸준템</b>', 2: '<b class="bdg w">⏳ 대기</b>', 3: f'<b class="bdg w">{html.escape(out)}</b>'}.get(st, "")


def card(i, p, sh, more=(), attrs="", plain=False):
    """상품 카드(10/24 진우 개편 A): 흰 r20 · 위 118px 썸네일(+ 배지·♡) · 몰 칩 · 이름 2줄 · 가격 800 17px · 빨강 줄 · 회색 줄. 카드 전체 = 딜 쪽(구매 버튼·왜 골랐나요).
    .g + .like data-i = 찜(LIKE_JS가 카드째 저장)·검색 그대로. sh = shelf 상태, more = 회색 줄 더(행사 쪽 단위가).
    plain = 📉 가격 내려간 쪽(10/24 Cowork C): 상태 배지 X(▼N%만) · 회색 = 'M/D H시 확인' + 대기면 '목표가 N원'."""
    name, (shown, ex, grey) = (bundle_head(p), b_price(p)) if bundle_of(p) else (parse(title_of(p["text"]))[1], price_bits(p, sh))
    end = [f'<div class="ex" data-end="{end_at(p)}">⏰ 오늘 밤 12시 마감</div>'] if any(c == "b2" for c, _ in badges(p)) else []
    ex = ([f"▼ {DROPS[i][0]}% 내림 ({DROPS[i][1]} 기록 대비)"] if i in DROPS else []) + ex  # 📉 같은 구성 내림(10/24 Cowork '카드에서도 바로')
    if plain:
        tg = re.match(r"[\d,]+원", p.get("tgt") or "")
        grey = [x for x in (p.get("chk") and f"{p['chk']} 확인", sh[0] in (1, 2) and tg and f"목표가 {tg[0]}") if x]
    return (f'<article class="g"{attrs}>' + thumb(p, True)  # U': 사진 아래 한 줄 = [몰 칩][배지 칩] … 오른쪽 끝 ♡
            + f'<div class="cr2"><span class="mc">{html.escape(chip_of(p))}</span>{"" if plain else badge(p, sh)}<button class="like" type="button" data-i="{i}" aria-pressed="false" aria-label="{html.escape(name)} 찜">{svg("saved")}</button></div>'
            + (f'<h3><a href="{html.escape(go_url(i, p))}" rel="nofollow sponsored noopener" target="_blank">{html.escape(name)}</a></h3>' if p.get("tid") else f'<h3><a href="{BASE}p/{i}.html">{html.escape(name)}</a></h3>') + (f'<div class="pr">{html.escape(shown)}</div>' if shown else "")
            + "".join(f'<div class="ex">{html.escape(x)}</div>' for x in ex[:2]) + "".join(end) + "".join(f'<div class="u">{html.escape(x)}</div>' for x in [*grey, *(m for m in more if m not in grey)]) + "</article>")


def go_url(i, p):
    """'보기'·구매 버튼 주소: 제휴·쇼핑몰 링크 바로(올리브영 = 딜 쪽 거쳐 — 사이트 규칙), 커뮤니티 원글·주소 없음 = 딜 쪽."""
    u = p.get("url") or ""
    return u if u and not community(u) and urllib.parse.urlsplit(u).netloc not in OY_HOSTS else f"{BASE}p/{i}.html"


def pick_row(n, i, p, sh):
    """오늘의 픽 한 줄: 순위 · 64px 썸네일 · 몰 칩 · 이름 2줄 · 가격 800 18px + 빨강 줄 · 회색 줄 · '보기'(핑크, 몰로 바로)."""
    name = parse(title_of(p["text"]))[1]
    shown, ex, grey = price_bits(p, sh)
    return (f'<li class="pk"><b class="rk">{n}</b>{thumb(p)}<div><span class="mc">{html.escape(chip_of(p))}</span><h3><a href="{BASE}p/{i}.html">{html.escape(name)}</a></h3>'
            + (f'<div class="pr">{html.escape(shown)}</div>' if shown else "") + "".join(f'<div class="ex">{html.escape(x)}</div>' for x in ex[:1])
            + "".join(f'<div class="u">{html.escape(x)}</div>' for x in grey[:1]) + "</div>"
            + f'<a class="go" href="{html.escape(go_url(i, p))}" rel="nofollow {"sponsored " if aff(p.get("url")) else ""}noopener" target="_blank" aria-label="{html.escape(name)} 보러 가기">보기</a></li>')  # 쿠팡 생 주소(딥링크 전 진열 — 10/25) = 제휴 X


def items(posts, days, home=None):
    """사이트 진열 목록 [(i, p, 상태)] = home_pool 전부: 🔥 특가(🔁 다시 특가 먼저) → ⏳ 👍 꾸준템 → ⏳ 대기 → 일시 품절, 같은 단계는 진우 상품 먼저, 그다음 최신(같은 시간대 = 사진 있는 것 먼저)."""
    home = home_pool(posts, days) if home is None else home
    ds = [(i, posts[i]) for i in sorted(home, reverse=True)]
    ds.sort(key=lambda x: (home[x[0]][0], not home[x[0]][4], not x[1].get("own")))
    g = itertools.groupby(((i, p, home[i]) for i, p in ds), key=lambda x: (x[2][0], x[2][4], bool(x[1].get("own")), x[1]["t"][:13]))
    return [x for _, xs in g for x in sorted(xs, key=lambda x: not img_of(x[1]))]  # 같은 단계·같은 시간대(이웃) 안에서 사진 있는 상품 먼저(10/24 Cowork A④ — 날 단위면 새 글이 🔥 줄에서 밀림)


def steady_of(x):
    """👍 꾸준히 주문 들어오는 것(KK② 10/26 — 예전 '꾸준히 팔리는 것'): 진우 상품 중 👍 글(꾸준템 머리)·stdy(own_end — 토스 리뷰·쿠팡 👍), 일시 품절 X."""
    i, p, sh = x
    return p.get("own") and sh[0] != 3 and (p.get("stdy") or icon_of(p["text"]) == "👍")


def wait_order(xs):
    """⏳ 대기 목록: 특가 때 가격과 차이 작은 순(쿠팡·네이버 = 지금 확인가 now / 목표가 tgt, 토스는 지금 가격을 안 써서 뒤 — 👍 먼저, 최신)."""
    won = lambda s: int(re.sub(r"\D", "", (s or "").split("·")[0]) or 0)
    gap = lambda p: won(p.get("now")) / won(p.get("tgt")) if won(p.get("now")) and won(p.get("tgt")) else None
    return sorted(xs, key=lambda x: (gap(x[1]) is None, gap(x[1]) or 0, x[2][0]))


def lists(posts, days, home=None):
    """목록 쪽 {주소 이름: (제목, 한 줄 설명, [(i, p, 상태)], 대가성 몰 문구 키)} — /c/이름/ 20개씩(PER). 빈 목록은 쪽 X(특가·카테고리 쪽은 늘)."""
    it, today = items(posts, days, home), time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    out = {"hot": ("🔥 지금 특가", "핫딜픽이 고른 상품 중 지금 특가 가격대인 것 · 🔁 = 특가 가격으로 다시 돌아온 상품", trust8([x for x in it if x[2][0] == 0], today), ""),
           "steady": ("👍 꾸준히 주문 들어오는 것", "최저가는 아니어도 주문이 꾸준한 것", [(i, p, (1,) + sh[1:]) for i, p, sh in it if steady_of((i, p, sh))], ""),  # 배지 = 👍 꾸준템(흰) — 🔥 칸과 구분
           "wait": ("⏳ 특가 기다리는 상품", "지금은 특가가 아닌 추천 상품 · 특가 때 가격으로 돌아오면 🔁 다시 특가로 올려요", wait_order([x for x in it if x[1].get("own") and x[2][0] in (1, 2)]), "")}
    for k in CAT_META:
        slug, name, emo, _ = CAT_META[k]
        out[slug] = (f"{emo} {name} 특가 모음", f"{name} 특가·핫딜을 매일 골라 정리해요 · 🔥 특가 중인 것 먼저", trust8([x for x in it if cat_of(x[1]) == k], today), "")
    for k, name, emo in MALLS:
        xs = [x for x in it if shop_of(x[1]) == k and (k != "toss" or toss_share(x[1].get("url")))] + (items(posts, days, home_pool(posts, days, ok=tapi_ok)) if k == "toss" and TOSS_API_SITE else [])  # Q: 토스 API 상품 = 토스 몰 쪽만
        out[k] = (f"{emo} {name} 특가 모음", f"{name} 특가만 모았어요", trust8(xs, today, key=(lambda x: (x[2][0], cat_of(x[1]) != "digital")) if k == "naver" else None), k)  # 네이버 = 가전·디지털 먼저(같은 단계 안 — 10/24 진우 v3 ⑥)
    return out


def pick_score(x, recs):
    """오늘의 픽 순서(10/24 진우 '🔁 다시 특가 > 🔥 중 단위가 좋은 것'): 🔁 → 가격이 새것 → 단위가 좋음(최저가 기록 싼 3위 안·30일 최저가·다른 몰보다 쌈) → 진우 상품 → 최신."""
    i, p, sh = x
    low = {r[2] for _, _, rows in recs.values() for r in rows[:3]}
    good = i in low or re.search(r"30일\s*(?:내\s*)?최저가", p["text"]) or saving(p["text"])
    fresh = sh[1] is not None and NOCHK not in (sh[2] or "") or p["t"][:10] >= time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600 - 2 * 86400))  # 지금 가격 확인됨 또는 사흘 안 글(옛 가격만 있는 픽 X)
    m, k = time.gmtime(time.time() + 9 * 3600).tm_mon, season_item(title_of(p["text"]))
    insea = k and not season_off(k, m) and (k != "between" or m in (3, 4, 9, 10, 11))  # 제철(Z +1 — hotdeal season_adj와 같은 달 기준, 철 지난 건 pick_off)
    return (not sh[4], not fresh, not good, not insea, not p.get("own"), not img_of(p), -i)  # 같은 점수 = 제철 -> 사진 있는 것 먼저(10/24 Cowork A④)


PICK_OLD_D = 3  # 오늘의 픽 = 가격 확인(chkt)이나 글이 3일 안


def pick_off(x):
    """픽에서 뺄 상품(Z 10/26): 철 지난 계절 상품(달 기준 — 사이트 진열은 그대로) · 오늘 확인 안 된 토스(게시 시점 가격·1일 원칙 — 10/26 픽의 10/24 토스 가격: 오늘 글도 오늘 API 확인(own_end chk)도 아님)."""
    k = time.gmtime(time.time() + 9 * 3600)
    if max(x[1].get("chkt") or "", x[1].get("t") or "")[:10] < time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600 - PICK_OLD_D * 86400)):  # 12/22 진우 '오래된 가격 거르기': 확인도 글도 3일 넘음(10/25 가격이 12/22 픽에)
        return True
    return season_off(season_item(title_of(x[1]["text"])), k.tm_mon) or shop_of(x[1]) == "toss" and x[1]["t"][:10] != time.strftime("%Y-%m-%d", k) \
        and not (x[1].get("chk") or "").startswith(f"{k.tm_mon}/{k.tm_mday} ") \
        or ev_old(x[1], k)


PICK_EVENT = r"체험(?!팩)|이벤트|응모|추첨"  # Y-3(10/26 픽 '유순 센텔라 크림 100원(10/25 21시 글)'): 이벤트·체험가 = 그날 지나면(오늘 확인 없으면) 픽 X


def ev_old(p, k):
    """이벤트·체험가 글(이름에 체험·이벤트·응모·추첨 또는 1,000원 안 가격)이 어제 이전 글(KST 날짜 — 24시간 넘은 것 + 어제 밤 글도: 픽은 아침에 고정)이고 오늘 확인(chk)도 없음 -> True (k = 지금 KST struct_time)."""
    t = p.get("t") or ""
    if t[:10] >= time.strftime("%Y-%m-%d", k) or (p.get("chk") or "").startswith(f"{k.tm_mon}/{k.tm_mday} "):
        return False
    _, name, price = parse(title_of(p["text"]))
    w = re.search(r"(\d[\d,.]*)\s*원", price or "")  # '31.170원' = 31,170원(점으로 쓴 글)
    return bool(re.search(PICK_EVENT, name or "") or w and int(re.sub(r"[,.]", "", w[1])) < 1000)


def choose_picks(it, recs, n=PICK_N, avoid=()):
    """🔥 상품에서 n개: 몰 섞기(쿠팡·토스·네이버 한 개씩 먼저 — 가격 새것만, 모자라면 순서대로). avoid = 전날 픽 주소(하루 1번 바뀜 — 다른 후보가 모자랄 때만 다시)."""
    key = lambda x: (x[1].get("url") in avoid, pick_score(x, recs))
    it = [x for x in it if not pick_off(x)]
    cand = sorted((x for x in it if x[2][0] == 0 and x[1].get("own") and aff(x[1].get("url"))), key=key) or sorted((x for x in it if x[2][0] == 0 and not x[1].get("own")), key=key)  # 진우 상품 = 제휴 링크만(쿠팡 생 주소 진열 X — 픽 = Threads '🎯 오늘의 픽'에도 나감, 10/25 리뷰)
    out, malls = [], set()
    for x in cand:
        if len(out) < n and shop_of(x[1]) not in malls and not pick_score(x, recs)[1]:  # 몰 섞기는 가격이 새것끼리만(옛 가격 몰 상품을 억지로 X)
            out.append(x)
            malls.add(shop_of(x[1]))
    return (out + [x for x in cand if x not in out])[:n]


def today_picks(posts, it, recs, out):
    """오늘의 픽 (날짜, [(i, p, 상태)]): docs/today/picks.json에 날짜마다 1번 고정(PICK_HOUR 뒤 첫 빌드) — 그 전엔 가장 최근 날짜 것.
    그날 안에 진열에서 빠지거나 일시 품절이 된 픽은 그 자리를 다음 후보로(저장은 그대로)."""
    kst = time.gmtime(time.time() + 9 * 3600)
    today, f = time.strftime("%Y-%m-%d", kst), f"{out}/{PICKS}"
    try:
        saved = json.load(open(f))
    except (OSError, ValueError):
        saved = {}
    by = {x[0]: x for x in it}
    prev = max((d for d in saved if d < today), default=None)
    avoid = {posts[i].get("url") for i in saved.get(prev, []) if i < len(posts)} - {None}
    if today not in saved and kst.tm_hour >= PICK_HOUR and (ch := choose_picks(it, recs, avoid=avoid)):
        saved[today] = [x[0] for x in ch]
        os.makedirs(os.path.dirname(f), exist_ok=True)
        json.dump(saved, open(f, "w"))
    day = max((d for d in saved if d <= today), default=None)
    if not day:
        return None, []
    keep = [by[i] for i in saved[day] if i in by and by[i][2][0] != 3 and not pick_off(by[i])]
    return day, (keep + [x for x in choose_picks(it, recs, PICK_N + len(keep), avoid) if x not in keep])[:PICK_N]  # 10시 전(전날 픽)도 빠진 자리 채움 — 날짜 쪽은 저장 목록대로(build)


def pick_section(day, ps, page=False):
    """오늘의 픽 칸(핑크 — 10/24 진우 'A 기본 + B 포인트'): 'TODAY'S PICK · M/D' + '고민은 줄이고, 오늘은 이 3개만 보세요' + 3줄. 날짜 쪽 링크."""
    if not ps:
        return ""
    md = f"{int(day[5:7])}/{int(day[8:10])}"
    return (f'<section class="tp" id="pick" aria-labelledby="tph"><div class="k">TODAY\'S PICK · {md}</div><h2 id="tph">고민은 줄이고, 오늘은 이 {len(ps)}개만 보세요</h2>'
            f'<p class="d">특가 중인 것 중 단위가격 좋은 것·다시 특가로 돌아온 것을 몰마다 골랐어요</p><ol style="list-style:none;margin:0;padding:0">'
            + "".join(pick_row(n, i, p, sh) for n, (i, p, sh) in enumerate(ps, 1)) + "</ol>" + (f'<p class="pn">{TOSS_LINE}</p>' if any(shop_of(p) == "toss" for _, p, _ in ps) else "")
            + (lambda n: f'<p class="pn">{n}</p>' if n else "")(" ".join(dict.fromkeys(SHOP_NOTES[shop_of(p)] for _, p, _ in ps if shop_of(p) in SHOP_NOTES and aff(p.get("url")))))  # '보기'가 몰로 바로 -> 바로 아래 그 몰 대가성 문구 그대로(옛 홈 = 몰 칸 맨 위) — 맨 위 회색 덩어리는 사이트 공통 1개 그대로
            + ("" if page else f'<a class="u" style="display:block;padding:4px 0 10px;text-align:right;text-decoration:none" href="{BASE}today/{day}/">{md} 오늘의 픽 쪽 →</a>') + "</section>")


def tiles(keys=TILES, six=False):
    """카테고리 타일(4×2, 옆으로 밀기 X): 흰 r18 + 40px 파스텔 네모 이모지 -> /c/slug/ · six = 2줄(칸 13개 = 7칸씩 — 10/26 자동차 칸 뒤 3줄째 1개 X)."""
    return (f'<nav class="tiles{" t6" if six else ""}"' + (f' style="--n:{-(-len(keys) // 2)}"' if six else "") + ' aria-label="카테고리">' + "".join(f'<a class="tile" href="{c_url(CAT_META[k][0])}"><i style="--c:{CAT_META[k][3]}" aria-hidden="true">{CAT_META[k][2]}</i>{CAT_META[k][1].split("·")[0].split()[0]}</a>'
                                                              for k in keys) + "</nav>")


def top4(sid, slug, head, xs, skip=()):
    """홈 섹션: TOP 4(2×2) + '… 전체 보기 →' 큰 버튼. skip = 바로 위 오늘의 픽 글 번호(같은 상품 두 번 X — 개수는 전체)."""
    return "" if not xs else (f'<section class="sec" id="{sid}" aria-labelledby="{sid}h"><h2 id="{sid}h">{head}<small>{len(xs)}개</small></h2><div class="cards">'
                   + "".join(card(i, p, sh) for i, p, sh in [x for x in xs if x[0] not in skip][:4]) + f'</div><a class="all" href="{c_url(slug)}">{head.split(" ", 1)[1]} 전체 보기 →</a></section>')


def chips_html(cur):
    """목록 쪽 칩(링크): 상태(특가·꾸준템·대기) · 품목 12칸 · 몰 3곳 — 몰 구분은 탭 대신 칩으로(10/24 진우)."""
    ks = [("coupang", "🚀 쿠팡 모음"), ("toss", "💙 토스 모음")] + [("hot", "🔥 특가"), ("steady", "👍 꾸준템"), ("wait", "⏳ 대기")] + [(m[0], f"{m[2]} {m[1]}") for m in CAT_META.values()] \
        + [(k, f"{e} {n}") for k, n, e in MALLS if k not in ("coupang", "toss")]  # 11/5 진우 O: 쿠팡·토스 모음 = 줄 맨 앞
    return ('<nav class="chips" aria-label="목록">' + "".join(f'<a href="{c_url(s)}"' + (' aria-current="page"' if s == cur else "") + f">{t}</a>" for s, t in ks) + "</nav>"
            + "<script>(function(a){if(a)a.parentNode.scrollLeft=a.offsetLeft-16})(document.querySelector('.chips [aria-current]'))</script>" * bool(cur))  # 옆으로 밀기 한 줄 — 지금 칸이 보이게


EV_KINDS = (("쌀", r"쌀|현미|찹쌀|잡곡"), ("수산", r"새우|꽃게|홍게|대게|킹크랩|갈치|고등어|오징어|굴비|조기|전복|굴(?=[\s\d(]|$)|연어|광어|대하|낙지|문어|멸치|과메기|꼬막|홍합|가리비|생선"),
            ("고구마·땅콩", r"고구마|감자|땅콩|밤(?=[\s\d(]|$)|호두|잣(?=[\s\d(]|$)|견과"), ("김·김장", r"김(?=[\s\d,()]|$)|김장|절임배추|배추|무(?=[\s\d(]|$)|고춧가루|젓갈|표고|버섯"),
            ("과일", r"감귤|귤(?=[\s\d(]|$)|사과|배(?=[\s\d(]|$)|샤인머스[캣켓]|포도|단감|홍시|키위|딸기|한라봉|레드향|천혜향|곶감|자두|복숭아|참외|수박|멜론"))  # 행사 쪽 소제목(이 순서로 찾음 — 배추·꿀밤고구마가 과일로 안 가게)
EV_ORDER = ("쌀", "과일", "고구마·땅콩", "수산", "김·김장")  # 쪽 순서(10/24 Cowork) — 못 찾은 것 = '그 밖'(맨 뒤), events "kind"가 있으면 그것
MALL_KO = {"coupang": "쿠팡", "toss": "토스", "naver": "네이버"}
MICONS = set()  # V: out/icons/mall/에 있는 몰 로고(build가 채움 — 봇 mall_icons가 공식 앱 아이콘·파비콘을 1번 받아 둠)


def mall_logo(k, cls="lw"):
    """몰 로고(V 10/26 Cowork): 흰 동그라미 안 + 여백(그림 64% · 네이버 N = 44%(W — 토스 그림과 눈으로 같은 크기) — 자르기·늘리기·색 바꾸기 X, object-fit contain) · alt = 몰 이름(늘 옆에 몰 글자가 있어 감싼 칸은 aria-hidden — 화면 읽기 두 번 X).
    네이버 = si/naver.svg 모양 그대로 + 브랜드 색 #03C75A · 쿠팡·토스 = icons/mall/<몰>.png · 없으면 지금 이모지(🚀·💙)를 같은 흰 동그라미에(W — 쇼핑몰 흰 동그라미 묶음)."""
    nm = MALL_KO[k]
    if k == "naver":
        d = re.search(r'<path d="([^"]+)"', open(f"{SI_DIR}/naver.svg").read())[1]
        return f'<i class="{cls}" aria-hidden="true"><svg viewBox="0 0 24 24" role="img" aria-label="{nm}"><path fill="#03C75A" d="{d}"/></svg></i>'
    return f'<i class="{cls}" aria-hidden="true">' + (f'<img src="/icons/mall/{k}.png" alt="{nm}">' if k in MICONS else {e: x for e, _, x in MALLS}[k]) + "</i>"


def mall_label(k, n):
    """'🚀 쿠팡' -> 흰 동그라미(로고·없으면 이모지) + '쿠팡'(글자 그대로)."""
    return mall_logo(k) + n.split(" ", 1)[1]


def ev_day(u, today):
    """events until -> 'YYYY-MM-DD'(없는 날짜·다른 모양 = '' — 손으로 쓴 값 하나가 빌드를 멈추거나 행사 전체를 내리지 않게) · 'M/D'·'~10/25' = 올해."""
    m = re.fullmatch(r"~?\s*(?:(\d{4})[-/.])?(\d{1,2})[-/.](\d{1,2})", str(u or "").strip()[:16].split(" ")[0])
    d = m and f"{m[1] or today[:4]}-{int(m[2]):02d}-{int(m[3]):02d}"
    try:
        return d if d and time.strptime(d, "%Y-%m-%d") else ""
    except ValueError:
        return ""


def events_on(it, today):
    """진행 중 기획전(10/24 Cowork '기획전 = 배너 + 행사 쪽' — 진우 '홈을 도배하지 말고 배너로'): events "tag"(정품 X)마다 마감 = 그 tag 항목 중 가장 늦은 "until"(YYYY-MM-DD) ≥ 오늘이고
    진열 중인 상품(같은 url) 1개↑ -> [{"tag", "slug", "until", "chk", "mall", "urls": {url: kind}, "xs": [(i, p, 상태)]}] 마감 빠른 순. until 없는 tag = 행사 아님(배너 X).
    slug = events "slug"(영문 소문자·숫자·-) 또는 tag 해시('e' + 6자 — 같은 tag면 늘 같은 주소)."""
    evs, gs = ev_list(), {}
    for e in evs if isinstance(evs, list) else []:
        if isinstance(e, dict) and isinstance(e.get("tag"), str) and e["tag"].strip() and e["tag"] != "정품" and isinstance(e.get("url"), str):
            g = gs.setdefault(e["tag"], {"tag": e["tag"].strip(), "until": "", "chk": "", "slug": "", "urls": {}})
            g["until"], g["chk"] = max(g["until"], ev_day(e.get("until"), today)), max(g["chk"], str(e.get("chk") or "")[:16])
            g["slug"] = g["slug"] or (e["slug"] if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", str(e.get("slug") or "")) else "")
            g["urls"][e["url"]] = str(e.get("kind") or g["urls"].get(e["url"]) or "")
    try:
        days = {d.get("tag"): d for d in json.load(open(DAYS_JSON, encoding="utf-8")) if isinstance(d, dict)}
    except (OSError, ValueError, TypeError):
        days = {}
    out = []  # 11/18 진우: 행사 이름(ev_title — {n}·{mall})·고르는 기준 줄 끔(ev_rule False) = days.json 그 tag 줄
    for g in gs.values():
        g.update(title=str(days.get(g["tag"], {}).get("ev_title") or ""), rule=days.get(g["tag"], {}).get("ev_rule", True) is not False)
        xs = [x for x in it if x[1].get("url") in g["urls"]]
        if xs and g["until"] >= today:
            ms = {shop_of(p) for _, p, _ in xs}
            out.append({**g, "slug": g["slug"] or "e" + hashlib.md5(g["tag"].encode()).hexdigest()[:6], "xs": xs, "mall": MALL_KO.get(ms.pop(), "") if len(ms) == 1 else ""})
    return sorted(out, key=lambda g: (g["until"], g["tag"]))


def ev_n(g):
    """행사 상품 수(일시 품절 뺌)."""
    return sum(x[2][0] != 3 for x in g["xs"])


def ev_name(g):
    """'쿠팡 햇상품 기획전'(상품이 한 몰이면 몰 이름 앞에 — tag에 이미 있으면 그대로) · days.json ev_title 있으면 그 이름('블프 시즌 · 핫딜픽이 고른 쿠팡 {n}개' — 11/18 공식 행사처럼 읽히지 않게)."""
    if g.get("title"):
        return g["title"].replace("{n}", str(ev_n(g))).replace("{mall}", g["mall"])
    return g["tag"] if not g["mall"] or g["tag"].startswith(g["mall"]) else f"{g['mall']} {g['tag']}"


EV_JS = """<script>(function(){var b=document.querySelector('.evb'),s=b&&b.querySelector('.evs'),n=b&&b.querySelector('.evn span');if(!s||!n)return;var k=s.children.length,p=0,cur=function(){return Math.round(s.scrollLeft/(s.clientWidth||1))};
s.addEventListener('scroll',function(){n.textContent=Math.min(k,cur()+1)},{passive:true});['pointerdown','touchstart','focusin','mouseenter'].forEach(function(e){b.addEventListener(e,function(){p=1},{passive:true})});
if(!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches))setInterval(function(){if(!p&&!document.hidden)s.scrollTo({left:(cur()+1)%k*s.clientWidth,behavior:'smooth'})},4000)})()</script>"""  # 기획전 넘김: 4초마다 다음(손대면·포커스·숨은 탭·움직임 줄이기 = 멈춤) · 밀면 '1/3' 따라감


def ev_banner(evs):
    """홈 기획전 넘김 배너(포털형 2차 ② — 헤더 바로 아래 84px, 행사마다 1장 → e/slug.html · 2개↑ = 4초 넘김 + '1/3'): '🎉 쿠팡 햇상품 기획전' / '핫딜픽이 고른 N개 · ~M/D' + '보기 →'.
    클릭 = GoatCounter 이벤트 'banner/slug'(GC_JS) — 팝업은 X(10/24 Cowork: 모바일 첫 화면 가리면 이탈↑·구글 '방해되는 전면 광고') · 아래쪽 띠 줄은 없음(진우 v3 ①)."""
    md = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    return "" if not evs else ('<nav class="evb" aria-label="기획전"><div class="evs">' + "".join(
        f'<a class="ev" href="{BASE}e/{g["slug"]}.html" data-ev="{g["slug"]}"><span class="em" aria-hidden="true">🎉</span><span class="tx"><b>{html.escape(ev_name(g))}</b>'
        f'<small>{"" if g.get("title") else f"핫딜픽이 고른 {ev_n(g)}개 · "}~{md(g["until"])}</small></span><span class="go">보기 →</span></a>' for g in evs) + "</div>"  # ev_title = 개수 이미 들어 있음(겹침 X)
        + (f'<b class="evn" aria-hidden="true"><span>1</span>/{len(evs)}</b></nav>{EV_JS}' if len(evs) > 1 else "</nav>"))


PROMO_LP_NOTE = "이 포스팅은 제휴마케팅이 포함된 광고로 커미션을 지급 받습니다."  # 링크프라이스 머천트 문구 그대로(hotdeal.AFF_NOTE — 셀프체크로 맞춤)
PROMO_OY_NOTE = "이 포스팅은 올리브영 쇼핑 큐레이터 활동의 일환으로, 구매 시 일정 금액의 수수료를 제공받습니다."  # hotdeal.OY_NOTE 그대로
PROMOS, PROMO_LINKS, PROMO_SOON, PROMO_PAST = "promos.json", "promo_links.json", 7, 3  # 쇼핑몰 기획전(10/25 진우 '스스로 여러 기획전 찾아서 깔끔하고 이쁘게' — Cowork 매일 17:30 기사 근거) · 봇이 만든 링크프라이스 딥링크(hotdeal.promo_links) · 홈 띠 '곧 시작' = 7일 안 · /events/ 지난 행사 3개
MALL_C = {"coupang": ("#D9402A", "#fff", "#C2362A", "쿠"), "11st": ("#E8264A", "#fff", "#D11F40", "11"), "ssg": ("#FFC72C", "#14161B", "#8A6200", "S"), "gmarket": ("#13924A", "#fff", "#0F7A3D", "G"),
          "auction": ("#E51E25", "#fff", "#C8191F", "A"), "lotteon": ("#E3262E", "#fff", "#C8202A", "L"), "oliveyoung": ("#7FB82E", "#14161B", "#4E7A12", "올"), "emart": ("#FFC72C", "#14161B", "#8A6200", "e")}  # 몰 색(바탕·바탕 위 글자·연한 바탕 위 글자·로고 없을 때 글자) — 10/25 Cowork 토큰 · 모르는 몰 = 회색
PROMO_DATE = r"\d{4}-\d{2}-\d{2}"


GB_PROMO = {"id": "goldbox", "mall": "coupang", "mall_name": "쿠팡", "name": "⏰ 골드박스", "benefit": "매일 바뀌는 쿠팡 특가", "when": "매일", "line": "매일 오전 7시 · 단 하루 특가"}  # 10/30 진우 '골드박스 어디 갔는지 안 보인다' → 기획전 맨 앞 고정 카드(코드 고정 — promos.json·끝남·D-n 규칙 밖 · 링크 = GOLDBOX · 시간 약속 문구 X)


PROMO_STYLE = "card"  # 홈 '지금 하는 기획전' 모양(10/30 진우 '지금대로 버전과 네이버 시안 둘 다 남겨두고 우리가 선택 가능하게' → '지금이 네이버형보다 나아 보인다' = 기본 card): 'nv' = 네이버형(화면 폭 한 장씩 · 4초 자동 넘김 · 알약 '❚❚ 1 / N') | 'card' = 카드형(250px 칸 옆으로 밀기 + 점)
NV_PROMO = (f"{BASE}c/naver/?ref=promo", "핫딜픽 네이버 특가 보기 →")  # 10/30 Cowork: 네이버 행사(진열 상품 없음) = 핫딜픽 네이버 특가 쪽(naver.me 쇼핑커넥트 링크) — 네이버 쇼핑 홈은 수익 길 X


PROMOS_AUTO = "promos_auto.json"  # 11/23 진우 '기획전 자동으로' — 봇 hotdeal.cp_events가 고른 행사(쿠팡 + 제휴 몰) · promos.json 꼴


def promo_key(name):
    """같은 행사 견주기용 이름: 공백·기호·연도·몰 이름·흔한 말(기획전·행사·세일…) 뺌."""
    n = re.sub(r"20\d\d년?|\d{2}년|쿠팡|[Gg]마켓|지마켓|옥션|롯데온|이마트몰|올리브영|기획전|행사|세일|이벤트|프로모션|특가|할인", "", str(name or ""))
    return re.sub(r"[^0-9A-Za-z가-힣]", "", n).lower()


def promo_same(a, b):
    """같은 행사 = 몰 같고 이름이 비슷(한쪽이 다른 쪽에 들어 있음 · 비슷한 정도 0.6↑)."""
    x, y = promo_key(a.get("name")), promo_key(b.get("name"))
    return a.get("mall") == b.get("mall") and bool(x and y) and (x in y or y in x or difflib.SequenceMatcher(None, x, y).ratio() >= 0.6)


def promo_raw(today=None):
    """promos.json(Cowork) + promos_auto.json(봇 — 11/23) 항목 · 같은 행사 = promos.json 쪽만(Cowork 문구 안 덮음)·자동끼리도 1번 · 자동 = 끝난 지 PROMO_PAST일 넘으면 X · 깨진 파일 = 없음."""
    def rd(f):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            return []
        return [p for p in (d.get("promos") if isinstance(d, dict) and isinstance(d.get("promos"), list) else []) if isinstance(p, dict)]
    today = today or time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    cut, out = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - PROMO_PAST * 86400)), rd(PROMOS)
    for p in rd(PROMOS_AUTO):
        if isinstance(p.get("end"), str) and p["end"] >= cut and not any(promo_same(q, p) for q in out):
            out.append(p)
    return out


def promo_list(today):
    """promos.json + promos_auto.json(promo_raw) -> [(항목, 상태, 첫날)] 상태 순(오늘 마감 'end' → 진행 중 'on'(사전 행사 중도) → 곧 시작 'soon' → 지난 'past'). 깨진 파일 = [](칸 숨김) · 모양이 틀린 항목 = 뺌
    (HTML·주소·파일 이름에 들어가는 값: id·mall = 영문 소문자·숫자, 주소 = https, 색 = #hex, 날짜 = YYYY-MM-DD)."""
    def day(v):  # 형식 + 진짜 날짜(11-31 = 뺌 — 빌드가 멈추면 그 실행 게시가 다음 실행에 또 나감)
        try:
            return v is None or isinstance(v, str) and re.fullmatch(PROMO_DATE, v) and time.strptime(v, "%Y-%m-%d")
        except ValueError:
            return False
    https = lambda v: v is None or isinstance(v, str) and v.startswith("https://") and not re.search(r"\s", v)
    out = []
    for p in promo_raw(today):
        if not (isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("mall"), str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", p["id"]) and re.fullmatch(r"[a-z0-9]{1,20}", p["mall"])  # 숫자 id·mall = 뺌(정렬·글자 자르기에서 빌드가 멈춤 — 10/25 리뷰)
                and isinstance(p.get("name"), str) and p["name"].strip() and day(p.get("start")) and day(p.get("end")) and https(p.get("url"))
                and (p.get("pre") is None or isinstance(p["pre"], dict) and day(p["pre"].get("start")) and day(p["pre"].get("end")))
                and (p.get("cta") is None or isinstance(p["cta"], dict) and https(p["cta"].get("href"))) and (p.get("color") is None or re.fullmatch(r"#[0-9A-Fa-f]{6}", str(p["color"])))
                and all(p.get(k) is None or isinstance(p[k], str) for k in ("tag", "kw", "mall_name", "sub", "benefit")) and (p.get("cta") is None or p["cta"].get("text") is None or isinstance(p["cta"]["text"], str))):
            continue
        first = (p.get("pre") or {}).get("start") if promo_pre(p, today) else p.get("start")
        st = "past" if p.get("end") and p["end"] < today else "end" if p.get("end") == today else "soon" if first and first > today else "on"
        out.append((p, st, first or ""))
    rank = {"end": 0, "on": 1, "soon": 2, "past": 3}
    return sorted(out, key=lambda x: (rank[x[1]], x[2] if x[1] == "soon" else "", (x[0].get("end") or "9999") if x[1] != "past" else "", x[0]["id"]))


def promo_pre(p, today):
    """사전 행사가 아직 남음(끝나지 않았고 본 행사 전) — 끝난 사전 행사 = 본 행사 첫날까지 '곧 시작'(10/25 리뷰)."""
    pre = p.get("pre") or {}
    return bool(pre.get("start")) and not (pre.get("end") and pre["end"] < today) and not (p.get("start") and p["start"] <= today)


def promo_span(a, b, short=False):
    """기간 글자: '11.1–11.11' · '10.12~'(끝 미발표) · '~10.25' · short = 같은 달이면 '10.26–31'(사전 행사)."""
    md = lambda d: f"{int(d[5:7])}.{int(d[8:10])}"
    return (f"{md(a)}–{int(b[8:10]) if short and a[:7] == b[:7] else md(b)}" if a and b else f"{md(a)}~" if a else f"~{md(b)}" if b else "")


def promo_chip(p, st, today):
    """상태 칩: 오늘 마감(빨강) · 진행 중/사전 행사 중(연두) · D-n(검정 — 첫날까지)."""
    if st == "soon":
        return f'<b class="pvs soon">D-{promo_days(today, (p.get("pre") or {}).get("start") if promo_pre(p, today) else p["start"])}</b>'
    return {"end": '<b class="pvs end">오늘 마감</b>', "past": '<b class="pvs past">끝남</b>'}.get(st) or \
        f'<b class="pvs on">{"사전 행사 중" if promo_pre(p, today) else "진행 중"}</b>'


def promo_days(a, b):
    """a -> b 날 수(YYYY-MM-DD)."""
    return (calendar.timegm(time.strptime(b, "%Y-%m-%d")) - calendar.timegm(time.strptime(a, "%Y-%m-%d"))) // 86400


def promo_mall(p, icons):
    """(style 변수, 로고 HTML, 몰 이름): 로고 = docs/icons/mall/<몰>.png(봇이 1번 받아 둠 — 바깥 주소 실시간 X), 없으면 흰 칸에 몰 글자."""
    c, fg, tx, ch = MALL_C.get(p["mall"], ("#4B5563", "#fff", "#4B5563", (p.get("mall_name") or p["mall"])[:1]))
    if p.get("color"):
        c, fg, tx = p["color"], "#fff", p["color"]
    sty = f"--m:{c};--mf:{fg};--mt:{tx}" + (";--mb:#FFF8E3" if p["mall"] in ("ssg", "emart") and not p.get("color") else "")
    mn = str(p.get("mall_name") or p["mall"]).strip()
    lg = f'<img src="/icons/mall/{p["mall"]}.png" width="12" height="12" alt="{html.escape(mn)}">' if p["mall"] in icons else html.escape(ch)  # V: 흰 동그라미 · alt = 몰 이름
    name = " ".join(x for x in (mn, str(p.get("sub") or "").strip()) if x)
    return sty, f'<i class="mlg" aria-hidden="true">{lg}</i>', name  # 옆에 몰 이름 글자 = 화면 읽기 1번


def promo_goods(p, it, tagged):
    """그 행사 상품(일시 품절 뺌 · it = 사이트 진열 = site_ok만): tag = events·posts 그 tag 상품 + kw = 이름에 검색어 낱말이 다 든 진열 상품(둘 다 있으면 합침 — AA 쿠가세)."""
    us = tagged.get(str(p["tag"]), set()) if p.get("tag") else set()
    kw = p["kw"].split() if isinstance(p.get("kw"), str) else []
    return [x for x in it if x[2][0] != 3 and (x[1].get("url") in us or kw and all(k in parse(title_of(x[1]["text"]))[1] for k in kw))]


def promo_go(p, xs, slugs, links, past=False):
    """(주소, rel·target 붙일 바깥 링크?): tag 상품 = 행사 쪽(e/slug.html) · kw 상품 = 홈 검색(?q=) · 아니면 행사 주소(url·cta.href)를 봇이 링크프라이스 딥링크로 바꾼 것(promo_links.json),
    아직·실패면 몰 홈 그대로(수수료 길이 있는 몰 = SITE_KEEP_HOSTS — 10/25 20:3x 최종 규칙 ②) · 그 밖(11번가 등) = ('', False)."""
    if xs and p.get("tag") in slugs:
        return f"{BASE}e/{slugs[p['tag']]}.html", False
    q = p.get("kw") if past else p.get("tag") or p.get("kw")  # 행사 쪽 없는 tag = tag 낱말 홈 검색(search_index가 행사 상품에 tag 낱말 — kw 상품까지) · 지난 행사 = kw만(tag 낱말은 검색에 X)
    if xs and q:
        return f"{BASE}?q={urllib.parse.quote(q)}", False
    if p.get("mall") == "naver":
        return NV_PROMO[0], False
    us = [u for u in (p.get("url"), (p.get("cta") or {}).get("href")) if u]
    if p.get("mall") == "coupang" and not us and not past:  # 11/23 쿠팡 행사는 주소 없이 옴(promos.json·자동 수집 모두) → 쿠팡 홈 파트너스 링크(텔레그램 행사 글 버튼과 같은 길) — 없으면 카드가 숨겨졌음
        return CP_HOME, True
    v = next((links[u] for u in us if isinstance(links.get(u), str) and links[u].startswith(("https://", "http://")) and aff(links[u])), "") or next((u for u in us if aff(u) or keep_host(u)), "")
    return (v, True) if v else ("", False)


PROMO_MALL_RANK = {"coupang": 0, "toss": 1, "naver": 2, "oliveyoung": 3, "gmarket": 4, "auction": 4, "lotteon": 4, "emart": 4, "ssg": 4}  # 10/30 진우 '우리가 수익이 먼저 나는 걸 앞에' — 골드박스 고정 카드 다음 몰 순서(링크프라이스 몰 = 4 · 그 밖 = 뒤)


def promo_shown(ps, it, tagged, links):
    """사이트에 보일 행사 = 진열 상품(tag·kw)이 있거나 행사 주소가 제휴 링크·수수료 길이 있는 몰(promo_go) — 수수료 길이 없는 몰만 있는 행사 = 숨김.
    순서(홈 띠·/events/ 같이) = 수익 길 있음(진열 상품 또는 제휴 링크 — 몰 홈으로만 가는 카드 = 맨 뒤) → 몰 순서(PROMO_MALL_RANK) → 같은 몰 안 = 상태 순(promo_list 그대로)."""
    out = []
    for x in ps:
        goods, go = promo_goods(x[0], it, tagged), promo_go(x[0], [], {}, links, x[1] == "past")[0]
        if goods or go:
            out.append((not (goods or aff(go) or go.startswith(BASE)), PROMO_MALL_RANK.get(x[0]["mall"], 9), len(out), x))  # 핫딜픽 쪽(e/·검색·네이버 특가) = 수익 길 O
    return [x for *_, x in sorted(out, key=lambda y: y[:3])]


def promo_a(href, ext, gc, inner, cls, extra=""):
    """링크: 바깥 = 새 창 + nofollow(제휴 링크면 sponsored) · GoatCounter 이벤트 promo/<id>(GC_JS data-gc)."""
    rel = f' rel="nofollow {"sponsored " if aff(href) else ""}noopener" target="_blank"' if ext else ""
    return f'<a class="{cls}" href="{html.escape(href)}"{rel} data-gc="{gc}"{extra}>{inner}</a>'


def promo_won(x):
    m = re.search(r"[\d,]+원", price_bits(x[1], x[2])[0] or "")
    return m[0] if m else ""


CAL_ON, CAL_FILE, CAL_DIR = True, "calendar.ics", "cal"  # 11/16 진우 쇼핑 달력('📅 캘린더 넣기'): docs/calendar.ics(구독) + docs/cal/<행사 id>.ics(하나씩) + /events/ 구독 버튼 · 카드 '📅 추가' · False = 예전 쪽


def ics_esc(s):
    """iCalendar 글자 칸 이스케이프(RFC 5545 — 역슬래시·;·,·줄바꿈)."""
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics_fold(line):
    """75바이트 넘는 줄 = 접기(이어지는 줄은 공백 1칸 + 74바이트 · UTF-8 글자 중간 X)."""
    b, out = line.encode(), []
    while len(b) > (75 if not out else 74):
        cut = 75 if not out else 74
        while b[cut] & 0xC0 == 0x80:
            cut -= 1
        out.append(b[:cut].decode())
        b = b[cut:]
    return "\r\n ".join(out + [b.decode()])


def promo_cal(p):
    """행사 -> (요약 '몰 행사명', 첫날 'YYYYMMDD', 끝 다음 날(종일 일정 DTEND), 설명) · start 없음 = 마감일 하루 · end 없음 = 첫날 하루."""
    s = p.get("start") or p.get("end")
    e = p.get("end") or s
    nxt = time.strftime("%Y%m%d", time.gmtime(calendar.timegm(time.strptime(e, "%Y-%m-%d")) + 86400))
    summ = f"{(p.get('mall_name') or p['mall']).split(' · ')[0]} {p['name'].strip()}"
    return summ, s.replace("-", ""), nxt, " · ".join(x for x in (str(p.get("benefit") or "").strip(), "기간·혜택은 기사 기준이라 바뀔 수 있어요", f"{BASE}events/#{p['id']}") if x)


def calendar_ics(ps, stamp, name="핫딜픽 쇼핑 달력"):
    """행사들 -> .ics(VCALENDAR) 글자: UID = 행사 id · 종일 기간 일정(시작~끝) · 시작 전날 저녁 6시 알림(VALARM -PT6H · start 없는 행사 = 마감 전날) · 골드박스 X(부르는 쪽 — promos.json만) · CRLF·75바이트 접기."""
    ls = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//hotdealpick.kr//shopping calendar//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{ics_esc(name)}", "X-WR-TIMEZONE:Asia/Seoul",
          "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    for p in ps:
        summ, a, b, desc = promo_cal(p)
        ls += ["BEGIN:VEVENT", f"UID:{p['id']}@hotdealpick.kr", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{a}", f"DTEND;VALUE=DATE:{b}", f"SUMMARY:{ics_esc(summ)}", f"DESCRIPTION:{ics_esc(desc)}",
               f"URL:{BASE}events/#{p['id']}", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{ics_esc(summ + (' 내일 시작' if p.get('start') else ' 내일 마감'))}", "TRIGGER:-PT6H", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(ics_fold(l) for l in ls + ["END:VCALENDAR"]) + "\r\n"


def gcal_add(p):
    """구글 캘린더 '일정 만들기' 링크(그 행사 하나 — 종일 기간)."""
    summ, a, b, desc = promo_cal(p)
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode({"action": "TEMPLATE", "text": summ, "dates": f"{a}/{b}", "details": desc})


CAL_WEBCAL = "webcal://" + BASE.split("://", 1)[1] + CAL_FILE
CAL_BTNS = (f'<div class="calb" style="display:flex;flex-wrap:wrap;gap:8px;margin:10px 0"><a class="btn2" href="{CAL_WEBCAL}" data-gc="cal/webcal">📅 아이폰·삼성 캘린더에 구독</a>'
            f'<a class="btn2" href="https://calendar.google.com/calendar/r?cid={urllib.parse.quote(CAL_WEBCAL, safe="")}" target="_blank" rel="noopener" data-gc="cal/google">📅 구글 캘린더에 구독</a>'
            '<p class="t calx" hidden>인스타·Threads 앱 안에서는 캘린더가 안 열려요 — 오른쪽 위 ⋯ 메뉴에서 \'기본 브라우저로 열기\' 뒤 눌러 주세요</p></div>'
            "<script>if(/Instagram|Barcelona|FBAN|FBAV|KAKAOTALK|Line\\//i.test(navigator.userAgent)){var c=document.querySelector('.calx');if(c)c.hidden=false}</script>")  # Threads 앱 = Barcelona


def promo_card(p, st, xs, go, icons, today):
    """/events/ 카드(시안 A 작게 — 10/25 진우): 연한 몰 색 바탕 r16 · [글 | 오른쪽] — 로고·몰 이름·상태 칩 / 행사명 한 줄 / 기간 · 혜택 한 줄 / CTA,
    오른쪽 = 행사 상품 중 사진 있는 🔥 3개(48px + 가격) · 없으면 흰 날짜 칸(본 기간 + '사전 …')."""
    sty, lg, mall = promo_mall(p, icons)
    pre, href, ext = p.get("pre") or {}, *go
    pics = [x for x in xs if x[2][0] == 0 and img_of(x[1])][:3]
    right = ("".join(f'<span class="pvp"><span><img src="{html.escape(img_of(x[1]))}" alt="{alt_of(x[1])}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()"></span><small>{promo_won(x)}</small></span>' for x in pics) if pics
             else f'<span class="pvd"><b>{promo_span(p.get("start"), p.get("end")) or p.get("when") or "진행 중"}</b>' + (f'<small>사전 {promo_span(pre.get("start"), pre.get("end"), True)}</small>' if pre.get("start") else "") + "</span>")
    info = " · ".join(x for x in (promo_span(p.get("start"), p.get("end")), str(p.get("benefit") or "").strip()) if x)
    cta = promo_a(href, ext, f"promo/{p['id']}", NV_PROMO[1] if href == NV_PROMO[0] else f"핫딜픽이 고른 {len(xs)}개 →" if not ext else "행사 보러 가기 →", "pvc") if href else ""
    if CAL_ON and st != "past" and p is not GB_PROMO:  # 11/16 카드마다 '📅 추가'(구글 일정 만들기 · 하나짜리 .ics)
        cta = (f'<p class="pvi pvcal">📅 추가 <a href="{html.escape(gcal_add(p))}" target="_blank" rel="noopener" data-gc="cal/add/{p["id"]}">구글</a> · '
               f'<a href="{BASE}{CAL_DIR}/{p["id"]}.ics" data-gc="cal/ics/{p["id"]}">아이폰·삼성</a></p>') + cta
    return (f'<article class="pv" id="{p["id"]}" data-s="{st}" style="{sty}"><div class="pvt"><div class="pvh">{lg}<b class="pvm">{html.escape(mall)}</b>{promo_chip(p, st, today)}</div>'
            f'<h2 class="pvn">{html.escape(p["name"].strip())}</h2>' + (f'<p class="pvi">{html.escape(info)}</p>' if info else "") + f'{cta}</div><div class="pvr">{right}</div></article>')


PROMO_DOTS_JS = """<script>(function(){var s=document.querySelector('.pbs'),d=document.querySelectorAll('.pbd i');if(!s||d.length<2)return;s.addEventListener('scroll',function(){var w=(s.firstElementChild.offsetWidth||250)+8,k=s.scrollLeft+s.clientWidth>=s.scrollWidth-4?d.length-1:Math.round(s.scrollLeft/w);
[].forEach.call(d,function(x,j){x.className=j===k?'on':''})},{passive:true})})()</script>"""  # 홈 기획전 띠 아래 점 = 지금 보이는 칸
PROMO_AUTO_JS = """<script>(function(){var q=document.querySelector('.pbq'),s=q&&q.parentNode.querySelector('.pbs');if(!s)return;var n=s.children.length,off=matchMedia('(prefers-reduced-motion: reduce)').matches,hold=0,vis=true,t;
function at(){return Math.round(s.scrollLeft/(s.clientWidth||1))}function show(){q.querySelector('b').textContent=Math.min(at(),n-1)+1;q.querySelector('i').textContent=off?'▶':'❚❚';q.setAttribute('aria-pressed',off?'true':'false')}
s.addEventListener('scroll',function(){clearTimeout(t);t=setTimeout(show,80)},{passive:true});['pointerdown','touchstart','wheel','keydown','click','focusin'].forEach(function(e){s.addEventListener(e,function(){hold=Date.now()+8000},{passive:true})});
q.addEventListener('click',function(){off=!off;hold=0;show()});if('IntersectionObserver'in window)new IntersectionObserver(function(es){vis=es[0].isIntersecting}).observe(s);
setInterval(function(){if(off||document.hidden||!vis||Date.now()<hold)return;var i=at()+1;s.scrollTo({left:(i>=n?0:i)*s.clientWidth,behavior:'smooth'})},4000);show()})()</script>"""  # 네이버형 띠 자동 넘김(10/30 진우): 4초마다 다음 · 끝 → 처음 · 손으로 넘기거나 누르면 8초 멈춤 · 알약 = 멈춤 ↔ 재생 · 움직임 줄이기 설정 = 자동 X · 탭 숨김·화면 밖 = 멈춤
PROMO_FILTER_JS = """<script>(function(){var b=document.querySelectorAll('.pf button');[].forEach.call(b,function(x){x.addEventListener('click',function(){var f=x.getAttribute('data-f');
[].forEach.call(b,function(y){y.setAttribute('aria-pressed',y===x?'true':'false')});[].forEach.call(document.querySelectorAll('.pvl .pv'),function(c){var s=c.getAttribute('data-s');c.hidden=!(f==='all'||f===s||f==='on'&&s==='end')})})})})()</script>"""  # /events/ 칩 = 화면 안에서만 거름(JS 꺼짐 = 전부 보임)


def promo_now(ps, today):
    """홈 띠에 나오는 행사 [(항목, 상태)] = 오늘 마감·진행 중 + PROMO_SOON일 안에 시작."""
    lim = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) + PROMO_SOON * 86400))
    return [(p, st) for p, st, first in ps if st in ("end", "on") or st == "soon" and first <= lim]


def promo_band(ps, it, tagged, slugs, links, icons, today):
    """홈 맨 위 띠 '🎉 지금 하는 기획전'(시안 B 작게 — 10/25 진우): 오늘 마감 → 진행 중 → 곧 시작(PROMO_SOON일 안) 칸 250×112 · 진한 몰 색(쓱 = 글자 검정) · 링 장식 ·
    로고·몰·상태 칩 / 큰 날짜 / 행사명 / 상품 사진 동그라미 3개 · 옆으로 밀기 + 점 · 오른쪽 '전체 N →'(/events/) · 칸 누르면 = 그 행사 CTA(없으면 /events/#id) · GoatCounter promo/<id>."""
    show, nv = promo_now(ps, today), PROMO_STYLE == "nv"
    sty, lg, mall = promo_mall(GB_PROMO, icons)
    gb = (f'<span class="pbh">{lg}<b>{mall}</b></span><b class="pnm">{GB_PROMO["name"]}</b><span class="pdt">{GB_PROMO["when"]}</span><span class="pbe">{GB_PROMO["benefit"]}</span>' if nv
          else f'<span class="pbh"><i class="mlg" aria-hidden="true">🚀</i><b>{mall}</b></span><b class="pbn">골드박스</b><small class="pbg">{GB_PROMO["line"]}</small>')
    if not nv:  # 카드형 골드박스 = 노랑(10/30 진우 시안 '노란색도 좋다' · 라이트·다크 같은 색) · '매일 오전 7시' = 쿠팡 골드박스 화면 문구(진우 캡처 10/30) · 쿠팡 로고 글자·로켓 배지 그림 X(🚀 + '쿠팡'만)
        sty = "--m:#FFE33A;--mf:#16130A;--mt:#16130A"
    cells = [promo_a(GOLDBOX, True, "promo/goldbox", gb, "pbi" if nv else "pbi pgb", f' style="{sty}" aria-label="{mall} 골드박스 — {GB_PROMO["benefit" if nv else "line"]}"')]  # 맨 앞 고정 = 골드박스(행사가 없어도 띠 1장)
    for p, st in show:
        xs = promo_goods(p, it, tagged)
        sty, lg, mall = promo_mall(p, icons)
        nvc = p["mall"] == "naver" and not nv and not p.get("color")  # 카드형 네이버 = 초록 #03C75A·흰 글자·흰 둥근 네모 안 N(si/naver.svg — 10/30 진우 '네이버는 좋아')
        if nvc:
            sty, lg = "--m:#03C75A;--mf:#fff;--mt:#03C75A", mall_logo("naver", "mlg")
        href, ext = promo_go(p, xs, slugs, links)
        pics = [x for x in xs if x[2][0] == 0 and img_of(x[1])][:3]
        when = promo_span(p.get("start"), p.get("end")) or promo_span((p.get("pre") or {}).get("start"), (p.get("pre") or {}).get("end")) or "진행 중"
        pic = ('<span class="pbp" aria-hidden="true">' + "".join(f'<img src="{html.escape(img_of(x[1]))}" alt="{alt_of(x[1])}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' for x in pics) + "</span>" if pics else "")
        ben = " · ".join(x for x in (str(p.get("benefit") or "").strip(), NV_PROMO[1] if href == NV_PROMO[0] else "") if x)
        inner = (f'<span class="pbh">{lg}<b>{html.escape(mall)}</b>{promo_chip(p, st, today)}</span><b class="pnm">{html.escape(p["name"].strip())}</b><span class="pdt">{html.escape(when)}</span>'
                 + (f'<span class="pbe">{html.escape(ben)}</span>' if ben else "") if nv else
                 f'<span class="pbh">{lg}<b>{html.escape(mall)}</b>{promo_chip(p, st, today)}</span><b class="pbw">{html.escape(when)}</b><b class="pbn">{html.escape(p["name"].strip())}</b>') + pic
        cells.append(promo_a(href or f"{BASE}events/#{p['id']}", ext, f"promo/{p['id']}", inner, "pbi" + " pbx" * bool(pics) + " pnv" * nvc, f' style="{sty}" aria-label="{html.escape(mall + " " + p["name"].strip())}"'))  # pbx = 사진 동그라미 자리만큼 이름 줄임
    n = 1 + sum(st != "past" for _, st, _ in ps)  # 골드박스 포함
    if nv:  # 네이버형: 화면 폭 한 장씩 · 점 X · 오른쪽 아래 알약(누르면 멈춤 ↔ 재생) · 4초 자동 넘김(PROMO_AUTO_JS)
        return (f'<section class="pb" data-st="nv" aria-labelledby="pbh" aria-roledescription="carousel"><div class="pbt"><h2 id="pbh">🎉 지금 하는 기획전</h2><a href="{BASE}events/" data-gc="promo/all">전체 {n} →</a></div>'
                f'<div class="pbr"><div class="pbs">{"".join(cells)}</div>'
                + (f'<button class="pbq" type="button" aria-pressed="false" aria-label="자동 넘김 멈춤"><i aria-hidden="true">❚❚</i> <b>1</b> / {len(cells)}</button>{PROMO_AUTO_JS}' if len(cells) > 1 else "") + "</div></section>")
    return (f'<section class="pb" aria-labelledby="pbh"><div class="pbt"><h2 id="pbh">🎉 지금 하는 기획전</h2><a href="{BASE}events/" data-gc="promo/all">전체 {n} →</a></div><div class="pbs">{"".join(cells)}</div>'
            + (f'<div class="pbd" aria-hidden="true">{"".join("<i" + (" class=on" if k == 0 else "") + "></i>" for k in range(len(cells)))}</div>{PROMO_DOTS_JS}' if len(cells) > 1 else "") + "</section>")


def promo_page(ps, it, tagged, slugs, links, icons, today, updated=""):
    """/events/ '기획전 모음'(시안 A 작게 — 10/25 진우): 쇼핑 달력 줄(날짜·행사·D-day, 오늘 마감 = 검정 칸) → 칩(전체·진행 중·곧 시작) → 카드 → 지난 행사(접힘 PROMO_PAST개)
    + 맨 아래 대가성 문구(쿠팡 상품 칸이 있으면 쿠팡 파트너스 · 링크프라이스 링크가 있으면 그 문구 — 사실대로). -> (제목, 설명, 본문)."""
    live, past = [x for x in ps if x[1] != "past"], sorted((x for x in ps if x[1] == "past"), key=lambda x: x[0].get("end") or "", reverse=True)[:PROMO_PAST]
    dd = lambda p, st, first: ("오늘 마감" if st == "end" else f"D-{promo_days(today, first)}" if st == "soon"
                        else f"마감 D-{promo_days(today, p['end'])}" if p.get("end") else "진행 중")
    cal = ('<nav class="pcal" aria-label="쇼핑 달력">' + "".join(
        f'<a class="pcd{" k" if st == "end" else ""}" href="#{p["id"]}"><b>{promo_span(p.get("start") or (p.get("pre") or {}).get("start"), p.get("end"))}</b><span>{html.escape(p["name"].strip())}</span><i>{dd(p, st, first)}</i></a>'
        for p, st, first in sorted(live, key=lambda x: (x[2] or "0000", x[0]["id"]))) + "</nav>") if live else ""
    cards, gos = [promo_card(GB_PROMO, "on", [], (GOLDBOX, True), icons, today)], [((GOLDBOX, True), [], GB_PROMO)]  # 맨 앞 고정 = 골드박스
    for p, st, _ in live + past:
        xs = promo_goods(p, it, tagged)
        go = promo_go(p, xs, slugs, links, st == "past")
        gos.append((go, xs, p))
        cards.append(promo_card(p, st, xs, go, icons, today))
    n_on, n_soon = sum(st in ("end", "on") for _, st, _ in live), sum(st == "soon" for _, st, _ in live)
    chips = (f'<nav class="pf" aria-label="기획전 거르기"><button type="button" data-f="all" aria-pressed="true">전체 {len(live) + 1}</button>'
             f'<button type="button" data-f="on" aria-pressed="false">진행 중 {n_on + 1}</button><button type="button" data-f="soon" aria-pressed="false">곧 시작 {n_soon}</button></nav>')  # +1 = 골드박스
    def note(h, ext, xs):  # 링크 프로그램마다 그 문구 그대로(hotdeal.aff_note와 같은 나눔) · 안쪽(e/·검색) = 그 칸 쿠팡 상품이 제휴 링크일 때만(생 주소 = 수수료 X)
        host = urllib.parse.urlsplit(h or "").netloc
        if not ext:
            return SHOP_NOTES["coupang"] if any(shop_of(q) == "coupang" and aff(q.get("url")) for _, q, _ in xs) else ""
        return (SHOP_NOTES["coupang"] if host in CP_SHORT else SHOP_NOTES["toss"] if toss_share(h) else SHOP_NOTES["naver"] if host in NAVER_HOSTS
                else PROMO_OY_NOTE if host in OY_HOSTS else PROMO_LP_NOTE if aff(h) else "")
    notes = [n for n in dict.fromkeys(note(h, ext, xs) for (h, ext), xs, _ in gos) if n]
    mm = int(today[5:7])
    body = (f'<h1 class="h">🎉 쇼핑 기획전 모음</h1><div class="t">쇼핑몰 진행 중·곧 시작하는 행사{" · " + html.escape(updated) + " 확인" if updated else ""} · 기간·혜택은 기사 기준이라 바뀔 수 있어요</div>'
            + (CAL_BTNS if CAL_ON and live else "") + cal + chips + f'<div class="pvl">{"".join(cards[:len(live) + 1])}</div>'
            + (f'<details class="pvx"><summary>지난 행사 {len(past)}</summary>{"".join(cards[len(live) + 1:])}</details>' if past else "")
            + (f'<p class="t pvnote">{" ".join(notes)}</p>' if notes else "") + PROMO_FILTER_JS)
    desc = f"{mm}월 쇼핑몰 기획전 기간·혜택 정리 — " + " · ".join(f"{(p.get('mall_name') or p['mall']).split(' · ')[0]} {p['name'].strip()}" for p, _, _ in live)
    return f"쇼핑 기획전 모음 ({mm}월) | {TITLE}", desc[:150], body


def unit_line(p):
    """글의 단위가 줄 조각('💰 100g당 339원꼴 · 와우 할인 중' -> '100g당 339원꼴', 없으면 unit_of)."""
    return re.sub(r"^단위\s*가격:?\s*", "", next((x for l in p["text"].split("\n") if l.startswith(("💰", "💡")) for x in l[1:].strip().split(" · ") if PAIR.search(x)), "") or unit_of(p))


def per_unit(p):
    """단위가 비교 값 (단위, 1단위 값) — '100g당 339원' -> ('g', 3.39) · '1kg당' = g, 'L' = ml로 · 못 읽으면 None(맨 뒤)."""
    m = PAIR.search(unit_line(p))
    q = m and re.fullmatch(r"(\d+(?:\.\d+)?)?\s*([^\d\s]+)", m[1].strip())
    if not q or not float(q[1] or 1):  # '0g당' 같은 잘못 읽은 줄 = 비교 X(0으로 나누기 X)
        return None
    k, f = {"kg": ("g", 1000), "l": ("ml", 1000)}.get(q[2].lower(), (q[2].lower(), 1))
    return k, float(m[2].replace(",", "")) / (float(q[1] or 1) * f)


def ev_page(g, today):
    """행사 쪽 docs/e/slug.html: 제목·N개·마감 D-day + '같은 종류 쿠팡 검색에서 단위가 하위 20%만 골랐어요 (M/D H시)' + 몰 대가성 문구 + 소제목(EV_ORDER, 그 밖 = 맨 뒤)마다 카드 — 단위가 싼 순(같은 단위끼리, 못 읽으면 뒤).
    -> (제목, 설명, 본문, JSON-LD)."""
    kind = lambda p: g["urls"].get(p.get("url")) or next((k for k, rx in EV_KINDS if re.search(rx, parse(title_of(p["text"]))[1])), "그 밖")
    grp = {}
    for x in g["xs"]:
        grp.setdefault(kind(x[1]), []).append(x)
    order = sorted(grp, key=lambda k: (k not in EV_ORDER, EV_ORDER.index(k) if k in EV_ORDER else 0, k == "그 밖", k))
    key = lambda x: (lambda u: (x[2][0] == 3, u is None, u or ("", 0)))(per_unit(x[1]))  # 일시 품절 = 칸 맨 뒤
    n, md, name, chk = ev_n(g), f"{int(g['until'][5:7])}/{int(g['until'][8:10])}", ev_name(g), g["chk"] and f" ({md_h(g['chk'])})"
    left = (calendar.timegm(time.strptime(g["until"], "%Y-%m-%d")) - calendar.timegm(time.strptime(today, "%Y-%m-%d"))) // 86400
    notes = " ".join(dict.fromkeys(SHOP_NOTES[shop_of(p)] for _, p, _ in g["xs"] if shop_of(p) in SHOP_NOTES and aff(p.get("url"))))  # 제휴 링크 상품만(쿠팡 생 주소 = 수수료 X — 10/25)
    body = (f'<h1 class="h">🎉 {html.escape(name)}</h1><div class="t">{"" if g.get("title") else f"핫딜픽이 고른 {n}개 · "}~{md} 마감 · <b class="dd">{"오늘 마감" if left <= 0 else f"D-{int(left)}"}</b></div>'
            + (f'<p class="evn">같은 종류 {g["mall"] + " " if g["mall"] else ""}검색에서 단위가 하위 20%만 골랐어요{chk}</p>' if g.get("rule", True) else "")  # 11/18: 그 기준으로 고르지 않은 행사 = 줄 X
            + (f'<p class="t">{notes}</p>' if notes else "")
            + ('<nav class="chips" aria-label="종류">' + "".join(f'<a href="#k{j}">{html.escape(k)} {len(grp[k])}</a>' for j, k in enumerate(order)) + "</nav>" if len(order) > 1 else "")
            + "".join(f'<section class="sec" id="k{j}" aria-labelledby="k{j}h"><h2 id="k{j}h">{html.escape(k)}<small>{len(grp[k])}개</small></h2><div class="cards">'
                      + "".join(card(i, p, sh, [unit_line(p)]) for i, p, sh in sorted(grp[k], key=key)) + "</div></section>" for j, k in enumerate(order))
            + f'<a class="all" href="{BASE}">🏠 홈으로</a>')
    li = [{"@type": "ListItem", "position": m, "url": f"{BASE}p/{i}.html", "name": parse(title_of(p["text"]))[1], "image": img_of(p)} for m, (i, p) in enumerate(((i, p) for k in order for i, p, _ in sorted(grp[k], key=key) if img_of(p)), 1)]
    return (f"{name} (~{md}) | {TITLE}" if g.get("title") else f"{name} — 핫딜픽이 고른 {n}개 (~{md}) | {TITLE}",
            f"{name} 상품 중 같은 종류 단위가 싼 것만 {n}개 골랐어요 · {' · '.join(order)} · ~{md} 마감" if g.get("rule", True) else f"{name} · {' · '.join(order)} · ~{md} 마감", body,
            len(li) >= 3 and {"@context": "https://schema.org", "@type": "ItemList", "name": f"{name} (~{md})", "itemListElement": li})


IG_TOP = {}  # build()가 채움: {c/칸 slug: [(카드 이름, [(i, p)]) — 최근 것 먼저, 3개까지]} — 인스타 피드 게시물 번호 그대로(I-2)


def list_pages(slug, head, desc, xs, mall, recs):
    """목록 쪽들 [(주소, 쪽 번호, 제목, 설명, 본문, JSON-LD)]: 20개씩 + 다음·이전 쪽(검색 로봇이 따라감). 몰 쪽은 그 몰 대가성 문구 맨 위."""
    n = max(1, -(-len(xs) // PER))
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    md, name = f"{int(today[5:7])}/{int(today[8:10])}", head.split(" ", 1)[1]
    out = []
    for k in range(1, n + 1):
        part = xs[(k - 1) * PER:k * PER]
        url = c_url(slug, k)
        nav = ('<nav class="pg" aria-label="쪽">' + (f'<a class="btn2" href="{c_url(slug, k - 1)}" rel="prev">← 이전 20개</a>' if k > 1 else "")
               + (f'<a class="btn2" href="{c_url(slug, k + 1)}" rel="next">다음 20개 보기 →</a>' if k < n else "") + "</nav>") if n > 1 else ""
        body = (f'<h1 class="h">{html.escape(head)}{f" · {k}쪽" if k > 1 else ""}</h1><div class="t">{html.escape(desc)} · {len(xs)}개 · {md} 업데이트</div>'
                + (f'<p class="cin">{CAT_INTRO[slug]}</p>' + TOPIC_NAV.get(slug, "") if k == 1 and slug in CAT_INTRO else "") + (GUIDE_NAV.get(slug, "") if k == 1 else "")  # TT-2 ③⑥: 칸 소개 2~3줄 + 주제 쪽 링크(1쪽만)
                + ("".join(f'<section class="card" id="ig{j or ""}" aria-labelledby="igh{j or ""}"><h2 id="igh{j or ""}">📸 {html.escape(nm)}</h2><div class="t">인스타 게시물 번호와 같아요 · 누르면 바로 구매 페이지</div>{pick_rows(ps)}</section>'
                           for j, (nm, ps) in enumerate(IG_TOP.get(slug, []) if k == 1 else ())))
                + (f'<p class="t">{SHOP_NOTES[mall]}</p>' if mall else "") + (f'<p class="t">{TOSS_LINE}</p>' if any(shop_of(p) == "toss" for _, p, _ in part) else "") + (stat_chips(slug) if slug in dict(STAT_CHIPS) else chips_html(slug))
                + ('<nav class="chips" aria-label="몰">' + "".join(f'<a href="{c_url(k)}?s=h" data-gc="mall/{k}">{mall_label(k, n)}</a>' for k, n, _ in MALL_BTN) + "</nav>" if slug == "hot" else "")
                + (f'<div class="cards">{"".join(card(i, p, sh, plain=slug == "drop") for i, p, sh in part)}</div>' if part else '<p class="t" style="margin:18px 2px">지금은 이 목록에 상품이 없어요. 다른 칸을 둘러보세요.</p>')
                + nav + (rec_nav(recs) or "" if slug == "life" and k == 1 else "") + (f'<a class="btn2" href="{GOLDBOX}" rel="nofollow sponsored noopener" target="_blank">⏰ 쿠팡 골드박스</a>' if mall == "coupang" and k == 1 else ""))
        li = [{"@type": "ListItem", "position": m, "url": f"{BASE}p/{i}.html", "name": parse(title_of(p["text"]))[1], "image": img_of(p)} for m, (i, p) in enumerate(((i, p) for i, p, _ in part if img_of(p)), 1)]
        ld = len(li) >= 3 and {"@context": "https://schema.org", "@type": "ItemList", "name": f"{name} ({md})", "itemListElement": li}  # 네이버 캐러셀: 항목마다 진짜 상품 사진 필수(기본 그림 X) — 사진 있는 것만, 3개 미만이면 안 넣음
        out.append((url, k, f"{name}{f' {k}쪽' if k > 1 else ''} ({md}) | {TITLE}", f"{name} {len(xs)}개({md} 기준){f' · {k}쪽' if k > 1 else ''} — {desc} · {TITLE}", body, ld))
    return out


st0 = lambda p: (4, None, "", [], False)  # 진열 목록 밖 딜(최저가 기록 쪽 '지금 올라온' 등) = 배지 X(글 아이콘은 그때 상태 — 지금 특가라고 안 함)


def search_index(it, tags={}):
    """search.json: 진열 상품 [(i, p, 상태)] 목록 순서(🔥 먼저) 그대로 — 카드 그리기 값 + 찾기 낱말(이름·몰·품목·[몰] + tags = {주소: 행사 tag} — 기획전 '핫딜픽이 고른 N개' 검색)."""
    out = []
    for i, p, sh in it:
        shown, ex, grey = price_bits(p, sh)
        c = CAT_META.get(cat_of(p))
        name = parse(title_of(p["text"]))[1]
        out.append({"i": i, "n": name, "s": chip_of(p), "p": shown, "e": (ex or [""])[0], "u": (grey or [""])[0], "b": badge(p, sh), "m": icon_key(p), "c": c[3] if c else "",
                    "g": img_of(p), "k": " ".join(x for x in (name, chip_of(p), parse(title_of(p["text"]))[0], c and c[1], ALIAS(name), tags.get(p.get("url")), p.get("series") in SERIES_BY and f"{SERIES_BY[p["series"]][0]} #{p.get('no')} 시리즈") if x).lower()})
    return out


SUGGEST_PIN, SUGGEST_N, SUGGEST_MIN = "suggest_pin.json", 8, 3  # 11/23 진우 '추천검색어 키워드도' — 고정 목록(Cowork·진우가 씀 · ["귤", …]) · 칩 8개까지 · 진열 tag는 지금 진열 3개↑


def suggest_words(it, idx, today):
    """docs/suggest.json 추천 검색어(11/23 진우): ⓐ suggest_pin.json(맨 앞 — 목록 또는 {"words": 목록}) ⓑ 진열 tag 중 지금 진열 SUGGEST_MIN개↑·확인(chk) 3일 안인 품목(많은 순)
    ⓒ GoatCounter 7일 많이 본 상품(gc_top.json week)의 tag 품목 -> 낱말(연도·이모지·기호 뺌 · 12자까지) · 겹침 X(같은 말·한쪽이 다른 쪽에 들어감 = 같은 품목 1개)
    · 검색 결과 0개 낱말 X(search.json k — 검색칸과 같은 규칙: 띄어 쓴 낱말이 모두 들어 있음) · SUGGEST_N개까지 · 깨진 파일 = 없음."""
    word = lambda v: re.sub(r"\s*(?:20\d\d|\d\d년)\s*$", "", re.sub(r"\s+", " ", re.sub(r"[^0-9A-Za-z가-힣 ]", " ", str(v or "")))).strip()
    def rd(f, k):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            return []
        d = d.get(k) if isinstance(d, dict) else d
        return list(d) if isinstance(d, (list, dict)) else []
    ev, cut = ev_info(), time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - 3 * 86400))
    n = collections.Counter(word(ev[p["url"]].get("tag")) for _, p, _ in it if (ev.get(p.get("url")) or {}).get("chk", "") >= cut)
    out = []
    for w in [word(x) for x in rd(SUGGEST_PIN, "words") if isinstance(x, str)] + [w for w, k in n.most_common() if k >= SUGGEST_MIN] + [word((ev.get(u) or {}).get("tag")) for u in rd("gc_top.json", "week")]:
        ks = w.lower().split()
        if w and len(w) <= 12 and not any(w in o or o in w for o in out) and any(all(k in x["k"] for k in ks) for x in idx):
            out.append(w)
    return out[:SUGGEST_N]


def related(i, p, pool, n=4):
    """딜 페이지 아래 '같이 보면 좋은 딜'(10/11 진우 '더 사고 싶게'): pool(최근 2일 제휴 링크 딜, 약한 딜 빼고) 중 같은 품목 먼저, 그다음 최신. 같은 이름 제외.
    쿠팡은 클릭 후 24시간 안 산 건 다 실적 -> 들어온 사람이 한 번 더 둘러보게."""
    me, k = title_of(p["text"]), set(keys(p).split()) - {"쿠팡", "토스", "네이버", "마감"}
    c = sorted(((j, q, ks) for j, q, ks in pool if j != i and title_of(q["text"]) != me), key=lambda x: x[1]["t"], reverse=True)
    return [(j, q) for j, q, _ in sorted(c, key=lambda x: -len(k & x[2]))[:n]]


SPEC_U = r"(?:ml|mL|ML|L|리터|kg|KG|Kg|g|mg|매|롤|개입|개|입|봉지|봉|팩|병|캔|포|종|구|알|켤레|족|장|정|캡슐|스틱|티백|박스|세트|인분|cm|mm|m)(?![A-WYZa-wyz가-힣])"  # 구성 단위(뒤 x = 묶음 OK)
SPEC_RX = re.compile(r"\d+(?:\.\d+)?\s*[x×X*]\s*\d+(?:\.\d+)?(?:\s*[x×X*]\s*\d+(?:\.\d+)?)?\s*(?:cm|mm|m)(?![A-Za-z가-힣])"  # 크기(100×180cm)
                     r"|(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*" + SPEC_U +  # 용량·개수(1,015g)
                     r"|(?<=[\s\d)gGlL개입봉팩병캔포종구알매롤])[x×X*]\s*\d+(?![\d.])(?!\s*" + SPEC_U + ")"  # 묶음(×2 — 뒤에 단위 붙은 숫자 = 그 숫자로 · 앞 단위 확인 = spec_of)
                     r"|(?<![\d,.])\d(?:\s*\+\s*\d)+(?![\d,.])")  # 1+1·1+1+1
SPEC_AFTER = re.compile(r"(?:ml|mL|ML|L|리터|kg|KG|Kg|g|매|롤|개입|개|입|봉지|봉|팩|병|캔|포|구|알|장|정|스틱|티백|박스|\))\s*$")  # 묶음(×N) 앞 = 단위여야(100 x 180·IPX500·지크 X7 X)


def spec_of(name):
    """구성 줄(TT-2 10/27 ⑤ — 제목 낱말 그대로, 계산 X): '미떼 핫초코 오리지날 30g 10개입 2개' -> '30g · 10개입 · 2개' · '1kg×2' -> '1kg · ×2' · '(100 x 180 cm)' -> '100×180cm'
    · 모델명·크기의 x(IPX500·25x16x11) = 묶음 X · 없으면 ''."""
    out = []
    for m in SPEC_RX.finditer(name or ""):
        x = re.sub(r"\s+", "", m.group(0))
        if x[0] in "xX×*" and not SPEC_AFTER.search(name[:m.start()]):
            continue
        x = re.sub(r"[xX*]", "×", x) if x[0] in "xX×*" or re.search(r"\d[xX*×]\d", x) else x
        if x not in out:
            out.append(x)
    return " · ".join(out[:5])


UNIT2 = re.compile(r"(\d+(?:\.\d+)?)\s*([^\d\s]+?)\s+(\d[\d,]*)\s*원꼴?")  # 진열 💰·💡 줄의 '1개 58원꼴'('당' 없음)


def unit_pair(p):
    """단위가 (보일 글, 단위, 1단위 값) — '100ml당 2,188원꼴'(PAIR — per_unit과 같게)·진열 💰·💡 줄 '1개 58원꼴'('당' 없음 — UNIT2) 둘 다 · kg -> g, L -> ml · 없으면 None."""
    if v := per_unit(p):
        return re.sub(r"\s*—.*", "", unit_line(p)).strip(), *v
    for l in p["text"].split("\n"):
        if l.startswith(("💰", "💡")):
            for x in l[1:].strip().split(" · "):
                x = re.sub(r"^단위\s*가격:?\s*", "", x.split(" — ")[0]).strip()
                m = UNIT2.fullmatch(x)
                if m and float(m[1]):
                    k, f = {"kg": ("g", 1000), "l": ("ml", 1000)}.get(m[2].lower(), (m[2].lower(), 1))
                    return x, k, float(m[3].replace(",", "")) / (float(m[1]) * f)
    return None


def rec_line(i, p, recs):
    """딜 쪽 기록 비교 1줄(TT-2 ⑤): '📈 핫딜픽 생수 기록 12개 중 3번째로 쌈 (1L당 248원) · 가격 기록 보기 →'(기록 쪽과 같은 숫자 — 같은 값 = 같은 순위)
    / 기록 줄이 다른 글(같은 상품·같은 값)이어도 이 글 값(rec_lab)으로 순위 · 단위가 없음 = 기록 쪽 링크만 · 기록 품목 아님·토스(price_item — 다른 몰과 비교 X) = ''."""
    it = price_item(p)
    if not it or it[0] not in recs:
        return ""
    name, _, rows = recs[it[0]]
    a = f'<a href="{BASE}c/{it[0]}.html">{name} 가격 기록 보기 →</a>'
    me = next((r for r in rows if r[2] == i), None) or rec_lab(p, it)  # 기록 줄이 같은 상품·같은 값의 다른 글이어도 이 글 값으로 순위
    if not me:
        return f'<div class="u">📈 핫딜픽 {name} 가격 기록 {len(rows)}개 · {a}</div>'
    k = 1 + sum(r[0] < me[0] for r in rows)
    return f'<div class="u">📈 핫딜픽 {name} 기록 {len(rows)}개 중 {"가장 싼 가격이에요" if k == 1 else f"{k}번째로 싼 가격이에요"} ({html.escape(me[1])}) · {a}</div>'


def deal_state(p, sh, newer=None):
    """딜 쪽 가격 확인 줄(TT-2 ⑤): '🕒 M/D HH:MM 게시 · 지금 상태'(카드와 같은 말 — shelf·price_bits: 토스 = 게시 시점 가격만) · sh None = 진열 밖(끝난 딜)
    -> '지금은 진열에서 빠진 딜' 또는 같은 상품 새 글(newer = 글 번호) 링크."""
    when = f'{int(p["t"][5:7])}/{int(p["t"][8:10])} {p["t"][11:16]} 게시'
    if sh is None:
        tail = f' · <a href="{BASE}p/{newer}.html">같은 상품 최신 글 보기 →</a>' if newer is not None else " · 지금은 진열에서 빠진 딜이에요(가격·재고가 바뀌었을 수 있어요)"
        return f'<div class="u">🕒 {when}{tail}</div>'
    shown, ex, grey = price_bits(p, sh)
    shown = f"{shown} {ex[0]}" if sh[1] and ex else shown  # 와우가·쿠폰가 = 그 조건 가격(모두가 내는 값처럼 X)
    if sh[0] == 3:
        line = " · ".join(x for x in (next((t for _, t in sh[3] if t.startswith("일시 품절")), "일시 품절"), sh[2]) if x)
    elif sh[1]:
        line = (sh[2].replace(f" · {NOCHK}", f" {shown} · {NOCHK}", 1) if NOCHK in sh[2] else sh[2].replace("지금 가격", f"지금 가격 {shown}", 1) if sh[2].startswith("지금 가격")
                else " · ".join(x for x in (f"지금 가격 {shown}", sh[2]) if x))  # XX 못 찾은 상품 = '10/23 21시 가격 17,400원 · 가격 확인 안 됨'(지금 X)
        line = re.sub(r" · \d+/\d+ 가격(?= ·|$)", "", line)  # 지금 가격이 있으면 올린 날 가격 조각 X(값 2개로 안 보이게)
    else:
        line = next((x for x in grey if x != unit_of(p)), "") or ("" if p.get("own") else "게시 시점 가격")
    return f'<div class="u">🕒 {when}' + (f" · {html.escape(line)}" if line else "") + "</div>"


FRESH, SKIN, EAT = ("food", "season"), ("beauty", "life"), ("food", "season", "snack", "coffee")  # 낱말이 겹치는 칸(밤 = 화장품 밤 · 크림화이트 = 색 · 자외선 차단 햇빛가리개 · 캔디팜므 = 향) — 이 칸 상품에만
ITEM_TIPS = (  # '고르는 기준' 첫 줄(TT-2 ⑤ — 칸 고정 문구 X: 상품 이름 낱말로) — 사실 주장 X, 비교·확인할 것만 · 위에서부터 첫 맞는 것(넓은 낱말 = 맨 뒤) · 셋째 = 맞는 칸(없으면 모든 칸)
    (r"관람권|상품권|기프티콘|e쿠폰|모바일\s*쿠폰|이용권", "사용 기한과 사용처(지점·상영관 등) 조건을 확인하세요"),
    (r"충전기|케이블|보조\s*배터리|멀티탭", "출력(W)·단자(C타입 등)·안전 인증을 확인하세요"),
    (r"(?<!공)(?<!리필)(?<!리필 )용기(?!면)|찜기|도시락\s*통|(?:김치|반찬)\s*통|전자\s*레인지\s*용|전자\s*레인지(?=.*(?:밥솥|쿠커))", "구성(개수·용량)과 전자레인지·오븐 사용 여부를 확인하세요"),  # 라면 용기·계란 찜기 = 담는 물건(라면·계란) 기준 X · 공용기·리필 용기(세제·핸드워시 병) = 내용물 기준
    (r"^(?!.*리필).*(?:케이스|거치대|홀더|정리대|정리함|보관함|디스펜서|(?<!MB)필터|커버|(?:세탁|빨래)\s*망|(?<![가-힣])망(?=[\s\d(]|$))", "크기(가로·세로)와 맞는 제품(호환)을 확인하세요"),  # 물티슈 케이스·세탁망 = 소품(리필 묶음은 내용물 기준)
    (r"이어폰|헤드폰|헤드셋|스피커", "연결 방식(유선·무선)과 정품 여부를 확인하세요 · 무선이면 배터리 시간도"),
    (r"청소기", "흡입력·배터리 시간·필터 교체 비용을 확인하세요"),
    (r"밥솥|에어\s*프라이어|전기\s*포트|토스터|믹서|블렌더|전자\s*레인지", "용량(L·인분)과 소비전력, A/S 조건을 확인하세요"),
    (r"사료|펫\s*푸드|(?:강아지|고양이|애견|반려견|반려묘|펫)\s*(?:간식|유산균|영양제)|(?:강아지|고양이|애견)\S*\s*\S*(?:껌|츄|져키|육포)|덴탈\s*껌|츄르", "급여 대상(연령·크기)과 중량을 확인하세요"),  # 펫 먹이 = 음식 낱말(닭·고구마·유산균)보다 먼저 · 스크래쳐 같은 용품 X
    (r"KF\s*\d+|덴탈\s*마스크|^(?!.*(?:메디힐|에센스|앰플|모공|히알루|마데카|하이드로겔|슬리핑|(?<![가-힣])립|헤어|\d\s*(?:ml|g)(?![a-z]))).*마스크(?!\s*팩)",  # 얼굴 팩 마스크(에센스·ml) X
     "매수와 등급(KF94 등)·사이즈(대형·소형)를 확인하세요 — 매당 가격으로 비교하세요"),
    (r"화장지|두루마리|휴지(?!통)", "롤 길이(m)와 겹수가 상품마다 달라요 — 롤당 가격은 길이가 같은 것끼리 비교하세요"),
    (r"물티슈", "매수와 두께(평량)·캡 유무가 달라요 — 팩당보다 매당 가격으로 비교하면 정확해요"),
    (r"키친\s*타[월올]", "롤·팩마다 매수가 달라요 — 매당 가격으로 비교하세요"),
    (r"생수|샘물|삼다수|백산수|아이시스|[가-힣]*워터(?=\s*무라벨)", "병 크기(500ml·2L)가 다르면 1L당 가격으로 비교하세요 · 무라벨 여부도 확인"),
    (r"핫초코|코코아|율무차|유자차|유자청|보리차|옥수수차|녹차|홍차|티백|전통차|생강|대추|배도라지|쌍화", "1봉(1포·티백)·1병 용량과 개수를 확인하세요 — 개당·100g당 가격으로 비교하면 쉬워요"),  # 유자차 2kg 병도
    (r"(?<!쇼)콜라|사이다|탄산수|음료(?!\s*분말)|주스(?!용)|이온\s*음료|에너지\s*드링크|에이드|스파클링|맥콜|매실|\d+\s*ml\s*(?:[2-9]|\d{2,})\s*(?:개|캔|병|입)|펩시|코카|칠성|스프라이트|환타|밀키스|트레비|게토레이|포카리|파워에이드|박카스|비타500", "1개 용량(ml)과 개수를 보세요 — 100ml당 가격으로 비교하세요", EAT),
    (r"햇반|즉석[가-힣]*밥", "1개 용량(130g·210g 등)이 달라요 — 같은 용량끼리 개당 가격을 비교하세요"),
    (r"햅쌀|백미|쌀\s*\d|\d+\s*kg\s*쌀|현미|잡곡", "도정일·생산 연도·품종을 확인하세요 · 1kg당 가격으로 비교하면 쉬워요"),
    (r"라면(?!\s*사리)|볶음면|(?:큰|작은|소)\s*컵|짜파게티|너구리|컵누들|사발면", "봉지·컵 구분과 개수를 보세요 — 개당 가격으로 비교하면 쉬워요"),
    (r"계란|달걀|특란|대란|왕란|구운란|반숙란", "구 수(30구 등)와 크기(특란·대란)를 보세요 — 개당 가격으로 비교하세요"),
    (r"우유|두유", "멸균·냉장 여부와 1팩 용량을 보세요 — 100ml당 가격으로 비교하세요"),
    (r"^(?!.*\d\s*ml).*(?:커피\s*믹스|커피\s*스틱|모카\s*골드|화이트\s*골드|아메리카노|카누)", "스틱(1봉) 그램 수가 제품마다 달라요 — 개당 가격과 같이 보세요"),  # 캔·병 커피(ml) X
    (r"원두|드립백", "중량(g)과 로스팅 날짜를 확인하세요 — 100g당 가격으로 비교하세요"),
    (r"콜드\s*브루|원액", "원액·희석 타입이 달라요 — 100ml당 가격은 같은 타입끼리 비교하세요"),
    (r"비타민|영양제|유산균|오메가|루테인|콜라겐|프로바이오|\d+\s*정(?![가-힣])", "하루 먹는 양과 총 정(포) 수를 보세요 — 하루치 가격으로 비교하세요", ("food", "life", "season", "snack")),
    (r"만두|교자", "중량(g)과 봉지 수를 보세요 — 100g당 가격으로 비교하세요 · 냉동 배송 확인"),
    (r"닭가슴살", "1팩 중량(100g 등)과 맛 구성을 확인하세요 · 냉동·냉장 배송도 확인"),
    (r"밀키트|볶음밥|덮밥|국밥|찌개(?!\s*(?:겸용|용))|완자|동그랑땡|떡갈비|(?<!사)(?<=[가-힣])탕(?![가-힣])|떡볶이|어묵|피자|핫도그|돈까스|돈가스|너겟|냉동\s*식품", "1팩(1인분) 중량과 개수를 보세요 — 1인분당 가격으로 비교하세요 · 냉동·냉장 배송 확인"),
    (r"^(?!.*(?:다시|육수|스프|분말)).*(?:삼겹|목살|항정|돼지|소고기|한우|등심|(?<![가-힣])안심(?![가-힣])|갈비|(?<!불)닭(?!볶음)|오리(?!지널|온|털)|불고기|고기)", "중량(g)과 부위·등급을 확인하세요 — 100g당 가격으로 비교하세요 · 냉장·냉동 배송 확인", FRESH),  # 오리지널·오리털·불닭·안심세척 X
    (r"김치|깍두기|반찬|젓갈|장아찌", "중량(kg)과 원재료(국산 여부)를 확인하세요 · 냉장 배송·받는 날 확인"),
    (r"(?<![가-힣])김(?=[\s\d(]|$)|조미김|김밥\s*김|도시락\s*김", "봉 수와 1봉 중량(g)을 확인하세요 — 봉당 가격으로 비교하세요"),
    (r"참치|스팸|리챔|(?<![가-힣])햄(?![스버])|소시지|통조림", "1캔(개) 중량(g)과 개수를 보세요 — 100g당 가격으로 비교하세요"),
    (r"^(?!.*(?:견과|넛)).*(?:요거트(?!\s*(?:스타터|워터))|요구르트)", "용량과 무가당 여부를 보세요 · 냉장 배송·유통기한 확인"),
    (r"두부(?!\s*모래)|치즈(?!맛)|(?<!피넛)(?<!시어)(?<!허니)(?<!땅콩)버터(?!맛)", "중량(g)과 개수를 보세요 — 100g당 가격으로 비교하세요 · 냉장 배송 확인", EAT),
    (r"간장|된장|고추장|쌈장|식용유|올리브유|참기름|들기름|소스|드레싱|케첩|마요|설탕|소금|밀가루|양념", "용량(ml·g)과 원산지를 확인하세요 — 100ml(100g)당 가격으로 비교하세요", EAT),
    (r"시리얼|그래놀라|오트밀", "중량(g)과 당 함량을 확인하세요 — 100g당 가격으로 비교하세요", EAT),
    (r"견과|아몬드|호두|땅콩", "중량(g)과 봉 수를 확인하세요 — 100g당 가격으로 비교하세요", EAT),
    (r"과자|초코|젤리|사탕|캔디|쿠키|비스킷|스낵|웨하스|아이스크림", "개별 포장 수와 총중량을 확인하세요 · 유통기한도 보세요", EAT),
    (r"빵|베이글|식빵|(?<![가-힣])떡(?!볶이)|케이크", "개수와 1개 중량을 보세요 · 유통기한·받는 날 확인", EAT),
    (r"^(?!.*(?:건조|말랭이|칩|잼|주스|젤리|[가-힣]맛|(?<![\d.])\d{1,2}\s*g(?![a-z]))).*(?:감귤|(?<![가-힣])귤|한라봉|천혜향|레드향|사과|(?<![가-힣])배(?=[\s\d(]|$)|단감|홍시|샤인\s*머스[캣켓]|딸기)", "중량(kg)·크기(과 수)·산지를 확인하세요 · 신선식품은 받는 날도 확인", FRESH),
    (r"고구마(?![가-힣])|(?<!구운)감자(?![가-힣])|(?<![가-힣])밤(?=[\s\d(]|$)",  # 감자탕·고구마도나스·구운감자(과자) X
     "중량(kg)과 크기(특·상·중)를 확인하세요 · 받는 날도 확인", FRESH),
    (r"굴(?!비|소스)|방어|꼬막|대게|홍게|과메기|전어", "중량·손질 여부·받는 날을 확인하세요(신선식품)", FRESH),
    (r"배추|김장|동치미", "중량(kg)과 도착일 지정 여부를 확인하세요", FRESH),
    (r"^(?!.*(?:시트|탈취)).*(?:섬유\s*유연제|유연제|다우니|피죤|스너글)", "고농축 여부와 향을 확인하세요 · 1L당 가격으로 비교하세요"),  # 건조기 시트 X
    (r"식기\s*세척기|식세기", "개수(용량)와 1회 사용량을 확인하세요 — 개당·1L당 가격으로 비교하세요"),
    (r"주방\s*세제|퐁퐁|자연퐁|트리오", "용량(ml)과 리필 구성을 보세요 — 1L당 가격으로 비교하세요"),
    (r"^(?!.*(?:락스|욕실)).*(?:세제|세탁|울\s*샴푸|퍼실|리큐|(?:테크|비트)\s*(?:액체|세제|파워))", "드럼·일반 겸용인지, 1회 사용량을 보세요 — 1L당(캡슐은 개당) 가격으로 비교하세요"),
    (r"샴푸(?!\s*브러[쉬시])|린스|컨디셔너|트리트먼트", "용량(ml·g)과 리필 포함 여부를 보세요 — 100ml(100g)당 가격으로 비교하세요"),
    (r"바디\s*워시|핸드\s*워시|비누|손세정|크림\s*바|뷰티\s*바", "용량(ml·g)과 개수·리필 구성을 보세요 — 100ml(100g)당 가격으로 비교하면 쉬워요"),
    (r"치약", "용량(g)과 개수를 보세요 — g당 가격으로 비교하세요"),
    (r"칫솔(?!\s*(?:살균기|걸이|꽂이|홀더))", "모 굵기(미세모·일반모)와 개수를 확인하세요"),
    (r"손톱|발톱|족집게|면도기|면도날|눈썹", "날 소재·크기와 구성품(케이스 등)을 확인하세요"),
    (r"생리대|" + LINER + r"|오버\s*나이트|탐폰", "사이즈(소·중·대·오버나이트)와 매수를 확인하세요 — 매당 가격으로 비교하세요", ("life",)),
    (r"기저귀", "단계(사이즈)와 팬티형·밴드형을 확인하세요 — 매당 가격으로 비교하세요"),
    (r"선크림|선스틱|선쿠션|자외선", "SPF·PA 지수와 용량을 확인하세요 · 1+1이면 개당 가격으로 따져 보세요", SKIN),
    (r"(?<!\+)클렌징(?!\s*패드)|클렌저|폼클렌", "용량(ml)과 피부 타입(약산성 등)을 확인하세요", SKIN),
    (r"마스크\s*팩|시트\s*팩|(?:필링|토너|각질|화장)\s*패드", "매수와 1매 가격을 확인하세요"),
    (r"^(?!.*(?:충전|usb|USB|전기)).*(?:핫팩|손난로|발난로|보온대)",  # 충전식 손난로 = 칸 기준
     "1개 중량(g)과 지속 시간을 확인하세요 — 개당 가격으로 비교하세요"),
    (r"전기\s*(?:요|매트|장판|담요|방석)|온수\s*매트|온열\s*매트", "크기(싱글·더블)·소비전력·전자파 인증을 확인하세요"),
    (r"방석|(?:등받이|허리|목|메모리폼)\s*쿠션", "크기와 소재(메모리폼 등)·세탁 방법을 확인하세요"),
    (r"^(?!.*(?:모기|홈매트)).*(?:히터|온풍기|(?<![손발])난로|라디에이터|컨벡터)", "연료(전기·가스·등유)와 출력·적정 평수, 안전 인증을 확인하세요"),
    (r"선풍기|서큘레이터", "바람 세기·소음과 무선이면 배터리 시간을 확인하세요"),
    (r"가습기(?!\s*용)", "물통 용량(L)과 세척하기 쉬운 구조인지 확인하세요"),
    (r"제습제", "용량(ml)과 개수를 보세요 — 개당 가격으로 비교하세요"),
    (r"요소수|워셔액", "용량(L)과 규격(인증)을 확인하세요 — 1L당 가격으로 비교하세요"),
    (r"와이퍼", "차종에 맞는 길이(mm)를 확인하세요"),
    (r"부동액|엔진\s*오일|오일\s*필터", "차종에 맞는 규격(사양)과 용량을 확인하세요"),
    (r"문풍지|외풍|단열|뽁뽁이", "붙일 곳의 길이·폭을 재고 고르세요 · 접착식인지 확인"),
    (r"지퍼백|위생\s*[백랩장]|크린랩|쿠킹\s*호일|종이\s*호일", "규격(cm)과 매수·길이(m)를 확인하세요 — 매당·m당 가격으로 비교하세요"),
    (r"고무\s*장갑|니트릴|위생\s*장갑|수세미|행주", "사이즈와 개수를 확인하세요"),
    (r"프라이팬|후라이팬|냄비|웍", "지름(cm)과 인덕션 사용 가능 여부를 확인하세요"),
    (r"밀폐\s*용기|보관\s*용기|유리\s*용기", "구성(개수·용량)과 전자레인지·오븐 사용 여부를 확인하세요"),
    (r"텀블러|보온병|물병", "용량(ml)과 보온·보냉 시간을 확인하세요"),
    (r"수건|(?<!키친)타월", "크기와 무게(g)를 확인하세요 — 장당 가격으로 비교하세요"),
    (r"이불|베개|매트리스|토퍼|러그|카펫|커튼|담요|블랭킷", "크기(싱글·퀸 등)와 소재·세탁 방법을 확인하세요"),
    (r"전구|LED\s*(?:등|전구|조명|바|스탠드)|(?<![가-힣])스탠드(?!형)|조명", "밝기(W·lm)와 소켓 규격을 확인하세요"),
    (r"건전지|(?<!보조)배터리", "규격(AA·AAA 등)과 개수를 확인하세요 — 개당 가격으로 비교하세요"),
    (r"우산|양산", "크기(살 길이)와 자동 여부를 확인하세요"),
    (r"^(?!.*(?:포함|증정)).*(?:가방|백팩|지갑|파우치)", "크기(가로·세로)와 소재를 확인하세요"),
    (r"양말|스타킹|타이즈", "켤레 수와 사이즈를 확인하세요 — 켤레당 가격으로 비교하세요"),
    (r"브라(?!운|이트|질)|팬티|속옷|내의|레깅스|잠옷|파자마", "사이즈 표와 소재를 확인하세요 · 묶음이면 장당 가격으로 비교하세요", ("fashion", "life", "home")),
    (r"장갑|머플러|목도리|비니", "소재(울·아크릴 등)와 사이즈를 확인하세요"),
    (r"슬리퍼|실내화|신발|운동화", "사이즈(mm) 범위와 교환 조건을 확인하세요"),
    (r"패딩|자켓|재킷|코트|후리스|플리스|(?<![가-힣])니트(?!릴)|가디건", "실측 사이즈와 소재를 확인하세요 · 옵션마다 가격이 다를 수 있어요"),
    (r"화장솜|코튼\s*패드|퍼프", "매수와 크기를 확인하세요 — 매당 가격으로 비교하세요"),
    (r"마사지기|안마기", "크기와 사용 방법(전동·수동)을 확인하세요"),
    (r"살균기|소독기", "크기·전원 방식과 A/S 조건을 확인하세요"),
    (r"(?<![가-힣])안대|온열\s*안대", "개수와 착용감(크기·밴드)을 확인하세요"),
    (r"토너|스킨(?!\s*베이지)|로션|에센스(?!웨어)|세럼|앰플|(?<!아이스)크림", "용량(ml)과 구성(본품·리필·미니)을 확인하세요 — 세트면 구성품을 하나씩 보세요", SKIN),
    (r"선물\s*세트|기획\s*세트|기초\s*세트|\d+종\s*세트", "구성품과 개수를 확인하세요 — 선물용이면 포장·쇼핑백 포함 여부도", ("beauty", "food", "season", "snack")))
CAT_TIPS = {"life": "개수·용량을 보고 소모품이면 단위가(롤당·매당·개당)로 비교하세요", "food": "중량·개수가 상품마다 달라요 — 100g당·개당 가격으로 비교하세요",
            "beauty": "구성(본품·리필·증정)과 용량·개수를 확인하세요", "kitchen": "규격(cm·용량)과 개수를 확인하세요", "laundry": "구성(개수·용량)과 크기를 확인하세요",
            "snack": "개별 포장 수와 총중량을 확인하세요", "coffee": "1개(1봉·1티백) 용량과 개수를 보세요 — 개당·100ml당 가격으로 비교하세요", "heat": "크기와 사용 시간·안전 인증을 확인하세요",
            "season": "중량·크기와 받는 날을 확인하세요", "home": "크기·무게 같은 규격을 확인하세요", "fashion": "사이즈와 소재를 확인하세요",
            "digital": "모델명·호환 규격·보증 조건을 확인하세요", "car": "차종·규격을 확인하세요", "pet": "아이 나이·크기에 맞는지(사료·간식은 원료) 확인하세요", "sport": "사이즈·무게·사용 공간을 확인하세요"}
COND_TIPS = ((r"와우", "와우 회원가면 일반 회원은 결제가가 달라요"), (r"쿠폰", "쿠폰 적용가예요 — 쿠폰이 끝나면 가격이 올라갈 수 있어요"),
             (r"선착순", "선착순 가격이라 일찍 끝날 수 있어요"), (r"(?<![\d,])[12]\s*\+\s*1(?![\d,])", "1+1·2+1은 받는 총수량으로 나눠 따져 보세요"),
             (r"오늘\s*(?:밤|하루)|하루\s*특가|오늘만", "오늘만 가격이라 내일은 달라질 수 있어요"), (r"냉동(?!실|고)|냉장(?!고)", "냉장·냉동 상품은 배송 방법과 받는 날을 확인하세요"))


def buy_tips(p, sh):
    """'고르는 기준' 2~3줄(TT-2 ⑤ — 칸마다 같은 글 X): ① 이름 낱말(ITEM_TIPS 첫 맞는 것 · 없으면 칸 CAT_TIPS) ② 글 조건(와우·쿠폰·선착순·1+1·오늘만·냉장/냉동 — 첫 맞는 것)
    ③ 지금 상태·몰(⏳ 대기 = 특가 때 가격 · 일시 품절 · 토스 = 게시 시점 · 네이버 = 멤버십·쿠폰) — 지어낸 사실 X(확인할 것만) · 2줄 밑이면 옵션·배송 줄로 채움."""
    name, text, shop = parse(title_of(p["text"]))[1], p["text"], shop_of(p)
    c = cat_of(p)
    out = [next((t for rx, t, *cs in ITEM_TIPS if re.search(rx, name) and (not cs or not c or c in cs[0])), CAT_TIPS.get(c, ""))]
    fresh = p["t"][:10] == time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)) and sh and sh[0] == 0  # '오늘만' = 오늘 올린 🔥 딜에만(며칠 지난 글·대기 X)
    out.append(next((t for rx, t in COND_TIPS if re.search(rx, text) and (fresh or not t.startswith("오늘만"))), ""))
    tg = re.match(r"[\d,]+원", p.get("tgt") or "")
    out.append("일시 품절이에요 — 다시 들어오면 판매 페이지에서 바로 살 수 있어요" if sh and sh[0] == 3
               else f"지금은 특가 대기 중이에요 — 특가 때 가격{f'({tg[0]})' if tg else ''}으로 돌아오면 🔥로 다시 올려요" if sh and sh[0] in (1, 2) and p.get("own")
               else "토스 가격은 게시 시점 기준이에요 — 지금 가격은 링크에서 확인하세요" if shop == "toss"
               else "네이버 멤버십·쿠폰 적용에 따라 결제가가 달라질 수 있어요" if shop == "naver" else "")
    out = list(dict.fromkeys(x for x in out if x))
    return (out + ["옵션(용량·개수)마다 가격이 달라요 — 고른 옵션의 최종가를 확인하세요", "배송비·도착 예정일도 결제 전에 같이 확인하세요"])[:max(2, len(out))]


def same_cat(i, p, bycat, skip=(), n=6):
    """딜 쪽 '같은 칸 다른 딜' 링크 4~6개(TT-2 ②): 같은 품목 칸 진열 상품(items 순서, 일시 품절 X) 중 칸 목록의 내 자리 다음부터 · 칸 없는 딜 = 🔥 지금 특가
    · 모자라면(4개 밑) 🔥로 채움 · 자기·같은 이름·위 카드(skip) X."""
    me, c = title_of(p["text"]), cat_of(p)
    pick = lambda xs, k: [x for x in xs if x[0] != i and x[0] not in skip and title_of(x[1]["text"]) != me][:k]
    xs, row = pick(bycat.get(c, []) if c else [], 10 ** 6), bycat.get(c, []) if c else []
    k = next((m for m, x in enumerate(row) if x[0] == i), i) % max(1, len(xs))  # 칸 목록에서 내 자리 다음부터(진열 밖 = 글 번호로) — 쪽마다 다른 이웃(같은 6개 X · 링크 고루)
    xs = (xs[k:] + xs[:k])[:n]
    xs += pick([x for x in bycat.get("", []) if x[0] not in {y[0] for y in xs}], 4 - len(xs)) if len(xs) < 4 else []
    if not xs:
        return ""
    m = CAT_META.get(c)
    head = f"{m[2]} {m[1]} 칸 다른 딜" if m and all(cat_of(x[1]) == c for x in xs) else "🔥 다른 딜 더 보기"
    row = lambda q, sh: (price_bits(q, sh)[0] + (f" · {sh[2].split(NOCHK)[0]}{NOCHK}" if sh[1] and NOCHK in sh[2] else f" · {int(q['t'][5:7])}/{int(q['t'][8:10])} 가격" + f" · {NOCHK}" * (NOCHK in sh[2]) if sh[1] is None and (q.get("own") or shop_of(q) == "toss") else "") * bool(price_bits(q, sh)[0])) or "⏳ 특가 대기"  # XX 리뷰: 못 찾은 상품 = 날짜 + '가격 확인 안 됨'(카드와 같게)
    return (f'<section class="sec chgb lk" aria-labelledby="samh"><h2 id="samh">{head}</h2><ul>'
            + "".join(f'<li><a href="{BASE}p/{j}.html"><span>{html.escape(parse(title_of(q["text"]))[1])}</span><b>{html.escape(row(q, sh))}</b></a></li>' for j, q, sh in xs) + "</ul></section>")


TOPIC_SLUGS = {  # 큐레이션 topic -> (주소, 보일 이름) — 주소 = 영문(Threads 링크) · 없는 topic = 't' + 해시 6자(events curation "slug"가 있으면 그것)
    "핫초코": ("hot-chocolate", "핫초코·코코아"), "아메리카노": ("americano", "아메리카노 스틱"), "율무차": ("yulmu-tea", "율무차"), "콜드브루": ("cold-brew", "콜드브루"),
    "유자차": ("yuja-tea", "유자차"), "보리차": ("barley-tea", "보리차·옥수수차"), "전통차": ("korean-tea", "전통차"), "LG뷰티": ("lg-beauty", "LG 뷰티 할인전"),
    "부모님선물": ("parents-gift", "부모님 선물 세트"), "남자스킨케어": ("men-skincare", "남자 스킨케어"), "머플러": ("muffler", "겨울 머플러"), "간편식": ("easy-meal", "간편식"),
    "냉동만두": ("frozen-dumpling", "냉동만두"), "그릭요거트": ("greek-yogurt", "그릭요거트"), "하루견과": ("daily-nuts", "하루견과"), "닭가슴살": ("chicken-breast", "닭가슴살"),
    "자동차소모품": ("car-supplies", "자동차 소모품"), "외풍차단": ("draft-stopper", "외풍 차단"), "사무실템": ("office", "사무실템"), "가을코디": ("fall-outfit", "가을 코디"),
    "겨울준비": ("winter-ready", "겨울 준비"), "욕실온풍기": ("bath-heater", "욕실 온풍기"), "햅쌀": ("new-rice", "햅쌀")}
TOPIC_MIN, TOPIC_MAX = 3, 8  # 주제 쪽 = 진열 상품 3개↑ · 표 최대 8개(Cowork '5~8개')
TOPIC_NAV, TOPIC_OF = {}, {}  # build가 채움: 칸 주소(slug) -> 주제 칩 HTML · 글 번호 -> (주소, 이름)
SEO_V2 = True  # 11/16 진우 '구글링 하면 잘 뜨게': 주제 쪽 제목·h1·설명 = 검색어형('… 가격 비교 — 단위당 순위 N개 (YYYY년 M월)') · 요약 + h2 3개 · 가이드↔주제 링크 · /guide/ 계절 먼저·h2·ItemList · /p/ 설명 = 확인 시각·주제 비교 · False = 지금처럼
GT_LINK = {"g2t": {}, "t2g": {}}  # build가 채움(SEO_V2): 가이드 slug -> (주제 slug, 이름) · 주제 slug -> [(가이드 slug, 품목)]
SEO_SEASON = r"전기요|온수매트|탄소매트|가습기|온풍기|히터|핫팩|성에|핸드크림|립밤|보습|패딩|내복|난방"  # 11~2월 /guide/ 먼저(겨울 품목)
SEO_BAN = r"최저가|역대|효능|효과|치료|무조건|써\s*보|써\s*봤|지금\s*바로|서두르"  # 자동 문구 금지 말(셀프체크)


def gt_match(tps, gs):
    """가이드 품목(q — guides.json)과 주제 이름이 서로 들어 있으면 짝(띄어쓰기·· 무시 · 2자↑) -> {"g2t": {가이드: (주제 slug, 이름)}, "t2g": {주제: [(가이드, 품목)]}} — 가이드 1개 = 최근 주제 1개."""
    nm = lambda x: re.sub(r"[\s·]+", "", str(x or ""))
    out = {"g2t": {}, "t2g": {}}
    for g in gs:
        q = nm(g.get("q"))
        t = next((t for t in tps if len(q) >= 2 and len(nm(t["name"])) >= 2 and (nm(t["name"]) in q or q in nm(t["name"]))), None)
        if t:
            out["g2t"][g["slug"]] = (t["slug"], t["name"])
            out["t2g"].setdefault(t["slug"], []).append((g["slug"], str(g.get("q")).strip()))
    return out
topic_key = lambda t: re.sub(r"[\s#]+", "", t) if isinstance(t, str) else ""


def topic_slug(e):
    """큐레이션 항목 -> 주제 쪽 주소 이름: events "slug"(영문 소문자·숫자·-) > TOPIC_SLUGS > 't' + topic 해시 6자(같은 topic = 늘 같은 주소) · topic 없음 = ''."""
    s, k = str(e.get("slug") or ""), topic_key(e.get("topic"))
    return s if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", s) else TOPIC_SLUGS[k][0] if k in TOPIC_SLUGS else "t" + hashlib.md5(k.encode()).hexdigest()[:6] if k else ""


def topics(it):
    """큐레이션 주제 쪽(TT-2 10/27 ⑥ — /c/t/주소.html): events curation topic마다 상품 = 그 글 상품(urls · 없으면 사진 img → 같은 사진의 진열 글 또는 events 진열 항목 링크·pid — 11/18 상품으로 짝)의 진열 상품(토스·일시 품절 X — 토스 = 다른 몰과 한 표 X)
    + 5개 밑이면 그 상품들의 events tag 상품으로 채움 · 단위가 싼 순(가장 많은 단위끼리, 없으면 뒤) 최대 TOPIC_MAX · TOPIC_MIN개 밑 = 쪽 X.
    -> [{"key","slug","name","es"(큐레이션 항목 시각 순),"xs","cat"}] 최근 큐레이션 먼저."""
    evs = ev_list()
    evs = evs if isinstance(evs, list) else []
    tag = {e["url"]: e["tag"].strip() for e in evs if isinstance(e, dict) and isinstance(e.get("url"), str) and isinstance(e.get("tag"), str) and e["tag"].strip() and e["tag"] != "정품"}
    live = [x for x in it if x[2][0] != 3 and shop_of(x[1]) != "toss"]
    ikey = lambda u: u.split("/image/", 1)[-1] if isinstance(u, str) else ""  # 11/18 사진 = 상품 열쇠(주소 앞·크기 표기 무시) — 봇이 진열 글 사진을 파트너스 API 사진으로 바꿔도 짝(주제 쪽이 비어 noindex 되던 것)
    byurl, bypid, byimg, evimg = {}, {}, {}, {}
    for x in live:
        byurl.setdefault(x[1].get("url"), x)
        if pid := cp_pid(x[1]):
            bypid.setdefault(pid, x)
        if im := img_of(x[1]):
            byimg.setdefault(ikey(im), x)
    for e in evs:  # events 진열 항목 = 처음 사진 그대로 → 그 링크·pid
        if isinstance(e, dict) and isinstance(e.get("url"), str) and isinstance(e.get("img"), str) and e["img"]:
            evimg.setdefault(ikey(e["img"]), []).append(e)
    pick = lambda u, pid="": byurl.get(u) or bypid.get(str(pid or cp_pid({"url": u})))
    gs = {}
    for e in sorted((e for e in evs if isinstance(e, dict) and e.get("curation") and topic_key(e.get("topic")) and (isinstance(e.get("img"), list) or isinstance(e.get("urls"), list)) and isinstance(e.get("at"), str)), key=lambda e: e["at"]):
        g = gs.setdefault(topic_key(e["topic"]), {"key": topic_key(e["topic"]), "es": [], "xs": {}, "slug": ""})
        g["es"].append(e)
        g["slug"] = g["slug"] or (e["slug"] if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", str(e.get("slug") or "")) else "")
        xs = ([pick(u) for u in e["urls"] if isinstance(u, str)] if isinstance(e.get("urls"), list) and e["urls"]  # 글 상품 링크가 있으면 그것
              else [byimg.get(ikey(u)) or next((x for v in evimg.get(ikey(u), []) if (x := pick(v["url"], v.get("pid")))), None) for u in e.get("img") or [] if isinstance(u, str) and u])
        for x in xs:
            if x:
                g["xs"].setdefault(x[0], x)
    out, used = [], set()
    for g in gs.values():
        xs = list(g["xs"].values())
        if len(xs) < 5:
            ts = {tag.get(x[1].get("url")) for x in xs} - {None}
            xs += [x for x in live if tag.get(x[1].get("url")) in ts and x[0] not in g["xs"]][:TOPIC_MAX - len(xs)]
        ups = {x[0]: unit_pair(x[1]) for x in xs}
        dom = collections.Counter(u[1] for u in ups.values() if u).most_common(1)
        dom = dom[0][0] if dom else None
        xs = sorted(xs, key=lambda x: (not ups[x[0]] or ups[x[0]][1] != dom, ups[x[0]][2] if ups[x[0]] else 0))[:TOPIC_MAX]
        slug = g["slug"] or topic_slug(g["es"][-1])
        if len(xs) >= TOPIC_MIN and slug not in used:
            used.add(slug)
            out.append({**g, "slug": slug, "name": TOPIC_SLUGS.get(g["key"], ("", g["es"][-1]["topic"].strip()))[1], "xs": xs,
                        "cat": collections.Counter(cat_of(x[1]) for x in xs).most_common(1)[0][0]})
    return sorted(out, key=lambda g: g["es"][-1]["at"], reverse=True)


SET_DAYS = 7  # 모음 쪽(c/s/) = 큐레이션 시각부터 7일


def set_pages(out, it, today):
    """11/5 진우 M2 — 묶음·큐레이션 글 링크 = 그 글에 나온 상품만 바로 보이는 쪽: events curation "set"(주소)·"urls"(글 상품 순서)·"set_title"(글 첫 줄과 같은 제목)
    -> /c/s/<set>.html = 그 상품만 글 순서대로(몰 1개 — 토스 글 = 토스만) · 진열에서 빠진 상품 = 안 보임 · SET_DAYS 지난 쪽 = 지움 · 사이트맵 X(noindex)."""
    os.makedirs(f"{out}/c/s", exist_ok=True)
    cut, byu, keep = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - SET_DAYS * 86400)), {x[1].get("url"): x for x in it}, set()
    for e in ev_list():
        if not (isinstance(e, dict) and e.get("curation") and isinstance(e.get("urls"), list) and re.fullmatch(r"[a-z0-9-]{1,60}", str(e.get("set") or "")) and str(e.get("at", "")) >= cut):
            continue
        xs, ti = [byu[u] for u in e["urls"] if u in byu], str(e.get("set_title") or e.get("topic") or "모음")
        xs = [x for x in xs if shop_of(x[1]) == shop_of(xs[0][1])]  # 몰 섞임 X(첫 상품 몰만 — 토스 글 = 토스만)
        mall = shop_of(xs[0][1]) if xs else ""
        go = f'{BASE}c/{mall}/?c={e.get("cat") or ""}&top={",".join(str(x[0]) for x in xs)}' if mall in ("coupang", "toss", "naver") else ""  # 11/5 진우 O: 몰 모음 쪽(c/toss/·c/coupang/) — 그 글 품목 칩 골라진 채 · 글 상품 맨 위 같은 순서
        body = (f'<h1 class="h">{html.escape(ti)}</h1><div class="t">{len(xs)}개 · 글에 나온 순서 · 가격은 결제 전 최종가 확인</div>'
                + (f'<script>location.replace({json.dumps(go)})</script><a class="btn2" href="{html.escape(go)}">{html.escape(ti.split(" (")[0])} 전체 보기 →</a>' if go else "")
                + (f'<div class="cards">{"".join(card(i, p, sh) for i, p, sh in xs)}</div>' if xs else '<p class="t">이 글 상품은 지금 진열에서 빠졌어요.</p>')
                + f'<a class="btn2" href="{BASE}c/">🗂️ 카테고리 더 보기 →</a>')
        open(f"{out}/c/s/{e['set']}.html", "w").write(page(ti, body, ti, f"{BASE}c/s/{e['set']}.html", cur="cats", noindex=True, ogt=ti))
        keep.add(e["set"] + ".html")
    for f in os.listdir(f"{out}/c/s"):
        if f.endswith(".html") and f not in keep:
            os.remove(f"{out}/c/s/{f}")


def topic_page(g, tps, today, now_k):
    """주제 쪽 본문(TT-2 ⑥): 제목 '📌 {이름} 단위가 비교' · 본문 3줄 = 큐레이션 글 머리 2줄(지금까지 나간 것 중 마지막 — 아직이면 첫 예약) + 비교 기준 1줄
    · 단위가 표(# · 상품 = 딜 쪽 링크 · 가격 · 단위가 · 확인 시각) · 카드 · 칸 더 보기 · 다른 주제 -> (제목, 설명, 본문, JSON-LD)."""
    es = [e for e in g["es"] if e["at"] <= now_k] or g["es"][:1]
    intro = []
    for l in (es[-1].get("text") or "").split("\n"):
        if re.search(r"—|\d[\d,]*\s*원|\d+\s*만\s*원", l):  # 상품 줄부터 = 머리 끝(큐레이션 가격은 그때 값 — 쪽엔 표의 지금 값만)
            break
        if l.strip():
            intro.append(l.strip())
    ups = [(x, unit_pair(x[1])) for x in g["xs"]]
    dom = collections.Counter(u[1] for _, u in ups if u).most_common(1)
    lab = dom and dom[0][1] >= 2 and next((re.match(r"\d+(?:\.\d+)?\s*[^\d\s]+?(?=당|\s)", u[0]) for _, u in ups if u and u[1] == dom[0][0]), None)  # 같은 단위 2개↑일 때만 '단위가 비교'
    n, md, what = len(g["xs"]), md_of(today), "단위가 비교" if lab else "모음"
    third = (f"핫딜픽이 진열 중인 {g['name']} {n}개를 {lab[0]}당 가격 싼 순으로 줄 세웠어요" + ("(단위가 다르거나 없는 상품은 뒤에)" if any(not u or u[1] != dom[0][0] for _, u in ups) else "") if lab else f"핫딜픽이 진열 중인 {g['name']} {n}개를 모았어요") + " · 가격은 표의 확인 시각 기준이라 결제 전 최종가를 확인하세요."
    when = lambda p: p.get("chk") or f'{int(p["t"][5:7])}/{int(p["t"][8:10])} 게시'
    old = lambda x: f' ({int(x[1]["t"][5:7])}/{int(x[1]["t"][8:10])} 기준)' if price_bits(x[1], x[2])[0] != parse(title_of(x[1]["text"]))[2].partition("/")[0].strip() else ""  # 단위가 = 올린 날 가격 기준(지금 가격과 다르면 표시)
    tr = "".join(f'<tr><td>{m}</td><td><a href="{BASE}p/{x[0]}.html">{html.escape(parse(title_of(x[1]["text"]))[1])}</a><small>{html.escape(when(x[1]))} 확인</small></td>'
                 f'<td>{html.escape(price_bits(x[1], x[2])[0] or "-")}</td><td>{html.escape(re.sub(r"원꼴$", "원", u[0]) + old(x) if u else "-")}</td></tr>' for m, (x, u) in enumerate(ups, 1))  # 폰 폭: 4칸(확인 시각 = 이름 아래)
    c = CAT_META.get(g["cat"])
    others = [o for o in tps if o["slug"] != g["slug"]]
    body = (f'<h1 class="h">📌 {html.escape(g["name"])} {what}</h1><div class="t">{n}개 · {md} 업데이트</div>'
            + '<div class="cin">' + "".join(f"<p>{html.escape(x)}</p>" for x in intro[:2] + [third]) + "</div>"
            + f'<div class="tw tt"><table><thead><tr><th>#</th><th>상품</th><th>가격</th><th>단위가</th></tr></thead><tbody>{tr}</tbody></table></div>'
            + f'<div class="cards">{"".join(card(i, p, sh) for i, p, sh in g["xs"])}</div>'
            + (f'<a class="btn2" href="{c_url(c[0])}">{c[2]} {c[1]} 특가 모음 더 보기 →</a>' if c else f'<a class="btn2" href="{c_url("hot")}">🔥 지금 특가 더 보기 →</a>')
            + (f'<nav class="recs" aria-label="다른 주제"><h3>📌 다른 주제 모음</h3>' + "".join(f'<a href="{BASE}c/t/{o["slug"]}.html">{html.escape(o["name"])}</a>' for o in others[:12]) + "</nav>" if others else ""))
    li = [{"@type": "ListItem", "position": m, "url": f"{BASE}p/{x[0]}.html", "name": parse(title_of(x[1]["text"]))[1], **({"image": img_of(x[1])} if img_of(x[1]) else {})} for m, (x, _) in enumerate(ups, 1)]
    if SEO_V2:
        return topic_v2(g, tps, today, ups, dom, lab, tr, c, others, li)
    top = ups and ups[0][1] and f" — 1위 {parse(title_of(ups[0][0][1]['text']))[1]} {re.sub(r'원꼴$', '원', ups[0][1][0])}" or ""
    desc = (f"{g['name']} {n}개 {lab[0]}당 값 비교{top}" if lab else f"{g['name']} {n}개 모음 — " + " · ".join(parse(title_of(x[1]["text"]))[1] for x in g["xs"][:3]))[:150]  # 11/7 진우 '구글 노출' ③: 첫 낱말 = 품목(감성 문구 X)
    return f"{g['name']} {what} {n}개 ({md}) | {TITLE}", desc, body, {"@context": "https://schema.org", "@type": "ItemList", "name": f"{g['name']} {what} ({md})", "itemListElement": li}


def topic_v2(g, tps, today, ups, dom, lab, tr, c, others, li):
    """SEO_V2 주제 쪽: 제목 '{이름} 가격 비교 — {단위}당·1개 값 순위 N개 (YYYY년 M월)'(60자 안 — 넘으면 줄임) · h1 '{이름} 가격 비교 — {단위}당 순위' · 설명 1위·값 · 요약(표 숫자 그대로 — 개수·같은 단위 범위·1위와 끝 순위 배·확인 시각)
    · h2 '한눈에 보는 순위'(표·카드) · '고를 때 볼 것'(규칙 2~3줄) · '같이 보면 좋은 쪽'(가이드·칸·다른 주제) -> (제목, 설명, 본문, JSON-LD). 단위 없음 = '… 특가 모음'."""
    n, nm, ym, tail = len(g["xs"]), g["name"], f"{today[:4]}년 {int(today[5:7])}월", f" | {TITLE}"
    name = lambda x: parse(title_of(x[1]["text"]))[1]
    vals = [(x, int(m[1].replace(",", ""))) for x, u in ups if lab and u and u[1] == dom[0][0] and (m := re.search(r"(\d[\d,]*)원", u[0]))]
    ck = max((x[1].get("chkt") or "" for x in g["xs"]), default="")
    when = f"{int(ck[5:7])}/{int(ck[8:10])} {int(ck[11:13])}시 확인" if re.match(r"\d{4}-\d\d-\d\d \d\d", ck) else f"{md_of(today)} 기준"
    if lab:
        unit = lab[0]
        h1 = f"{nm} 가격 비교 — {unit}당 순위"
        ti = next((t for t in (f"{nm} 가격 비교 — {unit}당·1개 값 순위 {n}개 ({ym})", f"{nm} 가격 비교 — {unit}당 순위 {n}개 ({ym})", f"{nm} 가격 비교 {n}개 ({ym})") if len(t + tail) <= 60),
                  f"{nm[:max(1, 60 - len(tail) - len(f' 가격 비교 {n}개 ({ym})'))]} 가격 비교 {n}개 ({ym})")
        desc = f"{nm} {n}개를 {unit}당 값으로 비교 — 1위 {name(vals[0][0])} {unit}당 {vals[0][1]:,}원 · 가격은 매일 확인" if vals else f"{nm} {n}개를 {unit}당 값으로 비교 · 가격은 매일 확인"
        lo, hi = (min(v for _, v in vals), max(v for _, v in vals)) if vals else (0, 0)
        summ = [f"비교 {n}개 · 같은 {unit} 단위 {len(vals)}개 기준 {unit}당 {lo:,}~{hi:,}원" if len(vals) >= 2 else f"비교 {n}개",
                (f"1위와 {len(vals)}위 차이 {hi / lo:.1f}배 · " if len(vals) >= 2 and lo else "") + f"가격 {when}"]
        rule = [f"같은 {unit} 단위끼리만 순위를 매겨요" + ("(단위가 다르거나 없는 상품은 표 뒤쪽에)" if len(vals) < n else "") + "."]
    else:
        h1, ti = f"{nm} 특가 모음", f"{nm} 특가 모음 {n}개 ({ym})"
        desc = f"{nm} {n}개 모음 — " + " · ".join(name(x) for x in g["xs"][:3]) + " · 가격은 매일 확인"
        summ, rule = [f"모은 상품 {n}개 · 가격 {when}"], ["단위 표기가 상품마다 달라서 순위 대신 모아 보여 드려요."]
    rule += ["용량·구성(묶음·리필·1+1)이 상품마다 달라서 옵션과 수량을 꼭 확인하세요.", "가격은 확인 시각 기준이라 바뀔 수 있어요 · 결제 전 최종가를 확인하세요."]
    gl = GT_LINK["t2g"].get(g["slug"], [])
    rel = ("".join(f'<a class="btn2" href="{BASE}guide/{s}/">📖 {html.escape(q)} 고르는 법 →</a>' for s, q in gl)
           + (f'<a class="btn2" href="{c_url(c[0])}">{c[2]} {c[1]} 특가 모음 더 보기 →</a>' if c else f'<a class="btn2" href="{c_url("hot")}">🔥 지금 특가 더 보기 →</a>')
           + (f'<nav class="recs" aria-label="다른 주제"><h3>📌 다른 주제 가격 비교</h3>' + "".join(f'<a href="{BASE}c/t/{o["slug"]}.html">{html.escape(o["name"])}</a>' for o in others[:12]) + "</nav>" if others else ""))
    body = (f'<h1 class="h">{html.escape(h1)}</h1><div class="t">{n}개 · {md_of(today)} 업데이트</div>'
            + '<div class="cin">' + "".join(f"<p>{html.escape(x)}</p>" for x in summ) + "</div>"
            + f'<section class="sec" aria-labelledby="tph1"><h2 id="tph1">한눈에 보는 순위</h2><div class="tw tt"><table><thead><tr><th>#</th><th>상품</th><th>가격</th><th>단위가</th></tr></thead><tbody>{tr}</tbody></table></div>'
            + f'<div class="cards">{"".join(card(i, p, sh) for i, p, sh in g["xs"])}</div></section>'
            + '<section class="sec" aria-labelledby="tph2"><h2 id="tph2">고를 때 볼 것</h2><ul class="tips">' + "".join(f"<li>{html.escape(x)}</li>" for x in rule) + "</ul></section>"
            + f'<section class="sec" aria-labelledby="tph3"><h2 id="tph3">같이 보면 좋은 쪽</h2>{rel}</section>')
    return ti + tail, desc[:150], body, {"@context": "https://schema.org", "@type": "ItemList", "name": f"{h1} ({ym})", "itemListElement": li}


CAT_INTRO = {  # c/ 칸 쪽 첫 문단(TT-2 ③ 10/27 — 검색어 '쿠팡 OO 특가'가 자연스럽게, 사실만: 모은 것 · 보이는 순서(🔥 먼저 — items) · 고를 때 볼 것) · 1쪽만 · 토스 = 다른 몰과 비교하는 말 X
    "life": "화장지·물티슈·세제·치약·샴푸·생리대처럼 매일 쓰는 생필품 특가를 모았어요. 쿠팡 생필품 특가를 비롯해 핫딜픽이 고른 상품 중 🔥 특가 중인 것부터 보여 드려요. 화장지는 롤당, 물티슈는 매당처럼 같은 단위로 비교해 보세요.",
    "food": "생수·라면·즉석밥·쌀·계란·우유 같은 식품·음료 특가를 골라 정리해요. 쿠팡 식품 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 묶음 상품은 개당·100g당 가격으로, 냉장·냉동 상품은 배송 조건까지 확인하세요.",
    "beauty": "선크림·클렌징·토너·마스크팩·핸드크림 같은 화장품·뷰티 특가 모음이에요. 쿠팡 화장품 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 용량·구성(1+1·기획 세트)이 상품마다 달라서 옵션을 꼭 확인하세요.",
    "kitchen": "프라이팬·밀폐용기·크린랩·지퍼백·고무장갑·수세미 같은 주방용품 특가를 모았어요. 쿠팡 주방용품 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 사이즈·구성은 옵션마다 다르니 결제 전에 확인하세요.",
    "laundry": "세탁세제·섬유유연제·표백제·빨래 건조대 같은 세탁용품 특가 모음이에요. 쿠팡 세제 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 대용량·리필 묶음은 1L당 가격으로, 드럼·일반 겸용 여부도 같이 확인하세요.",
    "snack": "과자·초콜릿·젤리·견과·핫초코 같은 간식 특가를 모았어요. 쿠팡 과자 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 박스·묶음 상품은 개당 가격으로 비교하고, 유통기한도 확인하세요.",
    "coffee": "커피믹스·아메리카노 스틱·원두·캡슐·콜드브루와 보리차·율무차·유자차·전통차·핫초코 같은 커피·차 특가를 모았어요. 쿠팡 커피 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 스틱·티백은 개당, 액상·병은 100ml(100g)당 가격으로 비교하세요.",
    "winter": "핫팩·손난로·전기요·온수매트·히터 같은 겨울 난방용품 특가를 모았어요. 쿠팡 핫팩 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 전기제품은 소비전력과 안전 인증을 상세 페이지에서 확인하세요.",
    "season": "귤·고구마·사과·햅쌀·굴처럼 지금 철 먹거리 특가 모음이에요. 쿠팡 제철 과일 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 신선식품은 중량·크기(과 수)·받는 날을 꼭 확인하세요.",
    "home": "모기·방충용품·수납함·청소포·매트·조명·문구 같은 생활·살림용품 특가를 모았어요. 쿠팡 생활용품 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 크기·호환 모델 같은 규격을 결제 전에 확인하세요.",
    "fashion": "양말·내의·슬리퍼·장갑·패딩 같은 패션·잡화 특가 모음이에요. 쿠팡 양말 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 묶음 상품은 켤레당 가격으로 비교하고, 사이즈·색상 옵션도 확인하세요.",
    "digital": "충전기·보조배터리·이어폰·청소기·가습기 같은 가전·디지털 특가를 모았어요. 쿠팡 가전 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 모델명·호환 규격·보증 조건을 상세 페이지에서 확인하세요.",
    "car": "요소수·워셔액·와이퍼·햇빛 가리개 같은 자동차용품 특가 모음이에요. 쿠팡 요소수 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 차종·규격(와이퍼 길이 등)을 꼭 확인하세요.",
    "pet": "강아지·고양이 사료·간식·배변봉투·스크래쳐 같은 반려동물 용품 특가를 모았어요. 쿠팡 반려동물 용품 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 아이 나이·크기에 맞는지, 사료·간식은 원료를 확인하세요.",
    "sport": "무릎 보호대·짐볼·아령·풀업바·스트레칭 기구 같은 운동·홈트 용품 특가 모음이에요. 쿠팡 홈트 용품 특가를 비롯해 🔥 특가 중인 상품부터 보여 드려요. 사이즈·무게·쓸 공간을 확인하세요.",
    "hot": "핫딜픽이 고른 상품 중 지금 특가 가격대인 것만 모았어요. 쿠팡·네이버·토스 특가를 한곳에서 보고, 🔁 표시는 특가 가격으로 다시 돌아온 상품이에요. 가격은 확인·게시 시점 기준이라 결제 전 최종가를 확인하세요."}


def rev_pids(out):
    """HHH① 구매후기 요약(hotdeal.review_post가 올린 뒤 docs/reviews.json{상품 번호: {at, text}}) -> (후기, {링크: 상품 번호}) — 링크 = cp_links.json 값·events 상품 번호."""
    try:
        revs = json.load(open(f"{out}/reviews.json")) if os.path.exists(f"{out}/reviews.json") else {}
        cl = json.load(open(CP_LINKS)) if revs and os.path.exists(CP_LINKS) else {}
    except ValueError:
        return {}, {}
    pids = {v: m[1] for k, v in cl.items() if isinstance(v, str) and (m := re.match(CP_PROD, k))} if revs else {}
    return revs, {**pids, **({u: v["pid"] for u, v in ev_info().items() if v.get("pid")} if revs else {})}


def rev_box(p, revs, pids):
    """p/ 쪽 '구매후기 요약 (M/D 기준)' 칸 — 같은 쿠팡 상품 번호 후기가 있을 때만, Cowork 본문 그대로(줄바꿈만) · 검색 로봇용 고유 내용."""
    m = re.match(CP_PROD, p.get("url") or "")
    r = revs.get(pids.get(p.get("url")) or (m and m[1]) or "")
    if not (isinstance(r, dict) and isinstance(r.get("text"), str) and re.match(r"\d{4}-(\d\d)-(\d\d)", str(r.get("at")))):
        return ""
    return (f'<section class="sec" aria-labelledby="rvh"><h2 id="rvh">구매후기 요약 ({int(r["at"][5:7])}/{int(r["at"][8:10])} 기준)</h2>'
            f'<p class="t">{"<br>".join(html.escape(l) for l in r["text"].split(chr(10)))}</p></section>')


def deal_card(i, p, extra="", tips=(), cur=None):
    """딜 쪽 본문(10/11 진우 '더 사고 싶게' · 10/24 개편): 썸네일 → 몰·시각 → 배지 → 이름 + 가격(h1 — TT-2 10/27) → 가격·얼마나 싼지·단위가 → extra(구성·기록 비교·확인 시각) → 큰 구매 버튼
    → 왜 골랐나요(코멘트·확인할 점) → 고르는 기준(tips — buy_tips)."""
    title, rest, cut = split_title(p["text"])
    if bundle_of(p) and p.get("items"):  # 묶음 쪽(10/31 진우): 상품마다 사진·가격·1개 값·한 줄·각자 구매 버튼(버튼 1개 + 글 나열 X)
        sub = rest.strip().split("\n")[0] if rest.strip() and not re.match(r"\d+\.", rest.strip()) else ""
        lis = "".join('<li class="bi">' + (f'<img src="{html.escape(im)}" alt="{html.escape(n, quote=True)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if im else '<span class="bx"></span>')
                      + f'<div><b>{k}. {html.escape(n)}</b><span class="pr">{html.escape(pr)}</span>' + (f'<small>{html.escape(un)}</small>' if un else "") + (f'<p>{html.escape(c)}</p>' if c else "")
                      + (f'<a class="btn" href="{html.escape(u)}" rel="nofollow sponsored noopener" target="_blank">구매하기</a>' if u else "") + "</div></li>"
                      for k, (n, pr, un, im, u, c) in enumerate(b_items(p), 1))
        return (f'<article class="card deal">{thumb(p)}<div class="s">{"쿠팡" if shop_of(p) == "coupang" else "핫딜"} · {int(p["t"][5:7])}월 {int(p["t"][8:10])}일 {p["t"][11:16]}</div>'
                f'<h1 class="dn"><a href="{BASE}p/{i}.html">{html.escape(bundle_head(p))}</a></h1>' + (f'<div class="u">{html.escape(sub)}</div>' if sub else "") + extra
                + f'<ol class="bl">{lis}</ol><p class="note">게시 시점 가격이에요 · 가격·재고는 바뀔 수 있어요 · 결제 전 최종가 확인</p></article>')
    store, name, price = parse(title)
    body = to_html(rest, [{**e, "offset": e["offset"] - cut} for e in p.get("entities") or [] if e["offset"] >= cut])
    up = unit_pair(p)
    url, sv, u = f"{BASE}p/{i}.html", saving(p["text"]), " · ".join(x for x in ((up[0] if up else unit_of(p)) and f"단위가 {up[0] if up else unit_of(p)}", steady_st(p["text"])) if x)  # 👍 = 한 달 구매·리뷰도 · 단위가 = 진열 💰 '1개 58원꼴'도(TT-2)
    if community(p.get("url")):  # 원글로 가는 버튼이면 이름을 정확히 + 원글이 지워져도 찾을 수 있게
        btn = (f'<a class="btn" href="{html.escape(p["url"])}" rel="nofollow noopener" target="_blank">📄 원글에서 구매 링크 보기</a>'
               f'<a class="btn2" href="{html.escape(find_url(title))}" rel="nofollow noopener" target="_blank">🔎 원글이 안 열리면 같은 상품 찾기</a>')
    elif p["text"].startswith("📋") and (p.get("url") or "").startswith("https://t.me/"):  # 행사 목록 글(url = 채널 글) = 구매 버튼 X
        btn = f'<a class="btn" href="{html.escape(p["url"])}" rel="noopener" target="_blank">📢 텔레그램에서 전체 목록 보기</a>'
    else:
        btn = f'<a class="btn" href="{html.escape(p["url"])}" rel="nofollow {"sponsored " if aff(p["url"]) else ""}noopener" target="_blank">{buy_label(title, p, cur)}</a>' if p.get("url") else ""
    main, _, ship = price.partition("/")
    posted, main = main.strip(), main if cur is None else cur  # TT-2: 진열 상태 가격(카드와 같음 — 확인가·토스 대기 숨김 '') = h1·큰 가격(올린 가격과 다른 '지금 가격'이 같은 쪽에 X)
    ship = {"무료": "무료배송", "무배": "무료배송"}.get(ship.strip(), ship.strip())
    if cur is not None and cur.strip() != posted:  # 지금 가격(확인가)이 올린 가격과 다름 = '다른 몰보다 얼마 쌈'·단위가는 올린 가격 기준(카드와 같게 비교 X · 단위가 = 그날 기준 표기)
        sv, u = None, re.sub(r"^단위가 ([^·]+?)(\s*·|$)", lambda m: f"단위가 {m[1]} ({int(p['t'][5:7])}/{int(p['t'][8:10])} 가격 기준){m[2]}", u)
    hero = (((f'<div class="hero"><span class="pr">{html.escape(main.strip())}</span>' if main.strip() else '<div class="hero">')
             + (f'<span class="ship">{html.escape(ship.strip())}</span>' if ship.strip() else "")
             + (f'<span class="sv">{sv[0]}보다 {sv[1]}↓</span>' if sv else "") + "</div>") if price else "") + (f'<div class="u">{html.escape(u)}</div>' if u else "")
    bd = badge_html(p) + (f'<b class="b2">▼ {DROPS[i][0]}% 내림 · {DROPS[i][1]} 기록 대비</b>' if i in DROPS else "")
    return (f'<article class="card deal">{thumb(p, True)}<div class="s">{html.escape(store or "핫딜")} · {int(p["t"][5:7])}월 {int(p["t"][8:10])}일 {p["t"][11:16]}</div>'
            + (f'<div class="bd">{bd}</div>' if bd else "") + f'<h1 class="dn"><a href="{url}">{html.escape(f"{name} {main.strip()}".strip() if price else title)}</a></h1>{hero}{extra}{btn}'
            + (f'<p class="note">가격·재고는 바뀔 수 있어요 · 결제 전 최종가 확인</p>' if btn else "") + f'<h3 class="why">왜 골랐나요</h3><p>{body}</p>'
            + (f'<h3 class="why">고르는 기준</h3><ul class="tips">{"".join(f"<li>{html.escape(t)}</li>" for t in tips)}</ul>' if tips else "") + "</article>")


NAVER_VERIFY = ("31caccebc9de97ffa6547f7d55966278daf9c469", "58af553d8879edfe3bc3a5189d9744ddc33bfcb9")  # 네이버 서치어드바이저 소유확인 — 값마다 meta 1줄(10/15 진우 'woori pd' 계정 = 두 번째, 첫 번째는 다른 계정일 수 있어 그대로)
INDEXNOW_KEY = "006bc1c3841997c43e929323233bc573"  # UU IndexNow(네이버 서치어드바이저·api.indexnow.org) 키 — 공개 파일 docs/<키>.txt(내용 = 키)라 비밀 아님 · 바꾸면 옛 키 파일은 빌드가 안 지움
GOOGLE_VERIFY = ""  # 구글 서치콘솔 'HTML 태그' content 값(10/14 진우 '검색 유입' — 진우 코드 오면 Cowork가 전달). 비면 출력 X


def ld_desc(text):
    """JSON-LD Product 설명(TT-2 리뷰): 코멘트 줄(summary)에서 이모지·기호·'⚠️ 확인할 점'·'오늘…' 문장(며칠 뒤에도 남는 쪽) 빼고 150자 안 낱말 끝에서 자름 · 없으면 ''."""
    s = re.sub(r"⚠️.*?(?=💰|✔|💡|$)", " ", summary(text, None))  # 안 자른 줄(150자 = 아래서 낱말 끝으로)
    s = re.sub(r"[^.!?]*오늘[^.!?]*[.!?]?", " ", re.sub(r"[^\w\s.,%·+\-()/~!?]", " ", s))
    s = re.sub(r"\s+", " ", s).strip(" ·")
    return s if len(s) <= 150 else s[:150].rsplit(" ", 1)[0]


def seo(i, p, cur=None):
    """딜 페이지 검색용 (제목, 설명, JSON-LD) — 10/14 진우 '검색 유입': '상품명 11,990원 (쿠팡) | 핫딜픽', '11,990원 · 개당 400원 · 쿠팡 · 10/14 게시 · 핫딜픽'
    (고지문·이모지 X), Product+Offer(가격 못 읽으면 X) — 판매처(몰)·쿠팡 사진(있으면)까지, 리뷰·별점은 안 넣음(지어내기 X)."""
    store, name, price = parse(title_of(p["text"]))
    if not re.search(r"\d원", price) and (m := re.search(r"\s*\((\d[\d,]{2,})\s*/[^()]*\)", name)):  # '(10,000/무료)'처럼 '원' 없는 가격
        price, name = m[1] + "원", (name[:m.start()] + name[m.end():]).strip()
    won = (re.search(r"\d[\d,]*원", price if cur is None else cur) or [""])[0]  # cur = 진열 상태 가격(딥 쪽 h1과 같게 — '' = 숨김)
    c, sm = CAT_META.get(cat_of(p)), ld_desc(p["text"])
    ld = won and json.dumps({"@context": "https://schema.org", "@type": "Product", "name": name, **({"image": img_of(p)} if img_of(p) else {}), **({"description": sm} if sm else {}), **({"category": c[1]} if c else {}),
                             "offers": {"@type": "Offer", "price": won[:-1].replace(",", ""), "priceCurrency": "KRW", "url": f"{BASE}p/{i}.html",
                                        **({"seller": {"@type": "Organization", "name": store}} if store else {})}}, ensure_ascii=False).replace("</", "<\\/")  # TT-2: + 설명(코멘트 줄)·품목 칸 — Offer = 가격·통화·판매처만(진우 — 재고 X)
    ck, up, tp = str(p.get("chkt") or ""), unit_pair(p), TOPIC_OF.get(i)
    sd = " · ".join(x for x in (won, re.sub(r"원꼴$", "원", up[0]) if up else unit_of(p), store, f"가격 확인 {int(ck[5:7])}/{int(ck[8:10])}" if re.match(r"\d{4}-\d\d-\d\d", ck) else f"가격 확인 {int(p['t'][5:7])}/{int(p['t'][8:10])}",
                                  tp and f"{tp[1]} 비교 있음") if x) if SEO_V2 else " · ".join(x for x in (won, unit_of(p), store, f"{int(p['t'][5:7])}/{int(p['t'][8:10])} 게시", TITLE) if x)  # 11/16 SEO_V2: 게시일 대신 확인 시각 + 주제 비교
    return (" ".join(x for x in (name, won, store and f"({store})") if x) + f" | {TITLE}",
            sd,
            ld and f'<script type="application/ld+json">{ld}</script>')


def summary(text, n=150):
    """검색 결과·RSS에 보일 설명: 제목 아래 코멘트 줄들(출처·🏆 배지 줄 빼고 한 줄로). 대가성 문구·제목 반복은 안 넣음(10/9 '구글·네이버 조회가 잘 안 돼')."""
    return " ".join([steady_st(text)] * bool(steady_st(text)) + [l.strip() for l in split_title(text)[1].split("\n") if l.strip() and not l.startswith(("출처:", "🏆 인기"))])[:n]


def steady_page(out):
    """👍 꾸준템 페이지(steady.html, 10/22 진우 '꾸준템 리스트'): 마지막 19:50 리스트(steady.json — hotdeal.steady_list가 씀) 그대로. 리스트가 아직 없으면 안 만듦 -> (주소, 날짜) 또는 None."""
    try:
        d = json.load(open(f"{out}/steady.json"))
    except (OSError, ValueError):
        return None
    link = lambda x: f"{BASE}p/{x['i']}.html" if x.get("i") is not None and urllib.parse.urlsplit(x["u"]).netloc in OY_HOSTS else x["u"]  # 올영 = 딜 페이지 거쳐(사이트 규칙 그대로)
    rows = "".join(f'<li><b>{html.escape(x["n"])}</b><br>💰 {html.escape(x["p"] or "가격은 링크에서 확인")}{" · " + html.escape(x["st"]) if x.get("st") else ""}<br>'
                   f'<a class="btn2" href="{html.escape(link(x))}" rel="nofollow sponsored noopener" target="_blank">구매하러 가기 →</a></li>' for x in d["items"])
    head = d.get("head") or "👍 꾸준히 주문 들어오는 것 모음"  # 품목 모음 날 = '💄 화장품 스테디셀러 모음'(10/24)
    body = (f'<section class="day" aria-labelledby="sth"><h2 id="sth">{html.escape(head)}</h2><div class="t">최저가는 아니어도 주문이 꾸준한 것 · '
            f'{int(d["at"][5:7])}/{int(d["at"][8:10])} {d["at"][11:16]} 게시 시점 가격 · 가격·재고는 바뀔 수 있어요</div><ol>{rows}</ol></section>')
    open(f"{out}/steady.html", "w").write(page(f"{head.split(' ', 1)[-1]} | {TITLE}", body, "최저가는 아니어도 주문이 꾸준한 생필품·화장품 모음(매일 저녁 갱신)",
                                               f"{BASE}steady.html", cur="fire", note="\n".join(d.get("notes") or [])))
    return f"{BASE}steady.html", d["at"][:10]


HASH_JS = """<script>(function(){var m={wait:'c/wait/',life:'c/life/',toss:'c/toss/',coupang:'c/coupang/',naver:'c/naver/',cats:'c/',beauty:'c/beauty/',food:'c/food/',kitchen:'c/kitchen/',laundry:'c/laundry/',women:'c/life/',snack:'c/snack/',season:'c/season/',home:'c/home/',fashion:'c/fashion/',digital:'c/digital/',heat:'c/winter/',brand:'c/hot/',days:'all.html',saved:'saved/',hot:'#fire'};
function go(){var h=location.hash.slice(1),t=document.getElementById('today'),ig=/instagram|threads/i.test(document.referrer)||/[?&](fbclid|igsh|utm_source=(ig|threads)|ref=(ig\\w*|th\\w*|link)(?=&|#|$))/.test(location.search)||/Instagram|Barcelona/.test(navigator.userAgent);try{h=decodeURIComponent(h)}catch(e){}
if(m[h]&&!document.getElementById(h)){if(m[h][0]==='#')location.replace(m[h]);else location.replace('/'+m[h]);return}if(t&&(ig||h==='today')){t.hidden=false;if(h==='today')t.scrollIntoView();else{var b=document.querySelector('main>.pb'),l=document.querySelector('main>.la');if(b)b.insertAdjacentElement('afterend',t);else if(l)l.insertAdjacentElement('beforebegin',t)}}}go();addEventListener('hashchange',go)})()</script>"""  # 10/24 개편 전 홈 #칸 주소(웹앱 바로가기·글 링크·프로필 #today) -> 새 쪽으로 · 인스타·Threads·/link(?ref=link)에서 오면 카드 번호 칸을 기획전 띠 바로 아래로(WW — 첫 화면, 띠 없으면 바로가기 위) · /#today = 그 칸으로 스크롤


ld_tag = lambda ld: '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>"  # 상품 이름에 '</script>'가 있어도 안 깨지게(seo()와 같게)
crumb = lambda *xs: ld_tag({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": k, "name": n, "item": u} for k, (n, u) in enumerate(((TITLE, BASE),) + tuple(x for x in xs if x), 1)]})  # 11/7 진우 '구글 노출' ③: c/·c/t·p 경로(홈 > 칸 > 쪽)


def clips_page(out):
    """진우용 네이버 클립 쪽 /clips/(10/29 진우 '하루 5~7개' — noindex·사이트맵 X·메뉴 X): docs/clips/clips.json(hotdeal.clip_post) 가장 최근 날 = 펼침, 그 전 날 = 접힘.
    카드마다 영상 미리보기 + 영상 저장(download) + 네이버용·유튜브용(yt 있을 때 — 10/30 쇼츠) 제목·설명 복사 줄 + 태그 검색어(쇼핑커넥트·유튜브 쇼핑에서 찾을 말) + 올릴 시각."""
    try:
        js = json.load(open(f"{out}/clips/clips.json"))
    except (OSError, ValueError):
        js = {}
    e, days = html.escape, sorted((d for d in js if re.fullmatch(r"\d{4}-\d\d-\d\d", d) and isinstance(js[d], list)), reverse=True)
    def card(d, c):
        k, f = f"{d}-{c['n']}", f"/clips/{d}/{e(c['file'])}"
        return (f'<li class="clp"><video src="{f}" controls playsinline preload="metadata"></video><b>{c["n"]}. {e(c["title"])}</b>'
                f'<small>올릴 시각 {e(c["at"])} · 태그 검색어: {e(" / ".join(c.get("tags") or []))}</small>'
                + (f'<small>유튜브 쇼츠 {e(yt["at"])} · 쇼핑 태그 찾을 이름: {e(" / ".join(yt.get("shop") or []))}</small>' if (yt := c.get("yt")) else "")
                + f'<div class="cbs"><a class="cb" href="{f}" download="hotdealpick_{d}_{e(c["file"])}">영상 저장</a></div>'
                f'<div class="cbs"><span class="cl">네이버용</span><button class="cb" type="button" data-copy="t{k}">제목 복사</button>'
                f'<button class="cb" type="button" data-copy="d{k}">설명 복사</button></div><textarea class="cp" id="t{k}" readonly>{e(c["title"])}</textarea>'
                f'<textarea class="cp" id="d{k}" readonly>{e(c["desc"])}</textarea>'
                + (f'<div class="cbs"><span class="cl">유튜브용</span><button class="cb" type="button" data-copy="yt{k}">제목 복사</button>'
                   f'<button class="cb" type="button" data-copy="yd{k}">설명 복사</button></div><textarea class="cp" id="yt{k}" readonly>{e(yt["title"])}</textarea>'
                   f'<textarea class="cp" id="yd{k}" readonly>{e(yt["desc"])}</textarea>' if yt else "") + '</li>')
    day = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    body = (f'<h1>네이버 클립 {day(days[0])} · {len(js[days[0]])}편</h1><ul class="clps">' + "".join(card(days[0], c) for c in js[days[0]]) + "</ul>" if days
            else "<h1>네이버 클립</h1><p>아직 오늘 클립이 없어요 — 매일 아침 6~7시에 만들어져요.</p>")
    body += "".join(f'<details><summary>{day(d)} 클립 {len(js[d])}편</summary><ul class="clps">' + "".join(card(d, c) for c in js[d]) + "</ul></details>" for d in days[1:])
    css = ("<style>.clps{list-style:none;padding:0;margin:0}.clp{margin:0 0 22px;display:grid;gap:6px}.clp video{width:100%;max-width:360px;border-radius:12px;background:#000}"
           ".clp small{color:var(--sub)}.cbs{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.cl{min-width:4.6em;font-weight:700;font-size:.9em}.cb{padding:9px 14px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:inherit;font:inherit;font-weight:700;text-decoration:none}"
           ".cp{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}</style>")
    js_copy = ("<script>document.addEventListener('click',function(ev){var b=ev.target.closest('[data-copy]');if(!b)return;var a=document.getElementById(b.getAttribute('data-copy'));"
               "function ok(){b.textContent='복사됨 ✓'}function old(){a.select();document.execCommand('copy');ok()}"
               "if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(a.value).then(ok,old)}else{old()}})</script>")
    return page(f"네이버 클립 · {TITLE}", body + js_copy, "진우용 네이버 클립 영상·문구", noindex=True, head=css)


EN_AFF, PRIVACY_DATE, PRIVACY_EMAIL = False, "2026-12-04", ""  # /en 제휴 승인 뒤 True = 구매 버튼(지역별)·'This page contains affiliate links.' · 개인정보처리방침 시행일(바뀌면 고침) · 문의 이메일(진우 확인 뒤)
HREF_KO_EN = f'<link rel="alternate" hreflang="ko" href="{BASE}"><link rel="alternate" hreflang="en" href="{BASE}en/"><link rel="alternate" hreflang="x-default" href="{BASE}">'
EN_AD = "Ad · We may earn a commission from links on this site."
EN_INTRO = "K-beauty, compared by price per ml. Real numbers, no hype."  # 12/4 진우 OK(해외 K-뷰티 준비) — 효능 말 X


def en_page(title, body, desc, url, alts):
    """영어 쪽 틀(10/30 진우 — 해외 판매 축): 한국어 사이트와 같은 s.css·로고·흰 바탕·핑크(아래 메뉴·검색 X) · hreflang(alts = {언어: 주소}) · 맨 아래 Privacy."""
    e = html.escape
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title><meta name="description" content="{e(desc[:150])}"><link rel="canonical" href="{url}">{"".join(f'<link rel="alternate" hreflang="{k}" href="{v}">' for k, v in alts.items())}
<meta property="og:site_name" content="HotdealPick"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc[:150])}"><meta property="og:type" content="website"><meta property="og:locale" content="en_US"><meta property="og:url" content="{url}"><meta property="og:image" content="{OG_IMG}">
{PWA_HEAD}{THEME_JS}<link rel="stylesheet" href="/s.css{CV}">{FONT_HEAD}{gc_tag()}<style>.en li{{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid var(--line)}}.en li img{{width:72px;height:72px;object-fit:contain;border-radius:12px;background:#fff;flex:none}}.en li b{{display:block}}.en .pm{{color:var(--pk);font-weight:800}}.en ul{{list-style:none;margin:0;padding:0}}.en a.go{{display:inline-block;margin-top:6px;padding:7px 12px;border-radius:10px;background:var(--btn);color:var(--btnt);text-decoration:none;font-weight:700;font-size:13px}}</style></head><body><main class="en">
<header class="hd"><div class="hr"><a class="lg" href="{BASE}en/"><img class="logo" src="/icons/logo-64.png{IV}" width="32" height="32" alt="" aria-hidden="true"><b>HotdealPick</b></a><a href="{BASE}" hreflang="ko" lang="ko" style="font-size:13px">한국어</a></div></header>
{body}
<footer><a href="{BASE}privacy/#en">Privacy policy</a> · <a href="{BASE}" hreflang="ko" lang="ko">한국어 사이트</a></footer></main></body></html>"""


PRIVACY = {"ko": ("개인정보처리방침", f"시행일 {PRIVACY_DATE} · 바뀌면 이 날짜를 고쳐요", (
    ("모으는 정보", "핫딜픽은 회원가입·로그인·입력 폼이 없어서 이름·연락처·이메일 같은 개인정보를 받지 않아요."),
    ("방문 통계", 'GoatCounter로 방문 수·페이지·유입 경로·구매 링크·배너 클릭 수를 셉니다. GoatCounter는 쿠키를 쓰지 않는 집계 도구예요(<a href="https://www.goatcounter.com/help/privacy">GoatCounter 방침</a>).'),
    ("이 기기에만 저장하는 것", "찜한 딜·화면 테마·화면 모양·이미 본 글 표시 같은 설정과 기록은 이 브라우저(localStorage·sessionStorage)에만 저장되고 서버로 보내지 않아요."),
    ("제휴 링크", "쿠팡 파트너스·토스쇼핑 쉐어링크·네이버 쇼핑 커넥트·올리브영 쇼핑 큐레이터·링크프라이스 제휴 링크가 있어요. 링크를 누르면 판매처나 제휴 네트워크가 자기 쿠키로 구매를 추적할 수 있고, 그 처리는 각 판매처·네트워크의 개인정보처리방침을 따라요. 해외 제휴 네트워크(Rakuten Advertising·FlexOffers 등)를 쓰게 되면 여기에 먼저 적어요."),
    ("상품 사진", "상품 사진은 판매처(쿠팡 등) 서버에서 바로 불러와요. 사진을 불러올 때 그 서버가 일반적인 접속 정보를 받을 수 있어요."),
    ("문의", '텔레그램 <a href="https://t.me/hotdeal_pick">@hotdeal_pick</a>' + (f" · 이메일 {html.escape(PRIVACY_EMAIL)}" if PRIVACY_EMAIL else "")))),
    "en": ("Privacy policy", f"Effective {PRIVACY_DATE} · we update this date when the policy changes", (
    ("What we collect", "HotdealPick has no sign-up, log-in or input forms, so we do not collect personal information such as names, phone numbers or email addresses."),
    ("Visit statistics", 'We count visits, pages, referrers and clicks on purchase links and banners with GoatCounter, an analytics tool that does not use cookies (<a href="https://www.goatcounter.com/help/privacy">GoatCounter privacy</a>).'),
    ("Stored only on your device", "Settings and markers such as saved deals, theme, layout and posts you have already seen are kept in your browser (localStorage and sessionStorage) and are not sent to our server."),
    ("Affiliate links", "Some links are affiliate links (Coupang Partners, Toss Shopping share links, Naver Shopping Connect, Olive Young Shopping Curator, LinkPrice). When you click one, the store or affiliate network may use its own cookies to track the purchase, under that store's or network's privacy policy. If we add overseas affiliate networks (such as Rakuten Advertising or FlexOffers), we will list them here first."),
    ("Product images", "Product images load directly from the store's servers (such as Coupang), which may receive standard connection information when an image loads."),
    ("Contact", 'Telegram <a href="https://t.me/hotdeal_pick">@hotdeal_pick</a>' + (f" · email {html.escape(PRIVACY_EMAIL)}" if PRIVACY_EMAIL else ""))))}


def privacy_body(lang):
    h, sub, secs = PRIVACY[lang]
    return f'<h1 class="h">{h}</h1><p class="t">{sub}</p>' + "".join(f'<section class="sec"><h2>{t}</h2><p>{x}</p></section>' for t, x in secs)


def en_items(out):
    """docs/en/items.json(Cowork가 채움) -> 쪽 목록 [{slug, title, intro, items:[{name, size, price_usd, per_ml, img, us_url, global_url, checked}]}] — 한 쪽(객체)·여러 쪽(목록) 다 받음, 깨진 것 = 뺌."""
    try:
        d = json.load(open(f"{out}/en/items.json"))
    except (OSError, ValueError):
        return []
    return [g for g in (d if isinstance(d, list) else [d]) if isinstance(g, dict) and re.fullmatch(r"[a-z0-9-]+", str(g.get("slug") or "")) and g.get("title") and isinstance(g.get("items"), list)]


def en_pages(out, today):
    """/privacy/(한)·/en/privacy/(영) + /en/(소개 · items.json 쪽 목록) + /en/<slug>/(1ml당 값 싼 순 · 사진 · 'Check final price at checkout (M/D, KST)') -> 사이트맵 [(주소, 날짜)].
    구매 버튼 = EN_AFF(제휴 승인 뒤)만 — 브라우저 시간대 America/* = us_url, 아니면 global_url(하나만 있으면 그것) + 맨 위 'This page contains affiliate links.'."""
    e, pv = html.escape, {"ko": f"{BASE}privacy/", "en": f"{BASE}en/privacy/"}
    write(out, "privacy/", page(f"개인정보처리방침 | {TITLE}", privacy_body("ko") + f'<div id="en" lang="en">{privacy_body("en")}</div>', "핫딜픽 개인정보처리방침(한국어·English) — 개인정보를 받지 않아요", pv["ko"],  # 12/4 /privacy = 한국어 + 영어(해외 제휴 심사)
                                head="".join(f'<link rel="alternate" hreflang="{k}" href="{v}">' for k, v in pv.items())))
    write(out, "en/privacy/", en_page("Privacy policy | HotdealPick", privacy_body("en"), "HotdealPick privacy policy — we do not collect personal information", pv["en"], pv))
    gs, pd = en_items(out), min(PRIVACY_DATE, today)  # 사이트맵 날짜 = 미래 X
    urls = [(pv["ko"], pd), (pv["en"], pd)]
    num = lambda v: float(v) if isinstance(v, (int, float)) or re.fullmatch(r"\d+(?:\.\d+)?", str(v or "")) else None
    md = lambda c: (m := re.match(r"\d{4}-(\d\d)-(\d\d)", str(c or ""))) and f"{int(m[1])}/{int(m[2])}"
    aff = EN_AFF and any(x.get("us_url") or x.get("global_url") for g in gs for x in g["items"] if isinstance(x, dict))
    note = '<p class="dis">This page contains affiliate links.</p>' if aff else ""
    go_js = ("<script>(function(){var us=/^America\\//.test((Intl.DateTimeFormat().resolvedOptions()||{}).timeZone||'');"
             "[].forEach.call(document.querySelectorAll('a.go'),function(a){var u=us?a.dataset.us:a.dataset.gl;if(u)a.href=u})})()</script>") if aff else ""
    alts = {"en": f"{BASE}en/", "ko": BASE, "x-default": BASE}
    for g in gs:
        xs = sorted((x for x in g["items"] if isinstance(x, dict) and x.get("name")), key=lambda x: (num(x.get("per_ml")) is None, num(x.get("per_ml")) or 0))
        rows = ""
        for x in xs:
            pu, pm, us, gl, img = num(x.get("price_usd")), num(x.get("per_ml")), x.get("us_url") or x.get("global_url"), x.get("global_url") or x.get("us_url"), str(x.get("img") or "")
            rows += ("<li>" + (f'<img src="{e(img)}" alt="{e(x.get("name") or "product")}" loading="lazy" referrerpolicy="no-referrer">' if img.startswith("https://") else "")
                     + f'<div><b>{e(str(x["name"]))}</b><span class="t">{e(str(x.get("size") or ""))}{f" · ${pu:,.2f}" if pu is not None else ""}</span><br>'
                     + (f'<span class="pm">${pm:.2f}/ml</span>' if pm is not None else "")
                     + (f'<br><span class="t">Check final price at checkout ({md(x.get("checked"))}, KST)</span>' if md(x.get("checked")) else "")
                     + (f'<br><a class="go" href="{e(gl)}" data-us="{e(us)}" data-gl="{e(gl)}" rel="sponsored nofollow">View price</a>' if aff and gl else "") + "</div></li>")
        url = f"{BASE}en/{g['slug']}/"
        write(out, f"en/{g['slug']}/", en_page(f"{g['title']} | HotdealPick", note + f'<h1 class="h">{e(str(g["title"]))}</h1><p>{e(str(g.get("intro") or ""))}</p><p class="t">Sorted by price per ml.</p><ul>{rows}</ul>' + go_js,
                                               str(g.get("intro") or g["title"]), url, {"en": url}))
        urls.append((url, max([str(x.get("checked"))[:10] for x in xs if md(x.get("checked"))] or [pd])))
    lst = "".join(f'<li><div><b><a href="{BASE}en/{g["slug"]}/">{e(str(g["title"]))}</a></b><span class="t">{e(str(g.get("intro") or ""))[:120]}</span></div></li>' for g in gs)
    write(out, "en/", en_page(f"{EN_INTRO} | HotdealPick", f'<p class="dis">{EN_AD}</p><h1 class="h">{EN_INTRO}</h1>' + ("" if aff else "<p>Affiliate links coming soon.</p>")
                              + (f'<ul>{lst}</ul>' if lst else ""), EN_INTRO, alts["en"], alts))  # 12/4: 광고 표시 늘 맨 위 · 제휴 승인(EN_AFF) 전 = 'coming soon' · 맨 아래 /privacy/#en
    urls.append((alts["en"], max([u[1] for u in urls[2:]] or [pd])))
    return urls


def write(out, rel, text):
    """docs/rel(…/ 로 끝나면 index.html) 쓰기 — 폴더 만들기 · 쿠팡 링크 = site 채널 링크(GGG — page() 아닌 쪽도)."""
    f = f"{out}/{urllib.parse.unquote(rel)}" + ("index.html" if rel.endswith("/") or not rel else "")
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
    open(f, "w").write(cp_swap(text, SITE_SUB))


MALL_BTN = (("coupang", "🚀 쿠팡", "로켓·와우 특가"), ("toss", "💙 토스", "하루특가·베스트"), ("naver", "💚 네이버", "쇼핑 특가"))  # 몰 버튼·쇼핑몰 칸(10/24 Cowork 포털형)
HOT_N, HOT_DAYS, DROP_MIN, DROP_BIG, DROP_N = 10, 3, 3, 30, 6  # 🔥 실시간 핫딜 탭마다 줄 수 · 가격 확인 n일 안만 · 📉 가격 내림 n%↑(30%↑ = 쿠팡 API로 옵션 맞을 때만) · 홈 줄 수
STAT_CHIPS = (("hot", "🔥 특가"), ("steady", "👍 꾸준템"), ("wait", "⏳ 대기"), ("drop", "📉 가격 내림"), ("today", "⏰ 오늘 마감"), ("top", "🏆 TOP 10"))  # 상태로 찾기(10/24 Cowork '변경 찾기')
DROPS = {}  # 글 번호 -> (▼%, 'M/D' 기록, 'M/D' 확인) — build가 채움(카드·딜 쪽 배지)


def won(s):
    """'10,430원 와우가' -> 10430(첫 'N원'), 없으면 0."""
    m = re.search(r"(\d[\d,]*)\s*원", s or "")
    return int(m[1].replace(",", "")) if m else 0


def md_of(d):
    """'YYYY-MM-DD…' -> 'M/D'."""
    return f"{int(d[5:7])}/{int(d[8:10])}"


def fresh_day(p, today):
    """가격 근거 날(YYYY-MM-DD): 진우 상품 = 확인 시각(chkt·chk 'M/D H시')·다시 특가 날, 그 밖 = 올린 날 — 가장 새것."""
    m = re.match(r"(\d{1,2})/(\d{1,2})", p.get("chk") or "")
    d = m and f"{today[:4]}-{int(m[1]):02d}-{int(m[2]):02d}"
    d = d and (d if d <= today else f"{int(today[:4]) - 1}{d[4:]}")  # 해 넘김(12/31 확인을 1/1에 봄)
    return max(x for x in ((p.get("chkt") or "")[:10], d or "", p.get("rehot") or "", p["t"][:10]) if x)


def price_day(p, today):
    """보이는 가격의 날(10/24 Cowork B — '🔁 10/13 가격' 토스가 🔥 2번째): 토스 = 올린 날(사이트엔 올린 가격만), 그 밖 = fresh_day."""
    return p["t"][:10] if shop_of(p) == "toss" else fresh_day(p, today)


def trust8(xs, today, n=8, key=None):
    """목록 위 n개에서 보이는 가격이 HOT_DAYS일 지난 🔥 빼기(홈 TOP 규칙을 목록에도 — 10/24 Cowork B '🔁 10/13 가격'): 위 n자리 = 그 밖 상품 순서대로, 옛 가격 🔥는 그 뒤(순서 그대로)."""
    since = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - (HOT_DAYS - 1) * 86400))
    xs = sorted(xs, key=lambda x: (x[2][0] != 0, x[2][0] == 0 and not img_of(x[1])))  # 11/5 진우: 🔥 칸 = 사진 있는 상품 먼저(사진 없는 스탠리 텀블러가 맨 위 X — 단계·순서는 그대로)
    ok = [x for x in xs if not (x[2][0] == 0 and price_day(x[1], today) < since)][:n]
    rest = [x for x in xs if x not in ok]
    return sorted(ok, key=key) + sorted(rest, key=key) if key else ok + rest  # key = 위 n자리·나머지 안에서만 다시 줄 세움(네이버 가전 먼저 — 옛 가격이 위로 X)


def brand(p):
    """같은 브랜드 판단 = 상품명 첫 낱말."""
    return (parse(title_of(p["text"]))[1].split() or [""])[0]


def mix(xs, n):
    """몰 섞기(쿠팡·토스·네이버·그 밖 돌아가며, 몰 안 순서 그대로) + 같은 브랜드 1개 -> 앞 n개(10/24 Cowork ② 신뢰)."""
    by = {}
    for x in xs:
        by.setdefault(shop_of(x[1]), []).append(x)
    its, out, seen = [iter(by[k]) for k in ("coupang", "toss", "naver", "") if k in by], [], set()
    while its and len(out) < n:
        for g in its[:]:
            x = next((x for x in g if brand(x[1]) not in seen), None)  # 같은 브랜드면 그 몰 다음 것(차례 안 잃게)
            if x is None:
                its.remove(g)
            elif len(out) < n:
                out.append(x)
                seen.add(brand(x[1]))
    return out


def cap2(xs, *shown):
    """같은 상품 홈에 최대 2번(10/24 진우 v3 ② — 블루나 물티슈 4번): 앞 칸들(shown — 우선순위 오늘 마감 > 🔥 > 📉 > 픽 > 꾸준템)에 이미 2번 나온 상품은 뺌 · 같은 상품 = 같은 주소(없으면 글 번호) · TOP 10·찜/본 줄은 셈 X."""
    n = collections.Counter(k for s in shown for k in {x[1].get("url") or x[0] for x in s})
    return [x for x in xs if n[x[1].get("url") or x[0]] < 2]


def uniq(xs, n):
    """같은 브랜드 1개 -> 앞 n개(순서 그대로)."""
    out, seen = [], set()
    for x in xs:
        if len(out) < n and brand(x[1]) not in seen:
            out.append(x)
            seen.add(brand(x[1]))
    return out


def short_note(p, sh, today):
    """목록형 줄 2줄째 회색: 단위가 > 확인 시각('19시 확인'·'10/23 확인') > 'M/D 가격'(토스 = 올린 날 가격)."""
    u = "" if sh[1] else unit_line(p)  # 지금가(확인가)가 있으면 글의 단위가 = 옛 가격 기준 -> X(카드 price_bits와 같음)
    if shop_of(p) == "toss":  # 토스 = 올린 날 표기 필수(단위가보다 먼저 — 말줄임에 안 잘리게)
        return f"{md_of(p['t'])} 가격" + (f" · {u}" if u else "")
    if u:
        return u
    if sh[1] and p.get("chk"):
        d, _, h = p["chk"].partition(" ")
        return f"{h} 확인" if h and d == md_of(today) else f"{p['chk']} 확인"
    return f"{md_of(p['t'])} 가격"


def row(i, p, sh, today, gc="", extra=""):
    """목록형 한 줄(68px — 10/24 Cowork 포털형): 썸네일 52 · 1줄 = 몰 글자(몰 색) + 🔁/⏰/▼ + 이름 말줄임 · 2줄 = 가격 굵게 + 빨강 라벨 + 회색(단위가·확인 시각·M/D 가격). 누르면 딜 쪽."""
    name, (shown, ex, _) = (bundle_head(p), b_price(p)) if bundle_of(p) else (parse(title_of(p["text"]))[1], price_bits(p, sh))
    k = shop_of(p)
    flag = "" if extra else "🔁 " if sh[4] else "⏰ " if day_end(p, today) else {1: "👍 ", 2: "⏳ "}.get(sh[0], "") if p.get("own") else ""  # 🆕 탭 대기 상품 = 카드 badge()처럼 · 📉 줄(extra) = 상태 표시 X(▼N%만 — 10/24 Cowork C)
    d = DROPS.get(i)
    pic, cr, _ = thumb(p, True).partition(f'<p class="pcr">{PHOTO_CREDIT}</p>')  # 11/7: 토스 사진(원본 그대로) = 출처 줄을 글 쪽 셋째 줄로
    return (f'<li class="r"><a href="{BASE}p/{i}.html"' + (f' data-gc="{gc}"' if gc else "") + f'>{pic}<span class="rt"><span class="l1"><b class="mk {k}">{html.escape(chip_of(p).split(" ")[0])}</b>{flag}{html.escape(name)}</span>'
            + f'<span class="l2">' + (extra or ((f"<b>{html.escape(shown)}</b>" if shown else "") + (f"<i>{html.escape(ex[0])}</i>" if ex else "") + (f'<i>▼{d[0]}%</i>' if d else "")
                                                 + f"<small>{html.escape(short_note(p, sh, today))}</small>")) + "</span>" + (f'<span class="l3">{PHOTO_CREDIT}</span>' if cr else "") + "</span></a></li>")


Q_CATS = ("life", "food", "beauty", "digital", "kitchen", "laundry", "snack", "coffee", "heat", "season", "home", "fashion", "car", "pet", "sport")  # 둥근 바로가기 2줄째 순서(진우 v3 — 가전 4번째)


def quick_nav(evs, dl_n, dl_end, top_live, evh=""):
    """둥근 바로가기 2줄(포털형 2차 ③ — N+스토어 참고: 46px 동그라미 + 11.5px 이름, 6개 + 7번째 반쯤 보이게 옆으로 밀기):
    1줄 ⏰ 오늘 마감('N개 남음' — 0개면 X, 자정 지나면 숨김) · 🏆 많이 본(GoatCounter 진짜 조회일 때만 — 아니면 'TOP 10') · 📉 가격 내림 · 🔁 다시 특가 · 🚀 쿠팡 · 💙 토스 · 💚 네이버 · 🎉 기획전(진행 중만)
    2줄 품목 12칸(Q_CATS) + ▦ 전체보기 · GoatCounter q/·mall/·cat/. C 혼합형(10/25) = 1줄만 + 끝에 ▦ 품목 전체(/c/)."""
    a = lambda href, e, n, gc, cls="", extra="", c="": f'<a class="q{cls}" href="{href}" data-gc="{gc}"><i aria-hidden="true"' + (f' style="--c:{c}"' if c else "") + f">{e}</i>{n}{extra}</a>"
    r1 = [a(c_url("today"), "⏰", "오늘 마감", "q/today", extra=f'<b class="qb" data-qend="{dl_end}">{dl_n}개 남음</b>' if dl_n else ""), a(c_url("top"), "🏆", "많이 본" if top_live else "TOP 10", "q/top"),
          a(c_url("drop"), "📉", "가격 내림", "q/drop"), a(c_url("rehot"), "🔁", "다시 특가", "q/rehot")] \
        + [f'<a class="q {k}" href="{c_url(k)}" data-gc="mall/{k}">{mall_logo(k)}{n.split()[1]}</a>' for k, n, _ in MALL_BTN] \
        + ([f'<a class="q evt" href="{evh or BASE + "e/" + evs[0]["slug"] + ".html"}" data-gc="mall/event"><i class="lw" aria-hidden="true">🎉</i>기획전</a>'] if evs or evh else []) + [a(f"{BASE}c/", "▦", "품목 전체", "cat/all", " qc")]  # W: 쇼핑몰·기획전 = 흰 동그라미 · ▦ = C 혼합형만(2줄 품목 대신)
    r2 = [a(c_url("coupang"), "🚀", "쿠팡 모음", "mall/coupang"), a(c_url("toss"), "💙", "토스 모음", "mall/toss")] \
        + [a(c_url(CAT_META[k][0]), CAT_META[k][2], CAT_META[k][1].split("·")[0].split()[0], f"cat/{CAT_META[k][0]}", c=CAT_META[k][3]) for k in Q_CATS] + [a(f"{BASE}c/", "▦", "전체보기", "cat/all")]  # 11/5 진우 O: 품목 줄 맨 앞 = 쿠팡·토스 모음
    return f'<nav class="qk" aria-label="바로가기"><div class="qr">{"".join(r1)}</div><div class="qr">{"".join(r2)}</div></nav>'


def mall_nav(evs, evh=""):
    """홈 몰 버튼 1줄(A 목록형 = 1차 — 10/24 Cowork 포털형): 🚀 쿠팡 · 💙 토스 · 💚 네이버 (+ 🎉 기획전 = 진행 중일 때만) -> 몰 쪽 · GoatCounter mall/몰."""
    return ('<nav class="mb" aria-label="쇼핑몰">' + "".join(f'<a class="m {k}" href="{c_url(k)}" data-gc="mall/{k}">{mall_label(k, n)}</a>' for k, n, _ in MALL_BTN)
            + (f'<a class="m evt" href="{evh or BASE + "e/" + evs[0]["slug"] + ".html"}" data-gc="mall/event"><i class="lw" aria-hidden="true">🎉</i>기획전</a>' if evs or evh else "") + "</nav>")  # evh = /events/(기획전 모음 — 10/25)


def pic_why(p):
    """홈 줄 사진이 아이콘인 사유 ('' = 사진 있음): 토스 = toss_noimg(판매자 요청) | 토스 확인 X(1일 안 썸네일 확인 없음·실패) · 네이버 = 규칙 · 그 밖 = 사진 없는 몰·쿠팡 사진 없음."""
    if "<img " in thumb(p, True):
        return ""
    s, v = shop_of(p), TOSSM.get(p.get("url"))
    if s == "toss":
        return "toss_noimg" if isinstance(v, list) and {str(v[0]), *(str(v[7]) for _ in [0] if len(v) > 7)} & noimg_ids() else "토스 확인 X"
    return "네이버(규칙)" if s == "naver" else "쿠팡 사진 없음" if s == "coupang" else "사진 없는 몰"


def hot_section(it, evi, today):
    """🔥 실시간 핫딜(10/24 Cowork 포털형 ⑤ + ② 신뢰): 🔥 상품 중 가격 근거(fresh_day)가 HOT_DAYS일 안 · 기획전 상품 X(배너로만) -> 탭 전체(몰 섞기)·몰별·🆕 새로 올라온(올린 순) 10줄씩, 같은 브랜드 1개.
    -> (HTML, 전체 탭 글 번호들)."""
    since = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - (HOT_DAYS - 1) * 86400))
    xs = [x for x in it if x[2][0] == 0 and x[0] not in evi and fresh_day(x[1], today) >= since]
    ys = [x for x in xs if price_day(x[1], today) >= since]  # 줄 = 보이는 가격도 3일 안(토스 = 올린 날 — 10/24 Cowork B)
    tabs = [("all", "전체", mix(ys, HOT_N))] + [(k, n, uniq(sorted((x for x in ys if shop_of(x[1]) == k), key=lambda x: k == "naver" and cat_of(x[1]) != "digital"), HOT_N)) for k, n, _ in MALL_BTN] \
        + [("new", "🆕 새로 올라온", uniq(sorted((x for x in it if x[2][0] != 3 and x[0] not in evi), key=lambda x: x[1]["t"], reverse=True), HOT_N))]
    tabs = [t for t in tabs if t[2]]
    if not tabs:
        return "", []
    why = collections.Counter(w for w in (pic_why(p) for i, p in {x[0]: x[1] for _, _, ys in tabs for x in ys}.items()) if w)
    print(f"home 사진 X {sum(why.values())}줄" + "".join(f" · {k} {n}" for k, n in why.most_common()))  # 11/7 진우 '홈페이지 사진은?': 아이콘 줄 사유(토스 확인 X·toss_noimg·사진 없는 몰·네이버 규칙)
    toss = any(shop_of(p) == "toss" for _, _, ys in tabs for _, p, _ in ys)
    return (f'<section class="sec" id="fire" aria-labelledby="fireh"><h2 id="fireh"><span>🔥 실시간 핫딜<small>{len(xs)}개</small></span><a class="more" href="{c_url("hot")}">전체 →</a></h2>'
            + '<div class="tabs" role="tablist" aria-label="몰">' + "".join(f'<button type="button" role="tab" aria-selected="{"true" if not j else "false"}" aria-controls="fp-{k}" data-t="{k}">{mall_label(k, n) if k in MALL_KO else n}</button>' for j, (k, n, _) in enumerate(tabs)) + "</div>"
            + "".join(f'<ol class="rows" role="tabpanel" id="fp-{k}" data-p="{k}"' + (" hidden" if j else "") + ">" + "".join(row(i, p, sh, today) for i, p, sh in ys) + "</ol>" for j, (k, _, ys) in enumerate(tabs))
            + (f'<p class="t tl">{TOSS_LINE}</p>' if toss else "") + f'<a class="all" href="{c_url("hot")}">실시간 핫딜 더 보기 →</a></section>'), [x[0] for k, _, ys in tabs if k == "all" for x in ys]  # 👍 칸에서 뺄 = 전체 탭 줄만


def top_list(posts, it, evi, gc_file="gc_top.json", top_file="top.json"):
    """🏆 TOP 10(10/24 Cowork): GoatCounter 최근 24시간 많이 본 순(hotdeal.gc_top -> gc_top.json, 3시간 안) — 10개 안 되면 반응 좋은 순(top.json Threads 조회 · 커뮤니티 pop)으로 채우고 머리를 '👍 반응 좋은 딜'로('많이 본' = 진짜 조회 데이터일 때만).
    품절·기획전 X, 같은 상품(주소·이름) 1번. -> (머리, 작은 글, [(i, p, sh)])."""
    pool = [x for x in it if x[2][0] != 3 and x[0] not in evi and not x[1]["text"].startswith("📋")]
    n = collections.Counter(u.split("?")[0] for u in {x[1].get("url") for x in it if x[1].get("url")})
    key = lambda u: u.split("?")[0] if n[u.split("?")[0]] == 1 else u  # 검색·클릭 주소(search/all·click.php)는 ?뒤가 상품 -> 그대로
    by = {key(x[1]["url"]): x for x in pool if x[1].get("url")}
    out, seen = [], set()
    def add(x):
        k = (x[1].get("url"), parse(title_of(x[1]["text"]))[1])
        if len(out) < 10 and not seen & set(k):
            out.append(x)
            seen.update(k)
    try:
        g = json.load(open(gc_file))
        ok = isinstance(g, dict) and g.get("at", "") >= time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 9 * 3600 - 3 * 3600))
    except (OSError, ValueError):
        g, ok = {}, False
    for u in (g.get("urls") or [])[:60] if ok else []:
        if isinstance(u, str) and key(u) in by:
            add(by[key(u)])
    if len(out) >= 10:
        return "🏆 많이 본 딜 TOP 10", f"최근 24시간 · {int(g['at'][11:13])}시 기준", out
    try:
        tj = json.load(open(top_file)).get("items") or []
    except (OSError, ValueError, AttributeError):
        tj = []
    a = [by[key(t.get("url") or "")] for t in tj if isinstance(t, dict) and key(t.get("url") or "") in by]
    b = sorted((x for x in pool if x[1].get("pop")), key=lambda x: -x[1]["pop"])
    for x in (x for t in itertools.zip_longest(a, b) for x in t if x):
        add(x)
    return "👍 반응 좋은 딜 TOP 10", "Threads 조회·커뮤니티 반응", out


def top_section(head, small, xs):
    """🏆/👍 TOP 10 칸: 2열 번호 목록(왼 1~5 · 오른 6~10, 1~3 빨강) — 몰 글자 색 + 이름 1줄 말줄임 · GoatCounter top/N."""
    return "" if not xs else (f'<section class="sec" id="t10" aria-labelledby="t10h"><h2 id="t10h"><span>{head}</span><small>{small}</small></h2><ol class="t10">'
                              + "".join(f'<li><a href="{BASE}p/{i}.html" data-gc="top/{n}"><b class="n{" r" if n <= 3 else ""}">{n}</b><b class="mk {shop_of(p)}">{html.escape(chip_of(p).split(" ")[0])}</b>'
                                        f'<span>{html.escape(parse(title_of(p["text"]))[1])}</span></a></li>' for n, (i, p, sh) in enumerate(xs, 1)) + f'</ol><a class="more2" href="{c_url("top")}">TOP 10 카드로 보기 →</a></section>')


def deadline_list(it, evi, today):
    """⏰ 오늘 마감(10/24 Cowork): 진열 🔥 중 오늘 밤 12시 끝(day_end — 토스 하루특가·선착순·'밤 12시까지') · 기획전 X(마지막 날은 행사 카드 1장) -> 할인 큰 순."""
    dr = lambda p: max([int(x) for x in re.findall(r"(\d{1,2})\s*%\s*(?:할인|↓)", p["text"])] or [0])
    return sorted((x for x in it if x[2][0] == 0 and x[0] not in evi and day_end(x[1], today)), key=lambda x: (-dr(x[1]), not img_of(x[1])))


def dl_card(i, p, sh, today):
    """오늘 마감 가로 카드(150px): 카드 + 위 '⏰ 3시간 12분 남음 · 하루특가'(END_JS가 자정까지 셈, 지나면 카드·칸 숨김)."""
    k = "하루특가" if re.search(r"하루\s*특가", p["text"]) else "선착순" if "선착순" in p["text"] else "오늘 마감"
    c = card(i, p, sh).replace(f'<div class="ex" data-end="{end_at(p)}">⏰ 오늘 밤 12시 마감</div>', "")  # 카드 안 '마감까지' 줄 = 위 한 줄과 겹침
    c = c.replace(f'<a href="{BASE}p/{i}.html">', f'<a href="{BASE}p/{i}.html" data-gc="deadline/{i}">', 1)  # 상품 링크만 셈(♡ 찜 X)
    return f'<div class="hc"><b class="cd" data-end="{end_at(p)}" data-k="{k}">⏰ 오늘 밤 12시 마감 · {k}</b>{c}</div>'


def deadline_section(xs, evs, today):
    """⏰ 오늘 마감 칸(머리 옆 '밤 12시까지', 없으면 칸 X): 가로 카드 + 기획전 마지막 날 = 행사 카드 1장."""
    end = calendar.timegm(time.strptime(today, "%Y-%m-%d")) + 86400 - 9 * 3600
    evc = [f'<a class="hc evc" href="{BASE}e/{g["slug"]}.html" data-gc="deadline/event"><b class="cd" data-end="{end}" data-k="기획전">⏰ 오늘 밤 12시 마감 · 기획전</b><span class="em" aria-hidden="true">🎉</span>'
           f'<b>{html.escape(ev_name(g))}</b><small>{"" if g.get("title") else f"핫딜픽이 고른 {ev_n(g)}개 · "}오늘 마감</small></a>' for g in evs if g["until"] == today]
    return "" if not (xs or evc) else (f'<section class="sec" id="dl" aria-labelledby="dlh"><h2 id="dlh"><span>⏰ 오늘 마감<small>{len(xs) + len(evc)}개</small></span><small>밤 12시까지</small></h2>'
                                       + f'<div class="hs">{"".join(evc)}{"".join(dl_card(i, p, sh, today) for i, p, sh in xs[:12])}</div>'
                                       + (f'<a class="more2" href="{c_url("today")}">오늘 마감 전체 →</a>' if len(xs) > 12 else "") + (f'<p class="t">{TOSS_LINE}</p>' if any(shop_of(p) == "toss" for _, p, _ in xs[:12]) else "") + "</section>")


def drops(posts, it, now_ts):
    """📉 가격 내려간 상품(10/24 Cowork): 쿠팡·네이버 진우 상품(진열 중, 일시 품절 X) 중 지금 확인가(now — 확인 chkt 24시간 안)가 처음 올린 가격(같은 링크 = 같은 구성, 첫 진우 글) 대비 DROP_MIN%↑ 내림.
    DROP_BIG%↑는 쿠팡 검색 API 가격(own_end cpp·cpt — 옵션 itemId 또는 이름 수량·용량 토큰이 맞은 것, 48시간 안)이 지금가 ±5% 또는 기록가×0.7 밑일 때만(아니면 hotdeal.drop_check가 관리자에게 — 옵션 바뀜 의심).
    토스 X(사람마다 가격 다름·API 가격 사이트 X). -> [(i, p, sh, 기록가, 지금가, ▼%, 'M/D' 기록, 'M/D' 확인)] 내림 큰 순."""
    first, out = {}, []
    for p in posts:
        if p.get("own") and p.get("url") and not p["text"].startswith("📋"):
            first.setdefault(p["url"], p)
    day = lambda h: time.strftime("%Y-%m-%d %H:%M", time.gmtime(now_ts + 9 * 3600 - h * 3600))
    for i, p, sh in it:
        if not p.get("own") or shop_of(p) not in ("coupang", "naver") or sh[0] == 3 or p["url"] not in first:
            continue
        f = first[p["url"]]
        base, nw = won(parse(title_of(f["text"]))[2]), won(p.get("now"))
        if not (base and nw and re.fullmatch(r"\d{4}-\d\d-\d\d ([01]\d|2[0-3]):[0-5]\d", p.get("chkt") or "") and p["chkt"] >= day(24)):  # 손으로 쓴 chk 모양 틀림 -> 빌드 멈춤 X
            continue
        pct = round((base - nw) * 100 / base)
        cpp = p.get("cpp") or 0
        if pct < DROP_MIN or pct >= DROP_BIG and not (cpp and (p.get("cpt") or "") >= day(48) and (abs(cpp - nw) <= nw * 0.05 or cpp <= base * 0.7)):
            continue
        rec = re.search(r"\((\d{1,2}/\d{1,2}) \d{1,2}시 (?:확인|가격)\)", f["text"])  # 첫 글 '(M/D H시 가격)' 줄 = 기록 날, 없으면 올린 날
        out.append((i, p, sh, base, nw, pct, rec[1] if rec else md_of(f["t"]), md_of(p["chkt"])))
    return sorted(out, key=lambda d: (-d[5], not img_of(d[1])))


def drop_section(ds, today, n=None):
    """📉 가격 내려간 상품 칸(머리 옆 '같은 구성 · 우리 기록 대비', 없으면 X): 줄 DROP_N개 — 취소선 기록가 → 지금가 + ▼N% + 'M/D 기록 대비 · M/D 확인'('N원 쌈' X) · GoatCounter drop/글."""
    lab = lambda p: (re.match(r"[\d,]+원\s*(\S.*)", p.get("now") or "") or ["", ""])[1]
    return "" if not ds else (f'<section class="sec" id="drop" aria-labelledby="droph"><h2 id="droph"><span>📉 가격 내려간 상품<small>{n or len(ds)}개</small></span><small>같은 구성 · 우리 기록 대비</small></h2><ol class="rows">'
                              + "".join(row(i, p, sh, today, f"drop/{i}", f"<s>{b:,}원</s> → <b>{n:,}원</b>" + (f"<i>{html.escape(lab(p))}</i>" if lab(p) else "") + f"<i>▼{d}%</i><small>{r} 기록 대비 · {c} 확인</small>")
                                        for i, p, sh, b, n, d, r, c in ds[:DROP_N]) + f'</ol><a class="more2" href="{c_url("drop")}">가격 내려간 상품 전체 →</a></section>')


PRICE_HIST, PH_DAYS, PH_NEAR, PH_DUE = "price_hist.json", 180, 3, 3  # 쿠팡 가격 추적(10/30 진우 '가격 변화를 꾸준하게 · 전문적인 걸 보는 느낌'): 저장소 루트(공개 가격만) · 상품당 최근 180일 · 기록 최저 +3% 안 = 근접 · 추적 우선 3일에 1번 확인(hotdeal.cp_price)
PH_JUMP, PH_XSRC = 2.5, 1.25  # 출처가 다른 가격(Cowork·게시 = 화면가 ↔ 봇 API 가격 — 즉시할인·옵션 기준이 달라 10/30 실데이터 +50% 거짓 오름 다수)이 25%↑ 차이 = 이어 비교 X ·  같은 표시로 이어 본 가격이 2.5배↑ 차이 = 옵션·단위가 바뀐 것(Cowork 10/24 1,250 → 9,390 와우가 같은) — 쪽·차트는 그 뒤만
ph_t = lambda s: s[2:4] + s[5:7] + s[8:10] + s[11:13]  # 'YYYY-MM-DD HH:MM'(KST) -> 'YYMMDDHH'
ph_now = lambda ts: time.strftime("%y%m%d%H", time.gmtime(ts + 9 * 3600))  # 초 -> 'YYMMDDHH'(KST)
ph_last = lambda r: r[4] if len(r) > 4 else r[0]  # 줄 [처음, 가격, 표시, 출처(, 마지막 확인, 확인 수)]
ph_n = lambda r: r[5] if len(r) > 5 else 1


def ph_load():
    """price_hist.json -> {키: 줄들} — 없거나 깨짐 = {}(빌드 멈춤 X)."""
    try:
        h = json.load(open(PRICE_HIST))
        return h if isinstance(h, dict) else {}
    except (OSError, ValueError):
        return {}


def ph_key(e, url):
    """events 항목(ev_info 값) -> 추적 키: 'pid:옵션 itemId' · 옵션 없음 = 그 링크 주소(같은 상품 다른 옵션 링크가 한 줄에 섞이지 않게 — 옵션이 나중에 생기면 새 줄) · pid 없음 = ''."""
    return "" if not e.get("pid") else f"{e['pid']}:{e['item']}" if e.get("item") else url


def ph_price(s):
    """'12,900원 와우가' -> (12900, 'w') · 쿠폰 = 'c' · '~'(여러 옵션 '부터') = (0, '')."""
    w = won(s)
    return (0, "") if not w or re.search(r"\d\s*원\s*~", s) else (w, "w" if "와우" in s else "c" if "쿠폰" in s else "")


def ph_add(h, key, t, price, mk="", src="api"):
    """가격 1번 봄 -> h[key] 줄(시간순): [처음 'YYMMDDHH', 가격, 표시(w 와우·c 쿠폰·'' 일반), 출처(api 봇 검색·cw Cowork·post 게시·gold 골드박스)(, 마지막 확인, 확인 수)]
    같은 표시끼리 이어 봄: 앞 줄과 가격이 같으면 줄 추가 X(마지막 확인·수만) · 그 줄 안 시각대 = 이미 있음(멱등 — 매 실행 같은 값을 다시 넣어도 그대로). -> 바뀌었으면 True."""
    if not key or not price:
        return False
    rows = h.setdefault(key, [])
    same = [r for r in rows if r[2] == mk]
    if any(r[0] <= t <= ph_last(r) and r[1] == price for r in same):
        return False
    pv = max((r for r in same if r[0] <= t), key=lambda r: r[0], default=None)
    nx = min((r for r in same if r[0] > t), key=lambda r: r[0], default=None)
    if pv and pv[1] == price:
        pv[4:] = [max(ph_last(pv), t), ph_n(pv) + 1]
    elif nx and nx[1] == price:  # 늦게 들어온 옛 값(백필 등) = 뒤 줄 처음을 앞으로
        nx[4:], nx[0] = [ph_last(nx), ph_n(nx) + 1], t
    else:
        rows.append([t, price, mk, src])
    rows.sort(key=lambda r: r[0])
    return True


def ph_events(h, ev):
    """Cowork events now·chk(ev = {주소: 항목}) -> 'cw' 줄 수. 옵션 '~' 가격·chk 모양 틀림 = X."""
    n = 0
    for u, e in ev.items():
        p, mk = ph_price(e.get("now") or "")
        if re.fullmatch(r"\d{4}-\d\d-\d\d [0-2]\d:[0-5]\d", e.get("chk") or ""):
            n += ph_add(h, ph_key(e, u), ph_t(e["chk"]), p, mk, "cw")
    return n


def ph_posts(h, posts, ev):
    """진우 쿠팡 글 처음 올린 가격(같은 링크 첫 글 제목 가격 첫 조각) -> 'post' 줄 수."""
    first = {}
    for p in posts:
        if p.get("own") and p.get("url") in ev and not p["text"].startswith("📋") and shop_of(p) == "coupang":
            first.setdefault(p["url"], p)
    n = 0
    for u, p in first.items():
        pr, mk = ph_price(parse(title_of(p["text"]))[2].split("/")[0].split(" · ")[0])
        n += ph_add(h, ph_key(ev[u], u), ph_t(p["t"]), pr, mk, "post")
    return n


def ph_trim(h, now_ts):
    """상품당 최근 PH_DAYS일(마지막 확인 기준) — 빈 키 지움 -> 지운 줄 수."""
    cut, n = ph_now(now_ts - PH_DAYS * 86400), 0
    for k in list(h):
        keep = [r for r in h[k] if ph_last(r) >= cut]
        n += len(h[k]) - len(keep)
        if keep:
            h[k] = keep
        else:
            del h[k]
    return n


def ph_pts(rows):
    """쪽·차트에 쓸 확인 점 [(YYMMDDHH, 가격, 표시, 출처)] 시간순(파일은 그대로): 줄 처음·마지막 확인 둘 다(늦게 든 옛 값으로 줄이 겹쳐도 실제 본 순서대로)
    · 같은 표시로 이어 본 가격이 PH_JUMP배↑(출처가 다르면 — Cowork·게시 ↔ 봇 API — PH_XSRC배↑) 차이 = 옵션·단위가 바뀐 것으로 보고 그 뒤만 · 와우·쿠폰가가 일반가(가운데 값)와 PH_JUMP배↑ 차이 = 뺌."""
    P = sorted([(r[0], r[1], r[2], r[3]) for r in rows or []] + [(r[4], r[1], r[2], r[3]) for r in rows or [] if len(r) > 4 and r[4] != r[0]], key=lambda p: p[0])
    if not P:
        return P
    api = lambda p: p[3] in ("api", "best", "gold")
    far = lambda a, b, k=PH_JUMP: max(a[1], b[1]) >= k * min(a[1], b[1])
    cut = max((b[0] for mk in {p[2] for p in P} for s in [[p for p in P if p[2] == mk]] for a, b in zip(s, s[1:]) if far(a, b, PH_JUMP if api(a) == api(b) else PH_XSRC)), default="")
    P = [p for p in P if p[0] >= cut]
    mk = "" if any(p[2] == "" for p in P) else P[-1][2]
    base = sorted(p[1] for p in P if p[2] == mk)
    return [p for p in P if p[2] == mk or not far(p, (0, base[len(base) // 2]))]


def ph_stat(rows, now_ts):
    """추적 줄 -> 숫자(없으면 None): 기준 s = 일반가 확인 점(와우·쿠폰가는 조건이 있어 따로 — 섞으면 오르내림이 거짓), 일반가가 없으면 마지막 점 표시
    now 지금가(마지막 확인) · low 기록 최저(확인한 시점 중)·lt 그 날 · avg 평균(확인 점) · n 확인 수(전부) · last 마지막 확인 · d7 7일 전 대비 % · dn 오늘 내려감 · near 기록 최저 +PH_NEAR% 안(확인 2회↑ · 한 번도 안 바뀜 X)."""
    P = ph_pts(rows)
    if not P:
        return None
    mk = "" if any(p[2] == "" for p in P) else P[-1][2]
    s = [p for p in P if p[2] == mk]
    now, t7 = s[-1][1], ph_now(now_ts - 7 * 86400)
    then = next((p[1] for p in reversed(s) if p[0] <= t7), s[0][1])
    lo, k, n = min(s, key=lambda p: (p[1], p[0])), len(s) - 1, sum(map(ph_n, rows))
    while k and s[k - 1][1] == now:  # 지금 가격이 처음 보인 점
        k -= 1
    return {"mk": mk, "s": s, "now": now, "low": lo[1], "lt": lo[0], "avg": round(sum(p[1] for p in s) / len(s)), "n": n, "last": P[-1][0],
            "d7": round((now - then) * 100 / then), "dn": k > 0 and s[k][0][:6] == ph_now(now_ts)[:6] and now < s[k - 1][1],
            "near": n >= 2 and max(p[1] for p in s) > lo[1] and now * 100 <= lo[1] * (100 + PH_NEAR)}


STATUS_DROP, STATUS_MISS, STATUS_FAIL = 20, 5, 30  # D 이상 = 진열·사이트맵 어제보다 20%↑ 줄어듦 · 빠진 진우 쿠팡 상품 5개↑ · 쿠팡 변환 실패 30개↑ · 어제 10개↑이던 몰이 0


def site_status(out, posts, it, urls, now_ts):
    """D(10/30 Cowork 10:00 사이트 점검 이관 — git 읽어 계산하던 것): docs/status.json = 전체 글 · 진열 수 · 몰·칸별 수 · 날짜별 진열·사이트맵 수(8일 — 어제 대비)
    · 빠진 진우 상품(events 진우 쿠팡 상품 글이 있는데 진열에 없음 — 판매 종료·변환 실패 빼고) · cp_fail 수 · 사이트맵 수 · warn(이상만 — hotdeal.status_dm이 10시 뒤 관리봇 1번). 숫자·이름만(가격·수수료 X)."""
    try:
        old = json.load(open(f"{out}/status.json"))
    except (OSError, ValueError):
        old = {}
    today = time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600))
    yday = time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600 - 86400))
    try:
        fail = json.load(open("cp_fail.json"))
    except (OSError, ValueError):
        fail = []
    fp = {str(x.get("pid")) for x in fail if isinstance(x, dict)} if isinstance(fail, list) else set()
    shown, have = {p.get("url") for _, p, _ in it}, {p.get("url"): p for p in posts if p.get("own")}
    miss = [parse(title_of(have[u]["text"]))[1] for u, e in ev_info().items() if e.get("pid") and u in have and u not in shown and e["pid"] not in fp
            and not (e.get("end", "9") <= today and e.get("why", "gone") in ("gone", "issue")) and shop_of(have[u]) == "coupang"]
    mall, cat = collections.Counter(shop_of(p) for _, p, _ in it), collections.Counter(cat_of(p) or "etc" for _, p, _ in it)
    days = {d: v for d, v in (old.get("days") or {}).items() if d >= time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600 - 8 * 86400))}
    days[today] = {"site": len(it), "sitemap": len(urls), "mall": dict(mall)}
    y, warn = days.get(yday), []
    for k, lab in (("site", "진열"), ("sitemap", "사이트맵")):
        if y and y.get(k) and days[today][k] * 100 < y[k] * (100 - STATUS_DROP):
            warn.append(f"{lab} {y[k]} → {days[today][k]}개(어제보다 {round((y[k] - days[today][k]) * 100 / y[k])}% 줄어듦)")
    warn += [f"{m} 진열 0개(어제 {n}개)" for m, n in ((y or {}).get("mall") or {}).items() if n >= 10 and not mall.get(m)]
    ds = [days.get(time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600 - k * 86400))) for k in (3, 2, 1, 0)]  # 10/31 진우 '상품은 꾸준하게 웹사이트': 3일 전 → 오늘 진열 수가 3번 연속 줄면
    if all(ds) and all(a["site"] > b["site"] for a, b in zip(ds, ds[1:])):
        down = [f"{m} {n}→{ds[-1].get('mall', {}).get(m, 0)}" for m, n in (ds[0].get("mall") or {}).items() if ds[-1].get("mall", {}).get(m, 0) < n]
        warn.append(f"진열 3일 연속 줄어듦 {' → '.join(format(d['site'], ',') for d in ds)}개 · 줄어든 몰 {' · '.join(down) or '없음'} · 변환 실패 {len(fp)}개")
    if len(miss) >= STATUS_MISS:
        warn.append(f"빠진 진우 쿠팡 상품 {len(miss)}개(예: {' · '.join(miss[:3])})")
    if len(fp) >= STATUS_FAIL:
        warn.append(f"쿠팡 변환 실패 {len(fp)}개(cp_fail.json)")
    nset = json.load(open("nset.json")) if os.path.exists("nset.json") else {}
    ns = [x for x in (nset.get("items") or []) if isinstance(x, dict)] if isinstance(nset, dict) and nset.get("d") == today else []  # 오늘 구성(new·mix = 새 구성 · old = 기존 상품 구성)
    json.dump({"at": time.strftime("%Y-%m-%d %H:%M", time.gmtime(now_ts + 9 * 3600)), "posts": len(posts), "site": len(it), "mall": dict(mall), "cat": dict(cat),
               "missing": len(miss), "missing_names": miss[:20], "cp_fail": len(fp), "sitemap": len(urls), "days": days, "warn": warn,
               "nset": ns, "nset_n": f"새 구성 {sum(x.get('k') != 'old' for x in ns)} · 기존 상품 구성 {sum(x.get('k') == 'old' for x in ns)}"}, open(f"{out}/status.json", "w"), ensure_ascii=False, indent=0)  # 10/31 14:10 Cowork 보고 줄
    return warn


TOSS_HOME_N = 10  # 11/7 진우 '토스 제품 홈페이지에 올리자': 홈 💙 토스 특가 가로 카드 수
TOSS_HOME_FIRST = ("food", "snack", "coffee", "season", "life", "home", "kitchen", "laundry", "digital", "heat")  # 11/8 진우 '응 진행하자'(실제 판매 = 식품·생활·육아·가전 · 뷰티 0): 이 칸 먼저(육아 = 생필품 칸)
TOSS_HOME_CAT, TOSS_HOME_BEAUTY = 3, 2  # 한 칸 최대 3개 · 뷰티 최대 2개


TOSS_EV_CH_FROM, TOSS_EV_DAYS = "2026-12-04", 2  # 12/4 운영: 진우 토스 예약 틀(url toss.shopping/_m · name · deal · shelf · text) — 이 날부터 = 채널 예약(hotdeal) · 토스 상품 API 끔 동안 사이트 = at 날짜부터 · 하루특가(M/D만) 그날 · 나머지(BEST) at + N일까지(ev_info tev · shelf)
TOSS_HOME_DAYS = 3  # 11/18 Cowork: 홈 '💙 토스 특가' = 마지막 확인(다시 확인·다시 특가 포함 — fresh_day) 3일 안만 · 넘은 것 = 홈 칸 X(c/toss/엔 날짜 표기로 그대로)


def toss_home(it, evi, *shown, today=None, drop=None):
    """11/7 홈 '💙 토스 특가'(🔥 아래 가로 카드): 토스만(쿠팡·네이버 X) · 사진 있는 것만(toss_img — 원본 + '사진: 토스쇼핑') · 🔥 특가 중 할인 큰 순 먼저 -> 👍 꾸준템 ·
    같은 브랜드 1개 · 같은 상품 홈 최대 2번(cap2 — 앞 칸 shown) · 기획전 X · tid(토스 API 상품)는 site_ok가 이미 뺌(Q 11/5 — /c/toss/만) -> [(i, p, sh)] · 없으면 [] = 칸 X.
    11/8: 품목 고르게 = 식품·생활·육아·가전 칸(TOSS_HOME_FIRST) 먼저 · 한 칸 TOSS_HOME_CAT개 · 뷰티(칸 beauty·화장품 낱말·크림) TOSS_HOME_BEAUTY개."""
    dr = lambda p: max([int(x) for x in re.findall(r"(\d{1,2})\s*%\s*(?:할인|↓)", p["text"])] or [0])
    tv = set() if TOSS_PROD else {u for u, d in ev_info().items() if d.get("tev")}  # 12/4 진우 토스 예약 = 사진 없어도(토스 상품 API 끔)
    xs = sorted((x for x in it if shop_of(x[1]) == "toss" and x[2][0] in (0, 1) and x[0] not in evi and not x[1].get("tid") and (toss_img(x[1]) or x[1].get("url") in tv)), key=lambda x: x[1]["t"], reverse=True)
    if today:  # 옛 가격에 🔥 배지가 홈 맨 앞에 X(10/13~10/24 가격 6개 — 11/18)
        since = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - TOSS_HOME_DAYS * 86400))
        old = [x for x in xs if fresh_day(x[1], today) < since]
        xs = [x for x in xs if x not in old]
        if drop is not None:
            drop.extend(old)
    rx = {k: r for k, _, r in SHELF_CATS}["beauty"] + "|크림"
    kind = lambda p: (lambda c: c if c in TOSS_HOME_FIRST else "beauty" if c == "beauty" or re.search(rx, parse(title_of(p["text"]))[1]) else c or "etc")(cat_of(p))
    xs = sorted(cap2(sorted(xs, key=lambda x: (x[2][0], -dr(x[1]))), *shown), key=lambda x: (lambda k: 0 if k in TOSS_HOME_FIRST else 2 if k == "beauty" else 1)(kind(x[1])))  # 11/8: 식품·생활·육아·가전 먼저 -> 그 밖 -> 뷰티(그 안 = 🔥 할인 큰 순 -> 👍)
    out, n, brands = [], collections.Counter(), set()
    for x in xs:
        k = kind(x[1])
        if len(out) < TOSS_HOME_N and n[k] < (TOSS_HOME_BEAUTY if k == "beauty" else TOSS_HOME_CAT) and brand(x[1]) not in brands:  # 한 칸 3개 · 뷰티 2개 · 같은 브랜드 1개
            out.append(x)
            n[k] += 1
            brands.add(brand(x[1]))
    return out


def hs_section(sid, head, small, xs, more="", cls="hs"):
    """가로 카드 줄(오늘의 픽 118px·꾸준템): 카드(♡ 찜 그대로) 옆으로 밀기 + '전체 →'."""
    return "" if not xs else (f'<section class="sec" id="{sid}" aria-labelledby="{sid}h"><h2 id="{sid}h"><span>{head}' + (f"<small>{small}</small>" if small else "") + "</span>"
                              + (f'<a class="more" href="{more}">전체 →</a>' if more else "") + f'</h2><div class="{cls}">{"".join(card(i, p, sh) for i, p, sh in xs)}</div>'
                              + (f'<p class="t">{TOSS_LINE}</p>' if any(shop_of(p) == "toss" for _, p, _ in xs) else "") + "</section>")


def stat_chips(cur):
    """상태로 찾기 칩 6개(🔥 특가 · 👍 꾸준템 · ⏳ 대기 · 📉 가격 내림 · ⏰ 오늘 마감 · 🏆 TOP 10 — 10/24 Cowork '변경 찾기')."""
    return '<nav class="chips" aria-label="상태">' + "".join(f'<a href="{c_url(s)}"' + (' aria-current="page"' if s == cur else "") + f">{t}</a>" for s, t in STAT_CHIPS) + "</nav>"


def mall_page(slug, head, desc, xs, recs):
    """몰 쪽(/c/coupang/ 등 — 10/24 Cowork '쇼핑몰 위주로 찾을 수 있게'): 한 쪽에 그 몰 전부 + 품목 칩(있는 품목만)·상태 탭(🔥 특가·👍 꾸준템·⏳ 대기 — 없는 건 X)으로 좁히기 + 20개씩 '더 보기'(MALL_JS — 스크립트 없으면 전부 보임).
    -> [(주소, 1, 제목, 설명, 본문, JSON-LD)]."""
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    st = lambda x: " ".join(t for t, ok in (("h", x[2][0] == 0), ("s", steady_of(x)), ("w", x[1].get("own") and x[2][0] in (1, 2))) if ok)
    ma = lambda x: ' data-c="%s" data-s="%s"' % ((CAT_META.get(cat_of(x[1])) or ("etc",))[0], st(x))  # 카드 = 품목·상태(좁히기)
    cs = collections.Counter(cat_of(p) or "etc" for _, p, _ in xs)
    ss = collections.Counter(t for x in xs for t in st(x).split())
    name = head.split(" ", 1)[1]
    body = (f'<h1 class="h">{mall_label(slug, html.escape(head))}</h1><div class="t">{html.escape(desc)} · {len(xs)}개 · {md_of(today)} 업데이트</div>' + (f'<p class="t">{SHOP_NOTES[slug]}</p>' if slug != "toss" else "")  # 토스 = 맨 위 dis 줄(page)
            + (f'<p class="t">{TOSS_LINE}</p>' if slug == "toss" else "")
            + '<div class="tabs" role="tablist" aria-label="상태"><button type="button" role="tab" aria-selected="true" data-s="">전체</button>'
            + "".join(f'<button type="button" role="tab" aria-selected="false" data-s="{t}">{n} {ss[t]}</button>' for t, n in (("h", "🔥 특가"), ("s", "👍 꾸준템"), ("w", "⏳ 대기")) if ss[t]) + "</div>"
            + '<nav class="chips mf" aria-label="품목"><button type="button" aria-pressed="true" data-c="">전체</button>'
            + "".join(f'<button type="button" aria-pressed="false" data-c="{CAT_META[k][0]}">{CAT_META[k][2]} {CAT_META[k][1].split("·")[0]} {cs[k]}</button>' for k in CAT_META if cs[k]) + "</nav>"
            + (f'<div class="cards" id="mg">{"".join(card(i, p, sh, attrs=ma((i, p, sh))) for i, p, sh in xs)}</div>'
               f'<p class="t" id="m0" hidden>이 조건에 맞는 상품이 없어요.</p><button type="button" class="btn2 mm" id="mm" hidden>더 보기</button>' if xs else '<p class="t" style="margin:18px 2px">지금은 이 목록에 상품이 없어요. 다른 칸을 둘러보세요.</p>')
            + (f'<a class="btn2" href="{GOLDBOX}" rel="nofollow sponsored noopener" target="_blank">⏰ 쿠팡 골드박스</a>' if slug == "coupang" else "") + MALL_JS)
    li = [{"@type": "ListItem", "position": m, "url": f"{BASE}p/{i}.html", "name": parse(title_of(p["text"]))[1], "image": img_of(p)} for m, (i, p) in enumerate(((i, p) for i, p, _ in xs[:20] if img_of(p)), 1)]
    return [(c_url(slug), 1, f"{name} ({md_of(today)}) | {TITLE}", f"{desc} — {name} {len(xs)}개, {md_of(today)} 기준 · {TITLE}", body, len(li) >= 3 and {"@context": "https://schema.org", "@type": "ItemList", "name": f"{name} ({md_of(today)})", "itemListElement": li})]


MALL_JS = """<script>(function(){var g=document.getElementById('mg');if(!g)return;var q=location.search,C=[].slice.call(g.children),s=(q.match(/[?&]s=([hsw])/)||['',''])[1],c=(q.match(/[?&]c=([a-z0-9-]+)/)||['',''])[1],n=20,mm=document.getElementById('mm'),z=document.getElementById('m0'),T=((q.match(/[?&]top=([0-9,]+)/)||['',''])[1]).split(',').filter(Boolean);
if(T.length){var f=function(e){var b=e.querySelector('[data-i]');return b?T.indexOf(b.getAttribute('data-i')):-1};C.filter(function(e){return f(e)>=0}).sort(function(a,b){return f(b)-f(a)}).forEach(function(e){g.insertBefore(e,g.firstChild)});C=[].slice.call(g.children)}
[].forEach.call(document.querySelectorAll('.mf [data-c]'),function(x){x.setAttribute('aria-pressed',x.dataset.c===c?'true':'false')});
function run(){var k=0;C.forEach(function(e){var ok=(!s||(' '+e.dataset.s+' ').indexOf(' '+s+' ')>=0)&&(!c||e.dataset.c===c);e.hidden=!ok||k>=n;if(ok)k++});mm.hidden=k<=n;z.hidden=k>0}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-s],[data-c],#mm');if(!b||b.tagName!=='BUTTON')return;if(b.id==='mm'){n+=20;return run()}
if(b.hasAttribute('data-s')){s=b.dataset.s;[].forEach.call(document.querySelectorAll('[data-s][role=tab]'),function(x){x.setAttribute('aria-selected',x===b?'true':'false')})}
else{c=b.dataset.c;[].forEach.call(document.querySelectorAll('.mf [data-c]'),function(x){x.setAttribute('aria-pressed',x===b?'true':'false')})}n=20;run()});
[].forEach.call(document.querySelectorAll('[data-s][role=tab]'),function(x){x.setAttribute('aria-selected',x.dataset.s===s?'true':'false')});run()})()</script>"""  # 몰 쪽 좁히기·더 보기(10/24 Cowork) — 스크립트 없으면 전부 보임
TAB_JS = """<script>document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.tabs [data-t]');if(!b)return;var s=b.closest('section');
[].forEach.call(s.querySelectorAll('.tabs [data-t]'),function(x){x.setAttribute('aria-selected',x===b?'true':'false')});[].forEach.call(s.querySelectorAll('[data-p]'),function(x){x.hidden=x.dataset.p!==b.dataset.t;delete x.dataset.sh})})</script>"""  # 🔥 실시간 핫딜 탭(전체·몰별·새로 올라온)


def changes_json(posts, it, ds, dl, now_ts, prev=None):
    """docs/changes.json(10/24 Cowork '변경 찾기' — 찜 배지·알림 탭·🔔 빨간 점이 읽음): 최근 3일 바뀐 상품
    {"at", "n": {종류: 수}, "items": {글 번호: {m 몰, n 이름, r 기록가, c 지금가(쿠팡·네이버만 — 토스 API 가격 X), t 확인('M/D H시'), k [종류], d 바뀐 때(epoch 초), p ▼%}}, "a": {같은 상품 옛 글 번호: 지금 글 번호}}.
    종류 = drop(같은 구성 3%↑ 내림 — 📉 칸과 같음) · deadline(오늘 밤 12시) · rehot(🔁 다시 특가) · ended(특가 끝 → ⏳ — own_end std·stp) · gone(판매 종료) + n.new(오늘 올라온 수 — 상품 칸 X).
    d = 이 변경이 처음 보인 빌드 시각(prev = 지난 changes.json — std·rehot은 날짜만, chkt는 다시 확인마다 바뀜 -> 🔔 점이 늦거나 매일 다시 X)."""
    kst = lambda d: calendar.timegm(time.strptime(d[:16] if len(d) > 10 else d[:10] + " 00:00", "%Y-%m-%d %H:%M")) - 9 * 3600
    today, since = time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600)), time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600 - 2 * 86400))
    items, idx, new = {}, {}, 0
    for j, p in enumerate(posts):
        if p.get("url") and not p["text"].startswith("📋"):
            idx.setdefault(p["url"], []).append(j)
    def put(i, q, k, d, **x):
        e = items.setdefault(str(i), {"m": shop_of(q) or "", "n": parse(title_of(q["text"]))[1][:60], "r": parse(title_of(q["text"]))[2].split("/")[0].strip()[:30],
                                      "c": (q.get("now") or "") if shop_of(q) != "toss" else "", "t": q.get("chk") or "", "k": [], "d": 0})
        e["k"].append(k)
        e["d"] = max(e["d"], int(d))
        e.update(x)
    for i, p, sh, b, n, pct, r, c in ds:
        put(i, p, "drop", kst(p["chkt"]), p=pct, r=f"{b:,}원")
    for i, p, sh in dl:
        put(i, p, "deadline", kst(p["t"]))
    last = {p.get("url"): j for j, p in enumerate(posts) if p.get("own") and not p["text"].startswith("📋") and not p.get("tid")}  # tid = 토스 몰 쪽만(알림 탭 X)
    for i, p, sh in it:
        if sh[4]:
            put(i, p, "rehot", kst(p.get("rehot") or today))
        if p.get("own") and p.get("st") == "wait" and p.get("stp") == "hot" and (p.get("std") or "") >= since:
            put(i, p, "ended", kst(p["std"]))
        new += p["t"][:10] == today  # new = 수만(찜한 상품은 늘 옛것 — 파일 작게) · 오늘 날짜로(24시간 창이면 빌드마다 파일이 바뀜)
    for u, j in last.items():
        p = posts[j]
        if p.get("st") == "gone" and (p.get("std") or "") >= since:
            put(j, p, "gone", kst(p["std"]))
    alias = {str(j): k for k in items for j in idx.get(posts[int(k)].get("url"), []) if str(j) != k}
    po = (prev or {}).get("items") or {}
    for i, e in items.items():
        o = po.get(i)
        if isinstance(o, dict) and set(e["k"]) <= set(o.get("k") or []) and e.get("p") == o.get("p") and isinstance(o.get("d"), int):
            e["d"] = o["d"]  # 같은 변경 = 처음 본 때 그대로
        elif prev is not None:
            e["d"] = int(now_ts)
    return {"at": today, "n": {**collections.Counter(k for e in items.values() for k in e["k"]), "new": new}, "items": items, "a": alias}  # at = 날짜만(분까지 쓰면 빌드마다 파일이 바뀌어 15분 실행마다 docs 커밋)


LINK_STYLE = "ab"  # /link/ 프로필 링크 쪽(10/25 진우): 'ab' = 시안 A·B 반반(방문자마다 50:50 · 그 브라우저는 계속 같은 쪽 · 주소 v=a/v=b = 고정 보기) · 'a'|'b' = 그 시안만 — 다른 시안 미리보기 = /link/b/(LINK_STYLE 'b'면 /link/a/, noindex)
LINK_AB = ("2026-10-26", "2026-11-08")  # A·B 비교 기간(홈 레이아웃 비교와 같은 날 마감) — 하루 집계 = hotdeal.link_ab -> link_ab.json · 자동으로 한쪽으로 몰지 않음(결과 판단 = Cowork·진우)
KAKAO_OPENCHAT_URL = ""  # 카톡 특가방(오픈채팅) 주소 — 진우가 방 만들면 Cowork가 전달 · 비거나 https://open.kakao.com/ 아니면 /link 카톡 버튼·줄 숨김
LINK_N, LINK_PER_CAT, LINK_MALLS = 12, 2, ("coupang", "toss", "naver")  # /link 지금 특가 칸 수(칩마다) · MM(10/26 — 12칸 중 10칸 히터 ❄️) 앞 12칸 = 품목 칸마다 2개까지·몰 돌림
LINK_TABS = (("all", "전체"), ("life", "생필품"), ("beauty", "뷰티"), ("food", "식품"))  # 칩 = 화면 안에서만 거름(품목 = cat_of)
LINK_CH = (("blog", "블로그", BLOG, "naver", "background:#03C75A", "네이버 블로그", "가격 비교 글"), ("threads", "Threads", THREADS, "threads", "background:#000", "Threads", "실시간 딜"),
           ("instagram", "인스타", INSTA, "instagram", "background:radial-gradient(circle at 30% 107%,#fdf497 0%,#fdf497 5%,#fd5949 45%,#d6249f 60%,#285AEB 90%)", "인스타그램", "카드 딜 · 번호로 찾기"),
           ("telegram", "텔레그램", CHANNEL, "telegram", "background:#fff;color:#26A5E4", "텔레그램", "새 특가 바로 받기"))  # 주소 = 사이트 아래 채널 줄 · GoatCounter link/첫 칸 · 텔레그램 = 아이콘 자체가 파란 원(흰 비행기)이라 원 크기 그대로
SI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "si")  # Simple Icons(CC0) SVG 원본 — si/README.md


def si(k, cls="si"):
    """브랜드 아이콘(si/k.svg, Simple Icons) -> 인라인 SVG: 모양(path)은 파일 그대로, 색은 CSS(currentColor) — 외부 CDN X."""
    d = re.search(r'<path d="([^"]+)"', open(f"{SI_DIR}/{k}.svg").read())[1]
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>'


LINK_CSS = theme_css(""".srs{margin:18px 0 0}.srs h2{font-size:15px;margin:0 0 8px}.srs a{display:inline-block;margin:0 6px 8px 0;padding:7px 11px;border-radius:999px;background:var(--chip,#f2f3f5);color:inherit;font-size:13px;font-weight:700;text-decoration:none}*{box-sizing:border-box}[hidden]{display:none!important}
:root{--bg:#fff;--ink:#1C1C1E;--sub:#55555B;--mut:#6B7180;--line:#E6E6EA;--chip:#F4F4F6;--tile:#F6F6F8;--pk:#E8436B;--pke:#D6365E;color-scheme:light}
@media(prefers-color-scheme:dark){:root{--bg:#0F1013;--ink:#ECEEF2;--sub:#B4B9C4;--mut:#9AA0AC;--line:#262931;--chip:#24272E;--tile:#24272E;--pk:#FF5C72;--pke:#FF9AA6;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;letter-spacing:-.2px;-webkit-font-smoothing:antialiased;word-break:keep-all;overflow-wrap:anywhere}
main{max-width:480px;margin:0 auto;padding:22px calc(18px + env(safe-area-inset-right)) calc(28px + env(safe-area-inset-bottom)) calc(18px + env(safe-area-inset-left))}a{color:inherit;text-decoration:none}
a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid var(--pk);outline-offset:2px}
.si{display:block;fill:currentColor}.disc{font-size:11.5px;color:var(--sub);line-height:1.5;margin:6px 2px 0}
.sec{display:flex;justify-content:space-between;align-items:baseline;margin:20px 2px 8px}.sec h2{margin:0;font-size:19px;font-weight:800;line-height:1.35}.sec h2 span{color:var(--pk)}.sec small{font-size:12px;color:var(--mut)}
.cd .sec{margin:16px 2px 6px}.cd h2{font-size:15px}.cd h2 small{font-weight:600;margin-left:4px}
.cr{display:flex;gap:6px;overflow-x:auto;padding:4px 3px 6px;margin:0 -3px;scrollbar-width:none}.cr::-webkit-scrollbar{display:none}.cr a{flex:none;max-width:180px;display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;padding:7px 11px 7px 7px;border-radius:999px;background:var(--chip);white-space:nowrap}.cr span{min-width:0;overflow:hidden;text-overflow:ellipsis}.cr b{flex:none;font-size:11px;font-weight:800;background:var(--ink);color:var(--bg);border-radius:999px;padding:1px 6px}
.cd details{margin-top:2px}.ig details{border-top:1px solid var(--line,rgba(127,127,127,.18))}.ig summary{display:flex;align-items:center;gap:8px;color:var(--ink);font-weight:600;padding:7px 2px}.ig summary span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.ig summary small{flex:none;color:var(--mut);font-weight:500}.ig summary img{flex:none;width:40px;height:40px;border-radius:8px;object-fit:cover;background:var(--chip)}.ig summary img.tc{object-fit:contain}.ig .mo>summary{color:var(--sub);font-weight:600}.ig a.u{display:block;font-size:13px;font-weight:700;padding:4px 2px 8px}.cd summary{font-size:12.5px;color:var(--sub);cursor:pointer;padding:4px 2px}.cd small.cn{display:block;font-size:12px;color:var(--mut);margin:6px 2px 0}
.chips{display:flex;gap:6px;margin:0 -3px 8px;padding:4px 3px;overflow-x:auto;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}.chips button{flex:none;font:inherit;font-size:13px;font-weight:600;padding:7px 12px;border:0;border-radius:999px;background:var(--chip);color:var(--sub);cursor:pointer}.chips button[aria-pressed=true]{background:var(--ink);color:var(--bg)}
.g{display:grid;grid-template-columns:repeat(3,1fr);gap:10px 8px}.g a{min-width:0}.im{position:relative;aspect-ratio:1;border-radius:14px;overflow:hidden;background:var(--tile)}
.im i{position:absolute;inset:0;display:grid;place-items:center;font-size:30px;font-style:normal}.im img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;mix-blend-mode:multiply;background:#fff}
@media(prefers-color-scheme:dark){.im img{mix-blend-mode:normal}}
.nm{font-size:12px;line-height:1.38;height:33px;overflow:hidden;margin:7px 2px 2px;color:var(--sub);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}.pr{font-size:14px;font-weight:800;margin:0 2px}.pr em{font-style:normal;font-size:10.5px;font-weight:700;color:var(--pke);margin-left:4px}.ck{font-size:10.5px;color:var(--mut);margin:0 2px}
.mb{display:flex;gap:6px;flex:none}.mb a{font-weight:700;font-size:12.5px;padding:5px 10px;border-radius:999px;background:var(--chip);white-space:nowrap}.sec:has(.mb){flex-wrap:wrap;gap:6px;align-items:center}
.all{display:block;text-align:center;font-weight:700;font-size:15px;margin:22px 0 0;padding:13px;border-radius:14px;background:var(--chip)}.ft{font-size:11px;color:var(--mut);line-height:1.5;margin:10px 2px 0;text-align:center}
.vb,.eb2{display:none}.lb .vb,.lb .eb2{display:block}.lb .va{display:none}
.hd{display:flex;align-items:center;gap:8px}.lgi{width:32px;height:32px;border-radius:9px}.wm{font-size:17px;font-weight:800}
.ad{margin-left:auto;font:inherit;font-size:12px;color:var(--sub);background:none;border:1px solid var(--line);border-radius:999px;padding:3px 9px;cursor:pointer}.adw{font-size:11.5px;color:var(--sub);line-height:1.5;background:var(--chip);border-radius:12px;padding:10px 12px;margin:10px 0 0}
.va h1{font-size:23px;line-height:1.38;font-weight:800;margin:18px 0 14px;letter-spacing:-.6px}.va h1 span{color:var(--pk)}
.main{display:flex;justify-content:center;align-items:center;gap:6px;background:#FEE500;color:#191919;font-weight:700;font-size:15.5px;border-radius:14px;padding:14px}.main .si{width:20px;height:20px;margin-right:4px}
.ch{display:flex;justify-content:space-between;margin:16px 2px 8px}.ch a{display:flex;flex-direction:column;align-items:center;gap:6px;font-size:12px;color:var(--sub);width:62px}
.ch i{width:54px;height:54px;border-radius:50%;display:flex;align-items:center;justify-content:center;color:#fff;overflow:hidden}.ch i .si{width:24px;height:24px}.ch i .fl{width:54px;height:54px}.ch .hm{background:#fff;box-shadow:inset 0 0 0 1px var(--line)}.ch .hm img{width:30px;height:30px;border-radius:8px}
@media(prefers-color-scheme:dark){.ch i,.bi{box-shadow:0 0 0 1px var(--line)}}
html.lb body{background:#FBFAF7}@media(prefers-color-scheme:dark){html.lb body{background:var(--bg)}}.eb{font-size:11px;letter-spacing:3px;color:#6E6E6E;font-weight:600}@media(prefers-color-scheme:dark){.eb{color:var(--mut)}}
.vb h1{display:flex;align-items:center;gap:10px;font-size:30px;font-weight:800;margin:4px 0 6px;letter-spacing:-.8px}.lgb{width:38px;height:38px;border-radius:10px}.tg{font-size:13.5px;color:var(--mut);margin:0}
.list{margin:18px 0 8px;border-top:1px solid var(--ink)}.list a{display:flex;align-items:center;gap:10px;padding:13px 2px;border-bottom:1px solid #E4E2DC}@media(prefers-color-scheme:dark){.list a{border-color:var(--line)}}
.bi{flex:none;width:28px;height:28px;border-radius:8px;display:flex;align-items:center;justify-content:center;color:#fff}.bi .si{width:16px;height:16px}.list b{display:block;font-size:15.5px;font-weight:700;line-height:1.3}.list small{font-size:12.5px;color:var(--mut)}.list i{margin-left:auto;font-style:normal;color:var(--mut)}
.lb .sec{align-items:flex-end}.lb .sec h2{font-size:19px}.lb .cd h2{font-size:15px}.sec h2 .eb2{font-size:10.5px;letter-spacing:2.5px;color:#C43B3B;font-weight:600;margin-bottom:2px}.lb .im{border-radius:4px;background:#fff}.lb .pr em{color:#C43B3B}
@media(prefers-color-scheme:dark){html.lb .im{background:var(--tile)}html.lb .pr em,.sec h2 .eb2{color:var(--pke)}}""")
LINK_V = ("(function(){var f=(location.search.match(/[?&]v=([ab])(?:&|$)/)||[])[1],v=f;if(!v){try{v=localStorage.getItem('hp_link')}catch(e){}"  # A·B 반반: 주소 v= 고정(저장·집계 X) > 이 브라우저에 정해진 쪽 > 50:50 무작위(저장 안 되면 이번만)
          "if(v!=='a'&&v!=='b'){v=Math.random()<.5?'a':'b';try{localStorage.setItem('hp_link',v)}catch(e){}}}document.documentElement.className='l'+v;window.hpLV=v;window.hpLF=!!f;"
          "var g=window.goatcounter||(window.goatcounter={});if(f)g.no_onload=true;else g.path=function(){return 'link-'+v}})()")  # 보기 = 가상 경로 link-a·link-b(들어온 ?ref 출처 그대로)
LINK_GC = ("document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-gc],a[rel~=\"sponsored\"]');if(!a||!window.goatcounter||!goatcounter.count||window.hpLF)return;"  # 채널 = link-a/채널(미리보기 쪽 = link/채널) · 상품 = buy/link-a/몰 주소+경로 · v= 고정 보기 = 집계 X
           "var v=window.hpLV,g=a.getAttribute('data-gc');if(g){if(v)g=g.replace(/^link\\//,'link-'+v+'/')}else{try{var h=new URL(a.href);g='buy/'+(v?'link-'+v+'/':'')+h.hostname+h.pathname}catch(x){return}}"
           "goatcounter.count({path:g,title:(a.textContent||'').trim().slice(0,80),event:true})})")
LINK_IG = ("window.hpIG=/Instagram/.test(navigator.userAgent)||/[?&]ref=ig(?:&|$)/.test(location.search);window.addEventListener('load',function(){if(window.hpIG&&!window.hpLF&&window.goatcounter&&goatcounter.count)goatcounter.count({path:'ig/link',title:'인스타 → /link',event:true})});"
           "document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[rel~=\"sponsored\"]');if(a&&!a.getAttribute('data-gc')&&window.hpIG&&!window.hpLF&&window.goatcounter&&goatcounter.count)goatcounter.count({path:'ig/buy',title:'인스타 → /link 구매',event:true})})")  # 11/16 인스타 ④: 인스타 앱 안(또는 ?ref=ig) /link 보기·구매 클릭 -> gc_day(07:00 보고)
LINK_JS = """<script>(function(){var G=document.getElementById('lg'),N=document.getElementById('dn'),B=document.querySelectorAll('.chips button');
[].forEach.call(B,function(b){b.addEventListener('click',function(){var k=b.getAttribute('data-k'),n=0;[].forEach.call(B,function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});
[].forEach.call(G.children,function(t){var on=(' '+t.getAttribute('data-k')+' ').indexOf(' '+k+' ')>=0;t.hidden=!on;if(on)n++});N.textContent=n})});
var a=document.querySelector('.ad');if(a)a.addEventListener('click',function(){var p=document.getElementById('adw'),o=p.hidden;p.hidden=!o;a.setAttribute('aria-expanded',o?'true':'false')})})()</script>"""


LINK_PRICE = re.compile(r"\s*(?:[/,(\[]\s*)?(?:쿠폰가|와우가|할인가|정가|최저가|첫구매)?\s*\d[\d,]*\d\s*원(?![가-힣A-Za-z0-9])|\s*[(\[]\s*\d[\d,]{2,}\s*/[^)\]]*[)\]]")  # 이름 속 가격 조각('22,900원/무료'·'(8900/무배)'·'/쿠폰가 16,830원')


def link_name(p):
    """칸·번호 줄 상품 이름: 이름 속 첫 가격 조각부터 뒤는 뺌('… 22,900원 (무배)' · '…(8900/무배)' · '…/쿠폰가 16,830원, 첫구매 …') — 시각 없는 가격 X(가격은 칸 아래 줄에 기준 시각과 같이). '1000원샵'처럼 이름인 것은 그대로."""
    n = parse(title_of(p["text"]))[1]
    m = LINK_PRICE.search(n)
    return n[:m.start()].rstrip(" ,/·([") if m and m.start() > 0 else n


def link_when(p, sh):
    """칸 가격의 기준 시각(작은 회색 — 10/25 리뷰 '시각 없는 가격 X'): 다시 확인한 가격 = 'M/D H시 확인' · 토스·그 밖 = 'M/D 가격'(올린 날)."""
    return f'{p["chk"]} 확인' if shop_of(p) != "toss" and sh[1] and p.get("chk") else f'{int(p["t"][5:7])}/{int(p["t"][8:10])} 가격'


def link_pool(it, today):
    """/link 지금 특가 후보(10/25 리뷰): 🔥 특가 중만(⏳ 대기·👍·품절 X) · 보이는 가격이 HOT_DAYS일 안(홈 🔥 칸과 같은 규칙) · 쿠팡·토스·네이버 수수료 링크만(대가성 문구 = SHOP_NOTES 3사)
    · 가격 있는 것만 — 사진 있는 것 먼저(같은 칸 = 사이트 진열 순서 그대로)."""
    since = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - (HOT_DAYS - 1) * 86400))
    xs = [x for x in it if x[2][0] == 0 and shop_of(x[1]) in SHOP_NOTES and aff(x[1].get("url")) and price_day(x[1], today) >= since and price_bits(x[1], x[2])[0]]
    return link_mix(sorted(xs, key=lambda x: not img_of(x[1])), today)


def link_mix(xs, today):
    """/link 앞 LINK_N칸(MM 10/26 Cowork — 진우 '링크만 보면 살 만한 상품이 너무 적다', 12칸 중 10칸이 히터): 품목 칸(cat_of — 히터·온풍기 = ❄️ 한 칸)마다 LINK_PER_CAT개까지 ·
    몰 돌림(쿠팡 → 토스 → 네이버, 그 몰에 넣을 게 없으면 다음 몰) · 확인 2일 넘은 가격(price_day가 그저께)은 뒤로(HOT_DAYS 그대로 — 순서만). 나머지 = 그 뒤에 원래 순서(품목 칩 칸)."""
    old = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - 86400))
    front, n = [], {}
    for q in ([x for x in xs if price_day(x[1], today) >= old], [x for x in xs if price_day(x[1], today) < old]):  # 어제·오늘 가격 먼저 돌리고, 12칸이 안 차면 그저께 가격
        while len(front) < LINK_N:
            got = [x for m in LINK_MALLS for x in [next((x for x in q if shop_of(x[1]) == m and x not in front and n.get(cat_of(x[1]), 0) < LINK_PER_CAT), None)] if x]
            if not got:
                break
            for x in got[:LINK_N - len(front)]:
                if n.get(cat_of(x[1]), 0) < LINK_PER_CAT:  # 같은 돌림 안에서 몰이 달라도 같은 칸 2개까지
                    front.append(x)
                    n[cat_of(x[1])] = n.get(cat_of(x[1]), 0) + 1
    return front + [x for x in xs if x not in front]


def link_front(pool):
    """전체 칩 칸 = pool 순서로 품목 칸(cat_of)마다 LINK_PER_CAT개까지 LINK_N개(link_mix가 앞에 둔 것 그대로 — 그 뒤는 칸이 찬 품목뿐이라 12칸이 안 차면 그만큼만)."""
    n, out = {}, []
    for x in pool:
        if len(out) < LINK_N and n.get(cat_of(x[1]), 0) < LINK_PER_CAT:
            out.append(x)
            n[cat_of(x[1])] = n.get(cat_of(x[1]), 0) + 1
    return out


def link_tabs(pool):
    """칩마다 앞 LINK_N개 -> [(i, p, 상태, 들어가는 칩들)], {칩: 개수} — 칸은 한 번만 그리고(쪽 가볍게) data-k로 거름, 순서 = pool 순서(앞 = 전체 칩 1~12번)."""
    on = {k: {x[0] for x in (link_front(pool) if k == "all" else [x for x in pool if cat_of(x[1]) == k][:LINK_N])} for k, _ in LINK_TABS}
    return [(*x, [k for k, _ in LINK_TABS if x[0] in on[k]]) for x in pool if any(x[0] in s for s in on.values())], {k: len(s) for k, s in on.items()}


def link_tile(i, p, sh, ks):
    """상품 칸: 정사각 사진(없으면 품목 이모지 — 번호 배지 X: 인스타 번호는 카드 딜 줄 01·02…, 10/25 Cowork) + 이름 2줄 + 가격 800·작은 분홍(와우가·쿠폰가) + 기준 시각(link_when) — 누르면 바로 몰."""
    shown, ex, _ = price_bits(p, sh)
    em = ex[0] if shop_of(p) != "toss" and ex and len(ex[0]) <= 8 else ""
    c, u = CAT_META.get(cat_of(p)), img_of(p)
    pic = f'<img src="{html.escape(u)}" alt="{alt_of(p)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if u else ""
    return (f'<a href="{html.escape(go_url(i, p))}" rel="nofollow sponsored noopener" target="_blank" data-k="{" ".join(ks)}"' + ("" if "all" in ks else " hidden")
            + f'><div class="im"><i aria-hidden="true">{c[2] if c else "🛍️"}</i>{pic}</div><div class="nm">{html.escape(link_name(p))}</div>'
            + f'<div class="pr">{html.escape(shown)}' + (f'<em>{html.escape(em)}</em>' if em else "") + f'</div><div class="ck">{html.escape(link_when(p, sh))}</div></a>')


def link_go(i, p):
    """번호 버튼 주소: 쿠팡·토스·네이버 밖 제휴 링크(링크프라이스·올리브영) = 딜 쪽(그 쪽에 그 문구) · 그 밖 = go_url."""
    return f"{BASE}p/{i}.html" if aff(p.get("url")) and shop_of(p) not in SHOP_NOTES else go_url(i, p)


def link_row(xs):
    """번호 버튼 줄(가로) [(번호, i, p)] — 번호 = 캡션·카드 번호 그대로 · 사이트에서 뺀 딜 = 번호·이름만(링크 X — 10/25 리뷰) · sponsored = 제휴 링크만."""
    return '<div class="cr">' + "".join((f'<a aria-disabled="true"' if not site_ok(p) else f'<a href="{html.escape(link_go(i, p))}"' + (f' rel="nofollow {"sponsored " if aff(p.get("url")) else ""}noopener" target="_blank"' if link_go(i, p).startswith("http") and not link_go(i, p).startswith(BASE) else ""))
                                        + f'><b>{n:02d}</b><span>{html.escape(link_name(p))}</span></a>' for n, i, p in xs) + "</div>"


def link_cards(posts, out, it=None, today=None):
    """오늘 카드 딜 번호 줄(가로): 홈 '📸 … 카드 딜'과 같은 카드·같은 번호(card_stems·card_order, CARD_N개) — 인스타·Threads 캡션 '프로필 링크 → … 카드 딜 N번'.
    맨 위 카드 1개만 펼침(첫 화면에 지금 특가 — 10/25 리뷰) · 그 아래 = 11/19 '📸 인스타에서 본 상품'(link_ig — it 있을 때 · 앞 카드도 여기로) · 쿠팡·토스·네이버 밖 제휴 링크(링크프라이스·올리브영)는 딜 쪽으로(그 쪽에 그 문구)."""
    pin, today = json.load(open(f"{out}/cards/reel.json")) if os.path.exists(f"{out}/cards/reel.json") else {}, today or time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    st = [pin["stem"]] if pin.get("day") == time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)) and pin.get("stem") else []  # 11/16 인스타 ④: 오늘 테마 릴스 카드 = 맨 위(캡션·끝 장 '📸 카드 이름' 그대로)
    blocks = [(x, ps) for x in st + [x for x in reversed(card_stems(out)) if x not in st] if (ps := card_order(posts, x, out)[:CARD_N])]
    top = (f'<section class="cd" aria-labelledby="cdh"><div class="sec"><h2 id="cdh">📸 {html.escape(card_name(blocks[0][0]))}<small>번호 그대로</small></h2></div>'
           + link_row([(n, i, p) for n, (i, p) in enumerate(blocks[0][1], 1)]) + "</section>") if blocks else ""
    return top + (link_ig(posts, it, out, today, blocks[0][0] if blocks else None) if it is not None else "")


IG_LINK, LINK_IG_DAYS, LINK_IG_KINDS, LINK_IG_OPEN = "docs/cards/iglink.json", 14, (None, "theme", "top", "check", "reelam"), 6  # 11/19 Cowork ③: 큐레이션·토스 넘기기 기록(hotdeal.ig_link_sync) · 14일 · 카드 중 캡션이 '프로필 링크 → 📸 카드 이름'인 것(카드 딜·테마·08시 릴스 — 한 상품·질문 글 = 칸 이름을 가리켜서 X)


def link_ig(posts, it, out, today, skip=None):
    """11/19 Cowork ③(진우 '좋아요는 누르는데 제품 링크로 바로 갈 수 있게' — 이틀 지난 글을 보고 들어와도 찾게): /link 맨 위 묶음 아래 '📸 인스타에서 본 상품' 접이식 목록.
    = 캡션이 '프로필 링크 → 이름'으로 가리킨 묶음 LINK_IG_DAYS일: 카드(ig.json · LINK_IG_KINDS — 이름 = card_name, 캡션 '📸 …' 그대로) + 큐레이션·토스 넘기기(iglink.json name — 캡션 글자 그대로, 날짜 없던 옛 글 = 'M/D ' 붙임)
    · 최신이 위 · 줄 = 날짜 + 이름 + 대표 사진 1장(첫 상품 — 토스 = 원본 썸네일 그대로 + 사진 출처) · 펼치면 번호 버튼(캡션 번호 그대로 — 뺀 번호는 건너뜀)
    · 끝난 상품(진열에서 빠짐·일시 품절·사이트 X·링크 없음) 뺌 · 0개 묶음 = 숨김 · 한 묶음 = 한 몰(큐레이션 = 첫 상품 몰만 — set_pages처럼 · 토스 넘기기 = 토스만)."""
    cut = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - (LINK_IG_DAYS - 1) * 86400))
    live, byu = {i: sh for i, _, sh in it}, {}
    for i, p, _ in it:
        byu.setdefault(p.get("url"), (i, p))
    ok = lambda i, p: i in live and live[i][0] != 3 and site_ok(p) and bool(p.get("url"))
    md = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    try:
        led = json.load(open(f"{out}/cards/ig.json"))
        rec = json.load(open(f"{out}/cards/iglink.json")) if os.path.exists(f"{out}/cards/iglink.json") else {}
    except (OSError, ValueError):
        led, rec = {}, {}
    nm, bs, last = card_names(), [], {}
    for i, p in enumerate(posts):
        last[p.get("url")] = i
    for x, t in led.items() if isinstance(led, dict) else ():
        if STEM.fullmatch(x) and x[:10] >= cut and x != skip and (nm.get(x) or {}).get("kind") in LINK_IG_KINDS and isinstance(t, (int, float)):
            bs.append((time.strftime("%Y-%m-%d %H:%M", time.gmtime(t + 9 * 3600)), card_name(x), [(n, i, p) for n, (i, p) in enumerate(card_order(posts, x, out)[:CARD_N], 1) if ok(i, p)], []))
    for v in rec.values() if isinstance(rec, dict) else ():
        if isinstance(v, dict) and re.fullmatch(r"\d{4}-\d\d-\d\d", str(v.get("d", ""))) and v["d"] >= cut and str(v.get("name") or "").strip() and isinstance(v.get("urls"), list):
            xs = [(n, *byu[u]) for n, u in enumerate(v["urls"], 1) if u in byu]
            xs = [x for x in xs if shop_of(x[2]) == (shop_of(xs[0][2]) if v.get("kind") != "toss" else "toss") and ok(x[1], x[2])]
            n0, ti = v["name"].strip(), []
            if v.get("kind") == "toss":  # 토스 API 상품(tid) = /c/toss/ 카드만(Q 11/5 — 여기 버튼 X) -> 지금 그 쪽에 보이는 것(tapi_ok — 1일)을 '토스 모음에서 보기'(?top= 맨 위로)
                ti = [i for u in v["urls"] if u not in {x[2].get("url") for x in xs} and (i := last.get(u)) is not None and tapi_ok(posts[i])]  # 같은 상품(주소) = 한 번만
            bs.append((str(v.get("at") or v["d"]), n0 if re.match(r"\d{1,2}/\d{1,2} ", n0) else f"{md(v['d'])} {n0}", xs, ti))
    bs = sorted([b for b in bs if b[2] or b[3]], key=lambda b: b[0], reverse=True)
    if not bs:
        return ""
    pic = lambda p: (f'<img src="{html.escape(u)}" alt="" width="40" height="40" loading="lazy" decoding="async" referrerpolicy="no-referrer"' + (' class="tc"' if shop_of(p) == "toss" else "") + ' onerror="this.remove()">') if (u := site_img(p) or toss_img(p)) else ""
    row = lambda name, xs, ti: (f'<details><summary>{pic(xs[0][2]) if xs else ""}<span>{html.escape(name)}</span><small>{len(xs) + len(ti)}개</small></summary>' + (link_row(xs) if xs else "")
                                + (f'<a class="u" href="{BASE}c/toss/?top={",".join(map(str, ti))}&amp;ref=link" data-gc="link/ig-toss">💙 토스 모음에서 {len(xs) + len(ti)}개 보기 →</a>' if ti else "")
                                + (f'<small class="cn">{PHOTO_CREDIT}</small>' if xs and pic(xs[0][2]) and shop_of(xs[0][2]) == "toss" else "") + "</details>")  # 토스 = 원본 썸네일 그대로(contain) + 사진 출처
    return (f'<section class="cd ig" aria-labelledby="igh"><div class="sec"><h2 id="igh">📸 인스타에서 본 상품<small>최근 {LINK_IG_DAYS}일 · 최신이 위</small></h2></div>'
            + "".join(row(n, xs, ti) for _, n, xs, ti in bs[:LINK_IG_OPEN])
            + (f'<details class="mo"><summary>이전 {len(bs) - LINK_IG_OPEN}개 더 보기</summary>' + "".join(row(n, xs, ti) for _, n, xs, ti in bs[LINK_IG_OPEN:]) + "</details>" if bs[LINK_IG_OPEN:] else "")  # 지금 특가가 너무 밀리지 않게
            + "</section>")


def link_top(style, kakao):
    """머리 블록: a = 로고 머리 줄·2줄 문구·카톡 버튼(노랑)·채널 동그라미 5개 · b = HOTDEALPICK·로고 38 + 핫딜픽 30px·목록 줄(카톡·블로그·Threads·인스타)."""
    logo = lambda c, w: f'<img class="{c}" src="/icons/icon-192.png{IV}" alt="" width="{w}" height="{w}">'
    if style == "b":
        return (f'<div class="vb"><div class="eb">HOTDEALPICK</div><h1>{logo("lgb", 38)}{TITLE}</h1><p class="tg">매일 고른 생활 특가 · 목록은 매시간 갱신</p><nav class="list" aria-label="{TITLE} 채널">'
                + (f'<a href="{kakao}" data-gc="link/kakao"><span class="bi" style="background:#FEE500;color:#191919">{si("kakaotalk")}</span><span><b>카톡 특가방</b><small>하루 한 번 오늘의 픽</small></span><i aria-hidden="true">→</i></a>' if kakao else "")
                + "".join(f'<a href="{u}" data-gc="link/{k}"><span class="bi" style="{bg}">{si(ic)}</span><span><b>{nm}</b><small>{d}</small></span><i aria-hidden="true">→</i></a>'
                          for k, _, u, ic, bg, nm, d in LINK_CH if k != "telegram") + "</nav></div>")
    return (f'<div class="va"><header class="hd">{logo("lgi", 32)}<b class="wm">{TITLE}</b><button class="ad" type="button" aria-expanded="false" aria-controls="adw">제휴 안내</button></header>'
            f'<p class="adw" id="adw" hidden>{DISCLOSURE}</p><h1>오늘 살 만한 생활템,<br><span>매일</span> 골라 드려요</h1>'
            + (f'<a class="main" href="{kakao}" data-gc="link/kakao">{si("kakaotalk")}카톡 특가방 들어가기 →</a>' if kakao else "")
            + f'<nav class="ch" aria-label="{TITLE} 채널">' + "".join(f'<a href="{u}" data-gc="link/{k}"><i style="{bg}">{si(ic, "si fl" if k == "telegram" else "si")}</i>{s}</a>' for k, s, u, ic, bg, _, _ in LINK_CH)
            + f'<a href="{BASE}?ref=link" data-gc="link/home"><i class="hm">{logo("", 30)}</i>전체 특가</a></nav></div>')


def link_page(style, posts, it, out, alt=False, today=None):
    """/link 프로필 링크 한 장(10/25 진우 — 인스타는 글·댓글 링크가 안 눌려서 프로필 링크 하나에 채널 + 지금 특가, 외부 서비스 X): 인스타·Threads·카톡방 공지·블로그 끝에 이 주소.
    style 'ab' = 머리 블록 A·B 둘 다 넣고 JS(LINK_V)가 하나만(html.la/.lb — JS 꺼짐 = A, 리다이렉트 X) · 'a'|'b' = 그 시안만. 아래는 공용(B는 클래스로 모양만): 3사 대가성 문구 → 오늘 카드 딜 번호 줄 → 지금 특가 12(칩) → 전체 특가 보기.
    가볍게(사이트 CSS·검색·메뉴·서비스워커·사이트 글꼴 X — 시스템 글꼴(10/25 Cowork, 인스타 앱 안 첫 방문 317KB X), 쪽 안 CSS·아이콘) · 측정 = GoatCounter(ab = 가상 경로 link-a·link-b + link-a/채널·buy/link-a/몰, 미리보기 = 그 쪽 경로) · alt = 미리보기(noindex)."""
    today = today or time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    rows, n = link_tabs(link_pool(it, today))
    kakao = html.escape(KAKAO_OPENCHAT_URL) if re.match(r"https://open\.kakao\.com/", KAKAO_OPENCHAT_URL) else ""
    deals = rows and (f'<section aria-labelledby="dh"><div class="sec"><h2 id="dh"><span class="eb2">TODAY</span>지금 특가 <span id="dn">{n["all"]}</span></h2><nav class="mb" aria-label="몰별 모음"><a href="{BASE}c/coupang/?ref=link" data-gc="link/coupang">🚀 쿠팡 모음</a><a href="{BASE}c/toss/?ref=link" data-gc="link/toss">💙 토스 모음</a></nav></div><div class="chips" role="group" aria-label="품목 고르기">'
                      + "".join(f'<button type="button" data-k="{k}" aria-pressed="{"true" if k == "all" else "false"}">{nm}</button>' for k, nm in LINK_TABS if n[k])
                      + '</div><div class="g" id="lg">' + "".join(link_tile(*x) for x in rows) + "</div></section>") or ""
    url = f"{BASE}link/" + (f"{style}/" if alt else "")
    t, d = f"{TITLE} — 채널·지금 특가 한 번에", "카톡 특가방·블로그·Threads·인스타·텔레그램과 지금 특가 12개를 한 곳에. 쿠팡·토스·네이버 생활 특가를 매일 골라요."
    kst = time.gmtime(time.time() + 9 * 3600)
    gc = (f'<script>{GC_APP}' + (LINK_V if style == "ab" else "") + f'</script><script data-goatcounter="https://{GC_CODE}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script><script>{LINK_GC}{LINK_IG}</script>') if GC_CODE \
        else (f"<script>{LINK_V}</script>" if style == "ab" else "")
    return (f'<!doctype html><html lang="ko"' + (f' class="l{style}"' if style != "ab" else "") + '><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<title>{t}</title><meta name="description" content="{d}">' + ('<meta name="robots" content="noindex,follow">' if alt else "")
            + f'<link rel="canonical" href="{url}"><meta property="og:site_name" content="{TITLE}"><meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:type" content="website">'
            f'<meta property="og:url" content="{url}"><meta property="og:image" content="{OG_IMG}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:locale" content="ko_KR">'
            f'<link rel="icon" href="/favicon.ico{IV}" sizes="any"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png{IV}">'
            f'<meta name="theme-color" content="{"#FBFAF7" if style == "b" else "#ffffff"}" media="(prefers-color-scheme: light)"><meta name="theme-color" content="{PWA_DARK}" media="(prefers-color-scheme: dark)">{THEME_JS}'
            f'<style>{LINK_CSS}</style>{gc}</head><body><main>' + "".join(link_top(s, kakao) for s in ("a", "b") if s in style)
            + f'<p class="disc">{" ".join(SHOP_NOTES.values())}</p>{link_cards(posts, out, it, today)}{deals}'
            + '<nav class="srs" aria-label="시리즈"><h2>📚 시리즈 다시 보기</h2>' + "".join(f'<a href="{BASE}series/{k}/" data-gc="link/series-{k}">{e} {html.escape(n)}</a>' for k, n, e, *_ in SERIES) + "</nav>"
            + f'<a class="all" href="{BASE}?ref=link" data-gc="link/home">전체 특가 보기 →</a><p class="ft">칸마다 가격 아래 = 확인·게시 시각(토스 = 올린 날 가격) · 결제 전 최종가를 꼭 확인하세요 · 목록 {kst.tm_mon}/{kst.tm_mday} {kst.tm_hour:02d}:{kst.tm_min:02d} 갱신</p>'
            f'</main>{LINK_JS}</body></html>')


GUIDES, GUIDE_STALE_H = "guides.json", 48  # 11/2 진우 '구글이 주목하고 계속 끌어올릴 페이지' — Cowork가 웹 편집기로 씀 · 확인 48시간 넘은 가격 = 그 줄 X(규칙 12)
GUIDE_NAV = {}  # build가 채움: c/ 칸 slug -> '고르는 법 보기' 링크 · '*' = 가이드 전부(홈·/c/)


def guide_url(k):
    """가이드 픽 -> 쿠팡 = 상품 주소(pid·itemId — cp_links·cp_price·price_track이 진열처럼 봄) / 네이버 = 적힌 쇼핑커넥트 링크."""
    return f"https://www.coupang.com/vp/products/{k['pid']}" + (f"?itemId={k['item']}" if k.get("item") else "") if k.get("mall") == "coupang" else str(k.get("url") or "")


def guides_load(log=False):
    """guides.json -> 형식 맞는 가이드만(slug·title·summary·updated·criteria[name·text] 빠짐 = 그 가이드 건너뜀) · 픽 = 쿠팡(pid 숫자·item 숫자/빈칸)·네이버(naver.me 링크)만
    (토스 X — 다른 몰과 한 표 금지) · 출처 = name + https 주소만."""
    try:
        raw = json.load(open(GUIDES))
    except (OSError, ValueError):
        return []
    out = []
    for g in raw if isinstance(raw, list) else []:
        ok = isinstance(g, dict) and re.fullmatch(r"[a-z0-9][a-z0-9-]{2,59}", str(g.get("slug", ""))) and all(isinstance(g.get(k), str) and g[k].strip() for k in ("title", "summary", "updated")) \
            and re.fullmatch(r"\d{4}-\d\d-\d\d", g["updated"]) and isinstance(g.get("criteria"), list) and g["criteria"] and isinstance(g.get("picks"), list) \
            and all(isinstance(c, dict) and str(c.get("name", "")).strip() and str(c.get("text", "")).strip() for c in g["criteria"])
        if not ok:
            if log:
                print("guide X 형식", str(g.get("slug") if isinstance(g, dict) else g)[:40])
            continue
        picks = [{**k, "pid": str(k.get("pid", "")), "item": str(k.get("item", ""))} for k in g["picks"] if isinstance(k, dict) and str(k.get("name", "")).strip()
                 and (k.get("mall") == "coupang" and re.fullmatch(r"\d+", str(k.get("pid", ""))) and re.fullmatch(r"\d*", str(k.get("item", "")))
                      or k.get("mall") == "naver" and urllib.parse.urlsplit(str(k.get("url", ""))).netloc in NAVER_HOSTS)]
        if log and len(picks) < len(g["picks"]):
            print("guide 픽 뺌(형식·몰)", g["slug"], len(g["picks"]) - len(picks))
        out.append({**g, "picks": picks, "sources": [s for s in g.get("sources") or [] if isinstance(s, dict) and str(s.get("name", "")).strip() and str(s.get("url", "")).startswith("https://")]})
    return out


def unit_won(unit, price):
    """가이드 단위당 가격: 픽 '단위'(그 상품 전체 양 — '30매'·'500ml'·'1.8L'·'200g') -> '1매당 33원'·'100ml당 1,980원' / 못 읽음 = ''(틀린 단가보다 없는 게 나음)."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(ml|l|g|kg|매|개입|개|장|롤|팩|포|정|구|입)\s*", unit or "", re.I)
    if not m or not price or not float(m[1]):
        return ""
    n, u = float(m[1]), m[2].lower()
    n, u = (n * 1000, {"l": "ml", "kg": "g"}[u]) if u in ("l", "kg") else (n, u)
    return f"100{u}당 {round(price * 100 / n):,}원" if u in ("ml", "g") else f"1{ {'개입': '개', '입': '개'}.get(m[2], m[2])}당 {round(price / n):,}원"


def guide_pages(out, today):
    """/guide/<slug>/ + /guide/ 목록(11/2 Cowork — 오래 남고 계속 새로워지는 고유 쪽): 결론 → 고르는 기준 표 → 오늘 가격표(price_hist 확인가·확인 시각·단위당·판매처 링크 그대로 —
    쿠팡 = 파트너스로 바뀐 것만, 48시간 넘은 확인·못 찾음 = 그 줄 X + 로그 · 가격 줄 2개 밑 = '가격 다시 확인 중') → 7일 변화 한 줄 → 출처 → 관련 칸·블로그.
    JSON-LD = Article + ItemList(별점·리뷰 X) · 사진 X · lastmod = 가이드 고친 날·가격 바뀐 날 중 늦은 것(안 바뀌면 그대로) -> 사이트맵 [(주소, lastmod)]."""
    gs, h, now, urls, gx = guides_load(True), ph_load(), time.time(), [], collections.Counter()
    try:  # {쿠팡 상품 주소: 봇 파트너스 링크} — SITE_SUB 키는 상품 주소가 아니라 봇 링크(11/2 Cowork: 가격 줄 0 버그)
        cl = json.load(open(CP_LINKS)) if os.path.exists(CP_LINKS) else {}
    except ValueError:
        cl = {}
    when = lambda s: calendar.timegm(time.strptime("20" + s, "%Y%m%d%H")) - 9 * 3600
    for g in gs:
        rows, mod = [], g["updated"]
        for k in g["picks"]:
            u = guide_url(k)
            if k["mall"] == "naver":
                rows.append((k, u, None, None))
                continue
            st, href = ph_stat(h.get(ph_key({"pid": k["pid"], "item": k["item"]} if k["item"] else {"pid": k["pid"]}, u)), now), SITE_SUB.get(cl.get(u), cl.get(u))
            if not href or not aff(href) or not st or now - when(st["last"]) > GUIDE_STALE_H * 3600:
                why = "파트너스 링크 전" if not href or not aff(href) else "가격 기록 없음" if not st else "가격 확인 오래됨"  # 11/13 Cowork: 점검 22:30 이유별 수
                print("guide 줄 X", g["slug"], k["name"][:20], why)
                gx[why] += 1
                continue
            s, i = st["s"], len(st["s"]) - 1
            while i and s[i - 1][1] == st["now"]:  # 지금 가격이 처음 보인 날 = lastmod 후보(가짜 갱신 X)
                i -= 1
            mod = max(mod, f"20{s[i][0][:2]}-{s[i][0][2:4]}-{s[i][0][4:6]}")
            rows.append((k, href, st, when(st["last"])))
        priced = [r for r in rows if r[2]]
        md = lambda ts: (lambda k: f"{k.tm_mon}/{k.tm_mday} {k.tm_hour}시")(time.gmtime(ts + 9 * 3600))
        table = "".join(f'<tr><td>{html.escape(k["name"])}</td><td>{html.escape(str(k.get("unit") or ""))}</td>'
                        + (f'<td><b>{st["now"]:,}원</b><br><small>{md(ts)} 확인</small></td><td>{unit_won(str(k.get("unit") or ""), st["now"])}</td>' if st else '<td colspan="2">가격은 판매처에서 확인</td>')
                        + f'<td><a class="btn2" href="{html.escape(href)}" rel="nofollow sponsored">{"쿠팡" if k["mall"] == "coupang" else "네이버"}에서 보기</a></td></tr>' for k, href, st, ts in rows)
        chg = [f"{html.escape(k['name'])} {'▼' if st['d7'] < 0 else '▲'}{abs(st['d7'])}%" for k, _, st, _ in priced if st["d7"]]
        last = max([ts for *_, ts in priced] or [0])
        body = (f'<h1 class="h">{html.escape(g["title"])}</h1>' + (f'<p class="t">{html.escape(g.get("desc") or "")}</p>' if g.get("desc") else "")
                + f'<section class="card"><h2>결론</h2><p>{html.escape(g["summary"])}</p></section>'
                + '<section class="card"><h2>고르는 기준</h2><table class="gt"><thead><tr><th>기준</th><th>설명</th></tr></thead><tbody>'
                + "".join(f'<tr><td>{html.escape(str(c["name"]))}</td><td>{html.escape(str(c["text"]))}</td></tr>' for c in g["criteria"]) + "</tbody></table></section>"
                + '<section class="card"><h2>오늘 가격표</h2>' + (f'<table class="gt"><thead><tr><th>상품</th><th>양</th><th>가격</th><th>단위당</th><th>판매처</th></tr></thead><tbody>{table}</tbody></table>'
                                                                   if len(priced) >= 2 else "<p>가격 다시 확인 중이에요.</p>")
                + (f'<p class="t">마지막 확인 {md(last)} · 가격·재고는 바뀔 수 있어요</p>' if last else "")
                + (f'<p class="t">최근 7일 가격 변화: {" · ".join(chg)}</p>' if chg else '<p class="t">최근 7일 가격 변화 없음(우리 확인 기준)</p>' if len(priced) >= 2 else "") + "</section>"
                + ('<section class="card"><h2>출처</h2><ul>' + "".join(f'<li><a href="{html.escape(s["url"])}" rel="nofollow">{html.escape(str(s["name"]))}</a></li>' for s in g["sources"]) + "</ul></section>" if g["sources"] else "")
                + (f'<a class="btn2" href="{BASE}c/t/{GT_LINK["g2t"][g["slug"]][0]}.html">📌 지금 {html.escape(GT_LINK["g2t"][g["slug"]][1])} 가격 비교 →</a>' if SEO_V2 and g["slug"] in GT_LINK["g2t"] else "")
                + "".join(x for x in (f'<a class="btn2" href="{c_url(g["related_c"])}">관련 칸 더 보기 →</a>' if os.path.isfile(f"{out}/c/{g.get('related_c')}/index.html") else "",
                                      f'<a class="btn2" href="{html.escape(g["blog"])}">블로그 글 보기 →</a>' if str(g.get("blog") or "").startswith("https://") else "")))
        url = f"{BASE}guide/{g['slug']}/"
        ld = json.dumps({"@context": "https://schema.org", "@graph": [{"@type": "Article", "headline": g["title"], "dateModified": mod, "author": {"@type": "Organization", "name": TITLE}, "mainEntityOfPage": url},
                                                                      {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": n, "name": k["name"]} for n, (k, *_) in enumerate(rows, 1)]}]}, ensure_ascii=False)
        write(out, f"guide/{g['slug']}/", page(f"{g['title']} | {TITLE}", body, g.get("desc") or g["summary"], url, head=f'<script type="application/ld+json">{ld}</script>'))
        urls.append((url, mod))
    if gs:  # 11/13 Cowork: 점검 22:30 = 이유별 'guide 줄 X' 수(오래됨·기록 없음·링크 전)
        print("guide 줄 X 합계", sum(gx.values()), "·", " · ".join(f"{k} {gx[k]}" for k in ("가격 확인 오래됨", "가격 기록 없음", "파트너스 링크 전")))
    for d in os.listdir(f"{out}/guide") if os.path.isdir(f"{out}/guide") else ():  # 가이드에서 빠진 slug = 그 쪽 지움
        if os.path.isdir(f"{out}/guide/{d}") and d not in {g["slug"] for g in gs}:
            shutil.rmtree(f"{out}/guide/{d}")
    if gs and SEO_V2:  # 11/16: 계절(11~2월 겨울 품목) 먼저 · 칸별 h2 · ItemList
        win = int(today[5:7]) in (11, 12, 1, 2)
        sea = [g for g in gs if win and re.search(SEO_SEASON, f"{g.get('q') or ''} {g['title']}")]
        grp = collections.defaultdict(list)
        for g in gs:
            if g not in sea:
                grp[next((m[1] for m in CAT_META.values() if m[0] == g.get("related_c")), "그 밖의 가이드")].append(g)
        secs = ([("❄️ 지금 계절에 많이 찾는 것", sea)] if sea else []) + list(grp.items())
        a = lambda g: f'<a class="card" href="{BASE}guide/{g["slug"]}/"><b>{html.escape(g["title"])}</b><br><small>{html.escape(g.get("desc") or "")} · {int(g["updated"][5:7])}/{int(g["updated"][8:])} 고침</small></a>'
        order = [g for _, xs in secs for g in xs]
        ld = json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": "고르는 법 가이드", "itemListElement": [{"@type": "ListItem", "position": n, "url": f"{BASE}guide/{g['slug']}/", "name": g["title"]} for n, g in enumerate(order, 1)]}, ensure_ascii=False)
        write(out, "guide/", page(f"고르는 법 가이드 — 가격 비교·고르는 기준 {len(gs)}개 | {TITLE}", '<h1 class="h">📖 고르는 법 가이드</h1>' + "".join(
            f'<section class="sec" aria-labelledby="gh{k}"><h2 id="gh{k}">{html.escape(t)}</h2>' + "".join(a(g) for g in xs) + "</section>" for k, (t, xs) in enumerate(secs)),
            "전기요·가습기·핸드크림처럼 자주 사는 품목을 기준·단위당 가격으로 비교해 고르는 법 — 가격은 매일 확인", f"{BASE}guide/", head=f'<script type="application/ld+json">{ld}</script>'))
        urls.append((f"{BASE}guide/", max(m for _, m in urls)))
    elif gs:
        write(out, "guide/", page(f"고르는 법 가이드 | {TITLE}", '<h1 class="h">📖 고르는 법 가이드</h1>' + "".join(
            f'<a class="card" href="{BASE}guide/{g["slug"]}/"><b>{html.escape(g["title"])}</b><br><small>{html.escape(g.get("desc") or "")} · {int(g["updated"][5:7])}/{int(g["updated"][8:])} 고침</small></a>' for g in gs),
            "기준·가격을 비교해 고르는 법을 정리해요 — 가격은 매일 확인", f"{BASE}guide/"))
        urls.append((f"{BASE}guide/", max(m for _, m in urls)))
    elif os.path.isdir(f"{out}/guide"):
        shutil.rmtree(f"{out}/guide")
    return urls


SHORT, SHORT_SKIP = True, {"today", "steady", "t"}  # 11/1 진우 '사이트에 짧은 주소'(결정 21 '링크 깔끔하게'): hotdealpick.kr/<칸> → /c/<칸>/ · False = 만든 짧은 쪽 지움 · today = 최상위 /today · steady = steady.html(/steady) · t = 주제 폴더


def short_pages(out, heads):
    """짧은 주소 쪽(11/1): docs/c/<칸>/ 있는 칸마다 docs/<칸>/index.html = 이동 쪽(noindex · canonical = 본 쪽 · 사이트맵 X · 쿼리 그대로 · ref 없으면 들어온 곳 호스트를 ?ref로 —
    GoatCounter 유입이 '짧은 쪽'으로 안 바뀌게) + docs/short.json [{short, to, title}](Cowork 글·댓글용). 지난 short.json에 없던 최상위 이름(예약어 — alarm·p·today…)과 겹치면 안 만듦(로그)."""
    old = {x.get("to", "").strip("/").split("/")[-1] for x in (json.load(open(f"{out}/short.json")) if os.path.exists(f"{out}/short.json") else []) if isinstance(x, dict)}
    taken = {n.removesuffix(".html") for n in os.listdir(out)} - old
    cats = sorted(d for d in os.listdir(f"{out}/c") if os.path.isfile(f"{out}/c/{d}/index.html") and d not in SHORT_SKIP) if SHORT else []
    clash = [d for d in cats if d in taken]
    if clash:
        print("short 겹침 X", " ".join(clash))
    rows = []
    for d in [d for d in cats if d not in taken]:
        to, title = f"/c/{d}/", heads.get(d, d)
        js = ("(function(){var s=location.search,h='';try{h=document.referrer?new URL(document.referrer).hostname:''}catch(e){}"
              f"if(!/[?&](ref|utm_source)=/.test(s))s+=(s?'&':'?')+'ref='+encodeURIComponent(h&&h!==location.hostname?h:'short');location.replace('{to}'+s+location.hash)}})()")
        write(out, f"{d}/", f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
                            f'<link rel="canonical" href="{BASE}c/{d}/"><title>{html.escape(title)} | 핫딜픽</title><script>{js}</script><noscript><meta http-equiv="refresh" content="0;url={to}"></noscript></head>'
                            f'<body><a href="{to}">{html.escape(title)} 보기 →</a></body></html>')
        rows.append({"short": f"{urllib.parse.urlsplit(BASE).netloc}/{d}", "to": to, "title": title})
    for d in old - {r["to"].strip("/").split("/")[-1] for r in rows}:  # 없어진 칸·SHORT 끔 = 지난번 짧은 쪽 지움
        if d and os.path.isdir(f"{out}/{d}"):
            shutil.rmtree(f"{out}/{d}")
    if rows:
        json.dump(rows, open(f"{out}/short.json", "w"), ensure_ascii=False, indent=0)
    elif os.path.exists(f"{out}/short.json"):
        os.remove(f"{out}/short.json")
    return rows


P_WORTH_MIN = 5  # 11/7 09:4x 진우 '5번으로 하자, 그리고 나서 또 조절하자' — 사이트맵 딜 쪽 가격 기록 확인 수 기준(3 -> 5)


INDEX_TODO, INDEX_TODO_N, INDEX_TODO_KEEP = "index_todo.json", 10, 7  # 11/7 Cowork: 구글 색인 요청 목록(docs/ — 구글은 요청 API가 없어 Cowork가 GSC에서 클릭) · 하루 10개 · 넣은 것 7일 다시 X
INDEX_KINDS = (("today", "today/"), ("topic", "c/t/"), ("event", "e/"), ("guide", "guide/"), ("cat", "c/"), ("deal", "p/"))  # 우선순위 순 · 그 밖 = other(맨 뒤)


def index_todo(out, urls, today):
    """11/7 Cowork: 이번 빌드 사이트맵 주소 중 앞 sitemap.xml에 없던 것 -> 줄(q, 7일) -> 오늘 목록(urls) INDEX_TODO_N개까지(today/ > c/t/ > e/ > guide/ > c/ > p/ > 그 밖, 같은 칸은 먼저 들어온 순)
    · 넣은 주소(done) 7일 다시 X · 사이트맵에서 빠진 주소 X · 앞 사이트맵이 없으면(첫 빌드) 새 것으로 안 봄 -> docs/index_todo.json {date, urls:[{url, kind, added}], q, done} -> (오늘 수, 줄 수)."""
    kind = lambda u: next((k for k, pre in INDEX_KINDS if u[len(BASE):].startswith(pre)), "other")
    rank = {k: n for n, (k, _) in enumerate(INDEX_KINDS)}
    try:
        prev = set(re.findall(r"<loc>([^<]+)</loc>", open(f"{out}/sitemap.xml", encoding="utf-8").read()))
    except OSError:
        prev = None
    try:
        d = json.load(open(f"{out}/{INDEX_TODO}", encoding="utf-8"))
        d = d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        d = {}
    cut, cur = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - INDEX_TODO_KEEP * 86400)), {u for u, _ in urls}
    done = {u: t for u, t in (d.get("done") or {}).items() if isinstance(t, str) and t > cut}
    lst = [x for x in d.get("urls") or [] if isinstance(x, dict) and x.get("url") in cur] if d.get("date") == today else []
    q = {x["url"]: x for x in d.get("q") or [] if isinstance(x, dict) and x.get("url") in cur and x["url"] not in done and str(x.get("added", "")) > cut}
    for u in sorted(cur - (prev if prev is not None else cur)):
        if u not in done and u not in q:
            q[u] = {"url": u, "kind": kind(u), "added": today}
    for x in sorted(q.values(), key=lambda x: (rank.get(x["kind"], 99), x["added"], x["url"])):
        if len(lst) >= INDEX_TODO_N:
            break
        lst.append(x)
        done[x["url"]] = today
    q = [x for u, x in q.items() if u not in done]
    json.dump({"date": today, "urls": lst, "q": q, "done": done}, open(f"{out}/{INDEX_TODO}", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    return len(lst), len(q)


def p_worth_fn(now_ts):
    """11/7 진우 '구글 노출 늘리기' ①(서치콘솔: 사이트맵 p 771 = 본문 대부분 공통 틀 · 발견됨-색인 안 됨 1,015): 딜 쪽 중 색인·사이트맵에 둘 값어치 -> (i, p) -> bool.
    = 가격 기록 P_WORTH_MIN번↑(price_hist 확인 수) · 주제 쪽(c/t)·가이드에 걸린 상품 · 최근 7일 사이트 클릭(gc_top.json week — hotdeal.gc_top이 7일 모음)."""
    h, ev = ph_load(), ev_info()
    try:
        wk = set(json.load(open("gc_top.json")).get("week") or {})
    except (OSError, ValueError, AttributeError):
        wk = set()
    gd = {str(k["pid"]) for g in guides_load() for k in g.get("picks") or [] if k.get("pid")}

    def worth(i, p):
        u = p.get("url") or ""
        e = ev.get(u) or {}
        st = e.get("pid") and ph_stat(h.get(ph_key(e, u)), now_ts)
        return bool(TOPIC_OF.get(i) or str(e.get("pid")) in gd or u in wk or u.split("?")[0] in wk or st and st["n"] >= P_WORTH_MIN)
    return worth


def noindex_file(out, u):
    """사이트맵 주소 -> 그 쪽이 noindex인지(파일 없음 = True — 사이트맵에 안 넣음)."""
    try:
        return b'name="robots" content="noindex' in open(f"{out}/{u[len(BASE):]}" + ("index.html" if u.endswith("/") else ""), "rb").read()
    except OSError:
        return True


RSS_MAX = 100_000  # 11/7 진우 'RSS에 사진·요약'(네이버: 사진 포함 본문 권장 · 크면 제출 제한): rss.xml 크기 상한 — 넘으면 요약 줄부터 줄임


def rss_pic(out, u, ps):
    """RSS 대표 사진 1장 = 그 쪽 html에 실제로 있는 상품 사진 그대로(쿠팡 = 상품 사진 · 토스만 모은 쪽 = 토스 원본 + 출처 · 네이버·toss_noimg X) -> html('' = 사진 X)."""
    toss = bool(ps) and all(shop_of(p) == "toss" for p in ps)  # 쿠팡과 토스 한 항목에 섞지 X
    try:
        page_html = open(f"{out}/{u[len(BASE):]}" + ("index.html" if u.endswith("/") else ""), encoding="utf-8").read()
    except OSError:
        return ""
    for p in ps:
        im = (toss_img(p) if toss else img_of(p)) if (shop_of(p) == "toss") == toss else ""
        if im and f'src="{html.escape(im)}"' in page_html:
            return f'<p><img src="{html.escape(im)}" alt="{alt_of(p)}"></p>' + (f"<p>{PHOTO_CREDIT}</p>" if toss else "")
    return ""


def rss_xml(out, rss):
    """rss.xml: 항목 = (제목, 주소, 요약 줄들, 시각, guid, 상품 글들) -> description CDATA = 대표 사진 1장 + 요약 3~5줄(쪽에 있는 사실만) · RSS_MAX 넘으면 줄부터 줄임(그래도 넘으면 사진 뺌)."""
    pics = {u: rss_pic(out, u, ps) for _, u, _, _, _, ps in rss}
    for keep, pic in ((5, True), (3, True), (2, True), (1, True), (1, False)):
        body = "".join(f'<item><title>{html.escape(t)}</title><link>{u}</link>' + (f'<guid isPermaLink="false">{g}</guid>' if g else f"<guid>{u}</guid>")
                       + "<description><![CDATA[" + (pics[u] if pic else "") + "<p>" + "<br>".join(html.escape(l) for l in [l for l in ls if l][:keep]) + "</p>]]></description>"
                       f'<pubDate>{time.strftime("%a, %d %b %Y %H:%M:00 +0900", time.strptime(w, "%Y-%m-%d %H:%M"))}</pubDate></item>' for t, u, ls, w, g, _ in rss)
        x = (f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{TITLE}</title><link>{BASE}</link><description>쿠팡·토스·네이버 생필품·식품·화장품 특가를 매일 골라 정리해요</description><language>ko</language>'
             + body + "</channel></rss>")
        if len(x.encode()) <= RSS_MAX:
            return x
    return x


def build(posts, out="docs"):
    global MICONS, SITE_SUB, TIMG, TOSSM
    SITE_SUB = site_subs()
    evi = ev_info()
    et = {u: s for u in evi if (s := tev_img({"url": u}, evi))}  # 12/4 진우 토스 예약 사진(events img) — API 썸네일(1일 안)이 있으면 그쪽
    try:
        sd = json.load(open(SEEN_FILE, encoding="utf-8"))
        TOSSM = sd.get("tossid", {}).get("m", {})
        TIMG = {**et, **toss_imgs(TOSSM)}
    except (OSError, ValueError, AttributeError):  # 로컬·첫 실행(seen 없음) = 토스 사진 = 예약 사진만
        sd, TIMG, TOSSM = {}, et, {}
    cpi_load(sd if isinstance(sd, dict) else {})  # 11/9 쿠팡 사진 채움(img 없는 글)
    PH.clear()
    PH.update(ph_load())
    GUIDE_NAV.clear()  # 11/2 가이드 '고르는 법 보기' — 칸·딜 쪽·홈·/c/
    for g in guides_load():
        GUIDE_NAV[g.get("related_c") or ""] = GUIDE_NAV.get(g.get("related_c") or "", "") + f'<a class="btn2" href="{BASE}guide/{g["slug"]}/">📖 {html.escape(g["title"])} — 고르는 법 보기</a>'
        GUIDE_NAV["*"] = GUIDE_NAV.get("*", "") + f'<a class="btn2" href="{BASE}guide/{g["slug"]}/">📖 {html.escape(g["title"])}</a>'
    os.makedirs(f"{out}/p", exist_ok=True)
    MICONS = {f[:-4] for f in os.listdir(f"{out}/icons/mall") if f.endswith(".png")} if os.path.isdir(f"{out}/icons/mall") else set()  # V 몰 로고(있는 것만)
    open(f"{out}/.nojekyll", "w").close()
    open(f"{out}/CNAME", "w").write(BASE.split("/")[2])  # GitHub Pages 커스텀 도메인 (재생성 때 안 날아가게)
    open(f"{out}/s.css", "w").write(CSS)
    latest = posts[-1]["t"][:10] if posts else ""
    urls = [(BASE, latest)]
    days = sorted({p["t"][:10] for p in posts if not p["text"].startswith("📋")}, reverse=True)
    noaff = {i for i, p in enumerate(posts) if not p["text"].startswith("📋") and not site_ok(p)}  # 사이트에서 뺀 비제휴 딜(site_ok) = 새 p/ 쪽 X · 있는 쪽은 그대로(목록·사이트맵·RSS·같이 보기·지난 딜·최저가 기록 X)
    gone = shelf_gone(posts) | noaff  # 채널 글로 이어진 진열 글 = 같이 보기·목록·사이트맵 X(페이지는 그대로)
    home = home_pool(posts, days)
    it = items(posts, days, home)
    now_ts = time.time()
    today = time.strftime("%Y-%m-%d", time.gmtime(now_ts + 9 * 3600))
    ds = drops(posts, it, now_ts)
    DROPS.clear()
    DROPS.update({i: (pct, r, c) for i, _, _, _, _, pct, r, c in ds})
    evs = events_on(it, today)
    evi = {i for g in evs for i, _, _ in g["xs"]}  # 진행 중 기획전 상품 = 홈 오늘의 픽·🔥·👍·TOP 10·오늘 마감 칸 X(배너로만 — 품목 칸·검색·목록 쪽은 그대로)
    dl = deadline_list(it, evi, today)
    cur = {posts[j].get("url"): j for j in sorted(home) if posts[j].get("url") and not bundle_of(posts[j])}  # 주소 -> 지금 진열 글(같은 상품 최신)
    st = lambda i, p: home.get(i) or (p.get("own") and p.get("url") in cur and home[cur[p["url"]]]) or (4, None, f'{int(p["t"][5:7])}/{int(p["t"][8:10])} 게시' if p["t"][:10] not in days[:3] else "", [], False)  # 목록 밖 = 같은 상품 지금 상태, 없으면 배지 X(지난 딜을 🔥 특가라고 X) + 게시 날짜
    pool = [(j, q, set(keys(q).split())) for j, q in enumerate(posts) if q["t"][:10] in days[:2] and not q["text"].startswith("📋") and j not in gone
            and aff(q.get("url")) and "특가로는 약한 제품" not in q["text"] and not bundle_of(q)]
    had = set(REC_KEEP) | ({f[:-5] for f in os.listdir(f"{out}/c") if f.endswith(".html")} if os.path.isdir(f"{out}/c") else set())  # 있던 기록 쪽 주소(색인) — TT-2: SS로 수수료 링크 기록이 줄어 지워지던 것
    recs = {k: v for k, v in price_records(posts, skip=noaff, least=1).items() if len(v[2]) >= PRICE_MIN or k in had}
    bycat = {}  # TT-2 ②: 딜 쪽 '같은 칸 다른 딜' — 칸마다 진열 상품(🔥 먼저 · 일시 품절 X), '' = 🔥 지금 특가(칸 없는 딜)
    for x in it:
        if x[2][0] != 3:
            bycat.setdefault(cat_of(x[1]), []).append(x)
    bycat[""] = [x for x in it if x[2][0] == 0]
    tps, now_k, seo_k = topics(it), time.strftime("%Y-%m-%d %H:%M", time.gmtime(now_ts + 9 * 3600)), 0
    TOPIC_OF.clear()
    TOPIC_OF.update({x[0]: (g["slug"], g["name"]) for g in reversed(tps) for x in g["xs"]})  # 여러 주제 = 최근 큐레이션 것
    GT_LINK.update(gt_match(tps, guides_load()) if SEO_V2 else {"g2t": {}, "t2g": {}})
    TOPIC_NAV.clear()
    tnav = lambda gs: ('<nav class="recs" aria-label="주제별 비교"><h3>📌 주제별 모음·단위가 비교</h3>' + "".join(f'<a href="{BASE}c/t/{g["slug"]}.html">{html.escape(g["name"])}</a>' for g in gs) + "</nav>") if gs else ""
    TOPIC_NAV.update({m[0]: tnav([g for g in tps if g["cat"] == k]) for k, m in CAT_META.items()}, **{"*": tnav(tps)})
    os.makedirs(f"{out}/c/t", exist_ok=True) if tps else None
    trss = []
    for g in tps:  # TT-2 ⑥ 주제 쪽 /c/t/주소.html = 사이트맵 앞쪽(홈 바로 뒤)
        ti, sd, body, ld = topic_page(g, tps, today, now_k)
        trss.append((ti.split(" | ")[0], f"{BASE}c/t/{g['slug']}.html", [sd, f"{md_of(today)} 업데이트"], f"{today} 00:00", f"t-{g['slug']}-{today}", [x[1] for x in g["xs"]]))  # 11/7 RSS = 색인 남기는 쪽만 · 요약 = 쪽 설명(품목·N개·1위)
        open(f"{out}/c/t/{g['slug']}.html", "w").write(page(ti, body, sd, f"{BASE}c/t/{g['slug']}.html", cur="cats", head=ld_tag(ld) + crumb((tc := CAT_META.get(g["cat"])) and (tc[1], c_url(tc[0])), (g["name"], f"{BASE}c/t/{g['slug']}.html"))))
        urls.append((f"{BASE}c/t/{g['slug']}.html", today))
    for f in os.listdir(f"{out}/c/t") if os.path.isdir(f"{out}/c/t") else []:  # 상품이 빠진 옛 주제 쪽 = 안내 쪽(noindex — 옛 큐레이션 링크는 열림)
        if f.endswith(".html") and f[:-5] not in {g["slug"] for g in tps}:
            open(f"{out}/c/t/{f}", "w").write(page(f"주제 비교 | {TITLE}", f'<p class="t">이 주제 상품은 지금 진열에서 빠졌어요.</p><a class="btn2" href="{BASE}c/">🗂️ 카테고리에서 찾기 →</a>', "", f"{BASE}c/t/{f}", noindex=True))
    set_pages(out, it, today)
    os.makedirs(f"{out}/c", exist_ok=True)
    for f in os.listdir(f"{out}/c"):  # 품목에서 빠진 옛 기록 페이지(c/*.html)만 지움 — 목록 쪽 폴더(c/life/ 등)는 그대로 · 기록 품목 쪽 = 안내 쪽(아래)
        if f.endswith(".html") and f[:-5] not in recs and f[:-5] not in {pi[0] for pi in PRICE_ITEMS}:
            os.remove(f"{out}/c/{f}")
    for pi in PRICE_ITEMS:  # 있던 기록 쪽인데 지금 진열 기록 0개 = 안내 쪽(noindex — 옛 링크·검색 결과는 열림, 기록이 다시 생기면 다시 기록 쪽) · 이름 it = 진열 목록(덮어쓰기 X)
        if pi[0] in had and pi[0] not in recs:
            open(f"{out}/c/{pi[0]}.html", "w").write(page(f"{pi[1]} 가격 기록 | {TITLE}", f'<p class="t">지금은 핫딜픽에 진열 중인 {pi[1]} 특가가 없어요. 새로 올라오면 이 쪽에 다시 모여요.</p><a class="btn2" href="{c_url("hot")}">🔥 지금 특가 보기 →</a>',
                                                          "", f"{BASE}c/{pi[0]}.html", noindex=True))
    for k, rec in recs.items():
        body, desc, note = record_page(k, rec, recs)
        open(f"{out}/c/{k}.html", "w").write(page(f"{rec[0]} {rec[1]} 가격 비교 — 가격 기록 {len(rec[2])}개 | {TITLE}", body, desc, f"{BASE}c/{k}.html", note=note, cur="cats"))
        urls.append((f"{BASE}c/{k}.html", max(r[3]["t"][:10] for r in rec[2])))
    revs, rpids = rev_pids(out)  # HHH① 구매후기 요약 칸
    worth, pn = p_worth_fn(now_ts), [0, 0]  # 11/7 사이트맵 다이어트: [사이트맵 p, noindex p]
    for i, p in reversed(list(enumerate(posts))):
        if i in noaff:  # 수수료 링크 없는 딜 = 새 쪽 X · 있던 쪽 = 구매 버튼 없는 안내 쪽(noindex — 옛 채널·Threads 링크는 열림 · SS 10/26: 수수료 링크로 바뀌면 다시 상품 쪽)
            if os.path.exists(f"{out}/p/{i}.html"):
                open(f"{out}/p/{i}.html", "w").write(page(f"{title_of(p['text'])} | {TITLE}", f'<p class="t">이 상품은 지금 핫딜픽에서 내렸어요.</p><a class="btn2" href="{BASE}">🔥 지금 특가 보기 →</a>', "", f"{BASE}p/{i}.html", noindex=True))
            continue
        url, rel, sh = f"{BASE}p/{i}.html", related(i, p, pool), home.get(i)
        more = rel and f'<section class="sec" aria-labelledby="relh"><h2 id="relh">같이 보면 좋은 딜</h2><div class="cards">{"".join(card(j, q, st(j, q)) for j, q in rel)}</div>' + (f'<p class="t">{TOSS_LINE}</p>' if any(shop_of(q) == "toss" for _, q in rel) else "") + '</section>'
        note = p["text"].split("\n", 1)[0] if urllib.parse.urlsplit(p.get("url") or "").netloc in NAVER_HOSTS + OY_HOSTS and p["text"].startswith(NOTE_STARTS) else ""  # 네이버·올영: 그 프로그램 문구 그대로 맨 앞(변형·누락 시 패널티)
        curp = price_bits(p, sh)[0] if sh and sh[1] is not None else None  # 진열 상태 가격(확인가 · 토스 대기 = '' 숨김) — 없으면 글의 가격(cur = 주소 -> 글 번호, 덮어쓰기 X)
        ti, sd, ld = seo(i, p, curp)
        it_ = price_item(p)
        rl = it_ and it_[0] in recs and f'<a class="btn2" href="{BASE}c/{it_[0]}.html">📈 {it_[1]} {it_[3]} 가격 기록 보기</a>'  # 그 품목 기록 페이지로(내부 링크 — 검색 로봇이 찾게)
        c = CAT_META.get(cat_of(p))
        back = f'<a class="btn2" href="{c_url(c[0] if c else "hot")}">{c[2] + " " + c[1] if c else "🔥 지금 특가"} 더 보기 →</a>'
        newer = cur.get(p.get("url")) if sh is None and p.get("own") and cur.get(p.get("url"), i) != i else None  # 같은 상품 새 글(진열 이어받음)
        sp = spec_of(parse(title_of(p["text"]))[1])
        extra = "" if p["text"].startswith("📋") else series_line(p, posts) if bundle_of(p) else (f'<div class="u">📦 구성 {html.escape(sp)}</div>' if sp else "") + rec_line(i, p, recs) + deal_state(p, sh, newer)  # TT-2 ⑤ 고유 내용
        tp = TOPIC_OF.get(i)
        tb = f'<a class="btn2" href="{BASE}c/t/{tp[0]}.html">' + (f"📊 같은 품목 가격 비교 → {html.escape(tp[1])}" if SEO_V2 else f"📌 {html.escape(tp[1])} 모아 보기 →") + "</a>" if tp else ""
        seo_k += bool(tp)
        open(f"{out}/p/{i}.html", "w").write(page(ti, deal_card(i, p, extra, () if p["text"].startswith("📋") else buy_tips(p, sh), curp) + rev_box(p, revs, rpids)
                                                  + (rl or "") + tb + GUIDE_NAV.get(c[0] if c else "", "") + (more or "")
                                                  + same_cat(i, p, bycat, {j for j, _ in rel or []}) + back + SEEN_JS, sd, url, note=note, head=(ld or "") + crumb(c and (c[1], c_url(c[0])), (parse(title_of(p["text"]))[1] or ti, url)), og=img_of(p),
                                                  noindex=(nx := sh is None or sh[0] == 3 or not worth(i, p))))  # TT-2 ①⑦: 끝난 딜(진열 밖)·일시 품절 = noindex(사람은 그대로 봄) · 11/7 값어치 없는 딜 쪽 = noindex,follow
        pn[nx] += 1
        if not nx:  # 11/7 진우 '구글 노출': 사이트맵 딜 = 값어치 있는 진행 중 쪽만(p_worth_fn)
            urls.append((url, p["t"][:10]))
    ls = lists(posts, days, home)
    ig_top(posts, out, now_ts)
    tops = top_list(posts, it, evi)
    ls.update(drop=("📉 가격 내려간 상품", f"같은 구성(같은 링크) 처음 올린 가격보다 {DROP_MIN}%↑ 내린 쿠팡·네이버 상품 · 우리 기록 대비", [(i, p, sh) for i, p, sh, *_ in ds], ""),
              today=("⏰ 오늘 마감", "오늘 밤 12시에 끝나는 특가(토스 하루특가·선착순 등)", dl, ""), rehot=("🔁 다시 특가", "특가 가격으로 다시 돌아온 상품", [x for x in it if x[2][0] == 0 and x[2][4]], ""), top=(tops[0], f"{tops[1]} 순위", tops[2], ""))  # 10/24 Cowork '변경 찾기' 상태 쪽(사이트맵)
    for slug, (head, desc, xs, mall) in ls.items():
        for u, k, ti, sd, body, ld in (mall_page(slug, head, desc, xs, recs) if mall else list_pages(slug, head, desc, xs, mall, recs)):
            write(out, u[len(BASE):], page(ti, body, sd, u, cur="fire" if slug in dict(STAT_CHIPS) else "cats", noindex=k > 1, head=(ld and ld_tag(ld) or "") + crumb((re.sub(r"^\W+", "", head).strip() or slug, c_url(slug))), dis=SHOP_NOTES["toss"] if slug == "toss" else ""))  # 토스 쪽 맨 위 = 토스 대가성 문구만(다른 몰 이름 X — Q 11/5)
            urls.append((u, latest))
        n = 1 if mall else max(1, -(-len(xs) // PER))
        for d in os.listdir(f"{out}/c/{slug}"):  # 목록이 줄면 뒤쪽 옛 쪽(c/이름/N/) 지움 — 남으면 옛 카드·자기 canonical로 검색에 남음
            if d.isdigit() and int(d) > n:
                shutil.rmtree(f"{out}/c/{slug}/{d}")
    for d in os.listdir(f"{out}/c"):  # 없어진 목록 이름 폴더도
        if os.path.isdir(f"{out}/c/{d}") and d not in ls and d not in ("t", "s"):  # t = 주제 쪽(TT-2) · s = 글 상품 모음 쪽(M2 set_pages — 11/6 빠져서 같은 빌드에서 지워짐 = 큐레이션 링크 404)
            shutil.rmtree(f"{out}/c/{d}")
    write(out, "c/women/", page(f"여성용품 → 생필품 | {TITLE}", f'<p class="t">여성용품은 생필품 칸으로 합쳤어요.</p><a class="btn2" href="{c_url("life")}">🧻 생필품 특가 보기 →</a>', "", f"{BASE}c/women/", noindex=True, head=f'<meta http-equiv="refresh" content="0;url={c_url("life")}">'))  # AAA: 옛 여성용품 칸 주소 = 생필품으로(noindex · 사이트맵 X)
    mc = collections.Counter(shop_of(p) for _, p, _ in it)
    write(out, "c/", page(f"카테고리 | {TITLE}", '<h1 class="h">🗂️ 카테고리</h1><div class="t">쇼핑몰·상태·품목으로 골라 보세요</div><h2 class="ch">🛍 쇼핑몰로 찾기</h2><nav class="mt3" aria-label="쇼핑몰">'
                          + "".join(f'<a class="mt {k}" href="{c_url(k)}" data-gc="mall/{k}"><b>{mall_label(k, n)}</b><small>{sub}</small><i>{mc[k]}개</i></a>' for k, n, sub in MALL_BTN) + "</nav>"
                          + stat_chips("") + '<h2 class="ch">🗂 품목으로 찾기</h2>' + tiles(tuple(CAT_META), True) + (TOPIC_NAV.get("*") or "") + GUIDE_NAV.get("*", "") + (rec_nav(recs) or "") + LSW + LSW_JS,
                         "생필품·식품·뷰티·주방·세탁·간식·커피·차·겨울템 — 품목별 특가 모음", f"{BASE}c/", cur="cats"))
    urls.append((f"{BASE}c/", latest))
    top = lambda xs: [x for x in xs if x[0] not in evi]
    day, ps = today_picks(posts, top(it), recs, out)
    os.makedirs(f"{out}/e", exist_ok=True)
    for f in os.listdir(f"{out}/e"):  # 마감 지난(또는 없어진) 행사 쪽 = 내림(상품 카드는 품목 칸에 그대로)
        if f.endswith(".html") and f[:-5] not in {g["slug"] for g in evs}:
            os.remove(f"{out}/e/{f}")
    for g in evs:
        ti, sd, body, ld = ev_page(g, today)
        open(f"{out}/e/{g['slug']}.html", "w").write(page(ti, body, sd, f"{BASE}e/{g['slug']}.html", cur="fire", head=ld and ld_tag(ld) or ""))
        urls.append((f"{BASE}e/{g['slug']}.html", latest))
    try:
        saved_picks = json.load(open(f"{out}/{PICKS}"))
    except (OSError, ValueError):
        saved_picks = {}
    pdays = sorted(saved_picks)
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600))
    for n_, d in enumerate(pdays):  # 날짜 쪽 /today/YYYY-MM-DD/ — 오늘 = 홈과 같은 픽, 지난날 = 저장 목록 중 지금도 진열된 것(빠진 상품·문제 상품 X)만 지금 상태로 · 앞뒤 날짜 링크
        dps = ps if d == day == today else [(cur[u], posts[cur[u]], home[cur[u]]) for i in saved_picks[d] if i < len(posts) and (u := posts[i].get("url")) in cur]
        md, mdk = f"{int(d[5:7])}/{int(d[8:10])}", f"{int(d[5:7])}월 {int(d[8:10])}일"
        names = " · ".join(parse(title_of(p["text"]))[1] + (f" {price_bits(p, sh)[0]}" if price_bits(p, sh)[0] and shop_of(p) != "toss" else "") for _, p, sh in dps)  # 토스 = 설명에 가격 X(게시 시점 표기가 쪽에만)
        ld = {"@context": "https://schema.org", "@type": "ItemList", "name": f"오늘의 픽 {md}", "itemListElement": [{"@type": "ListItem", "position": n, "url": f"{BASE}p/{i}.html", "name": parse(title_of(p["text"]))[1], **({"image": img_of(p)} if img_of(p) else {})}
                                                                                                    for n, (i, p, _) in enumerate(dps, 1)]}
        malls = "·".join(dict.fromkeys(n for k, n, _ in MALLS for _, p, _ in dps if shop_of(p) == k)) or "핫딜"
        nav = '<nav class="pg" aria-label="날짜">' + (f'<a class="btn2" href="{BASE}today/{pdays[n_ - 1]}/" rel="prev">← {int(pdays[n_ - 1][5:7])}/{int(pdays[n_ - 1][8:10])} 픽</a>' if n_ else "") \
            + (f'<a class="btn2" href="{BASE}today/{pdays[n_ + 1]}/" rel="next">{int(pdays[n_ + 1][5:7])}/{int(pdays[n_ + 1][8:10])} 픽 →</a>' if n_ + 1 < len(pdays) else "") + "</nav>"
        nav = "" if nav.endswith('"날짜"></nav>') else nav  # 앞뒤 날짜 없음(첫날) = 빈 칸 X(16:00 점검)
        write(out, f"today/{d}/", page(f"오늘의 픽 — {mdk} {malls} 특가 | {TITLE}", f'<h1 class="h">오늘의 픽 · {mdk}</h1>' + (pick_section(d, dps, True) or '<p class="t">이날 고른 상품은 지금 진열에서 빠졌어요.</p>') + nav
                                       + top4("fire", "hot", "🔥 지금 특가", top(ls["hot"][2]), {i for i, _, _ in dps}), f"{mdk} 핫딜픽 오늘의 픽 — {names}"[:150], f"{BASE}today/{d}/",
                                       head=ld_tag(ld), kind="article", cur="home"))  # og = 기본 그림 OG_IMG(인스타 카드는 다른 5개 딜이라 X)
        if d == day and dps:  # 날짜 쪽 = 사이트맵 X(TT-2 ①) · 11/7 Cowork(네이버 하루 1~2쪽): 오늘 날짜 쪽 1개만 사이트맵(RSS·IndexNow 허브 — 지난날 = X)
            urls.append((f"{BASE}today/{d}/", d))
    try:
        plinks = json.load(open(PROMO_LINKS))
    except (OSError, ValueError):
        plinks = {}
    plinks = plinks if isinstance(plinks, dict) else {}
    icons = MICONS
    tagged, slugs = {}, {g["tag"]: g["slug"] for g in evs}
    for e in ev_list() + [p for p in posts if p.get("tag") not in slugs]:  # posts tag = 봇이 진열한 글(AA 쿠가세 저녁 가전 — events에 없음) · 행사 쪽(e/) 있는 tag = events 상품만(카드 개수 = 행사 쪽 상품)
        if isinstance(e, dict) and isinstance(e.get("tag"), str) and isinstance(e.get("url"), str):
            tagged.setdefault(e["tag"], set()).add(e["url"])
    ps_ = promo_shown(promo_list(today), it, tagged, plinks)  # 기획전 모음(10/25 Cowork·진우 — promos.json, 제휴 되는 것만): 홈 띠 + /events/
    band = promo_band(ps_, it, tagged, slugs, plinks, icons, today)
    ptags = {p.get("tag") for p, _ in promo_now(ps_, today)} if band else set()  # 옛 기획전 넘김 배너(events tag) = 기획전 띠에 없는 행사만(같은 행사 두 번 X)
    evh = f"{BASE}events/" if any(st != "past" for _, st, _ in ps_) else ""
    ti, sd, pbody = promo_page(ps_, it, tagged, slugs, plinks, icons, today)
    if CAL_ON:  # 11/16 쇼핑 달력: 구독 .ics(지난 행사·골드박스 X) + 행사마다 .ics(없어진 행사 파일 = 지움) · DTSTAMP = promos.json 고친 시각(안 바뀌면 파일 그대로)
        try:
            up = str(json.load(open(PROMOS)).get("updated") or "2026-01-01 00:00")
        except (OSError, ValueError, AttributeError):
            up = "2026-01-01 00:00"
        stamp, cps = time.strftime("%Y%m%dT%H%M00Z", time.gmtime(calendar.timegm(time.strptime(up[:16], "%Y-%m-%d %H:%M")) - 9 * 3600)), [p for p, st, _ in ps_ if st != "past"]
        write(out, CAL_FILE, calendar_ics(cps, stamp))
        for f in os.listdir(f"{out}/{CAL_DIR}") if os.path.isdir(f"{out}/{CAL_DIR}") else ():
            if f.endswith(".ics") and f[:-4] not in {p["id"] for p in cps}:
                os.remove(f"{out}/{CAL_DIR}/{f}")
        for p in cps:
            write(out, f"{CAL_DIR}/{p['id']}.ics", calendar_ics([p], stamp, promo_cal(p)[0]))
    write(out, "events/", page(ti, pbody, sd, f"{BASE}events/", cur="fire", noindex=not evh, ogt=f"기획전 모음 · {TITLE}"))  # og 그림 = 기본 그림 OG_IMG(Threads 정보 글 링크 카드)
    write(out, "clips/", clips_page(out))  # 진우용 네이버 클립(noindex·사이트맵 X·메뉴 X)
    if evh:
        urls.append((f"{BASE}events/", today))
    cp = card_picks(posts, out)
    hot, hot_ids = hot_section(it, evi, today)
    fx = [x for x in it if f'href="{BASE}p/{x[0]}.html"' in hot]  # 🔥 = 탭 전부 합쳐 1번
    tdrop = []
    tsh = toss_home(it, evi, dl[:12], fx, today=today, drop=tdrop)  # 11/7 💙 토스 특가 = 🔥 다음(같은 상품 2번 셈에 들어감 — 🔥 섞는 비율은 그대로)
    print(f"홈 토스 특가 {len(tsh)} (오래돼 뺀 {len(tdrop)}) · 토스 칸별(/c/toss/) " + " · ".join(f"{CAT_META[k][1].split('·')[0]} {n}" for k, n in collections.Counter(cat_of(p) for _, p, _ in ls.get("toss", ("", "", []))[2]).most_common() if k in CAT_META))
    dsh = cap2(ds, dl[:12], fx, tsh)  # 같은 상품 홈 최대 2번: 오늘 마감 > 🔥 > 💙 토스 > 📉 > 픽 > 꾸준템(10/24 진우 v3 ② · TOP 10·찜/본·숨은 #today X)
    psh = cap2(ps, dl[:12], fx, tsh, dsh[:DROP_N])  # 홈 픽만(날짜 쪽·RSS는 저장 목록 그대로)
    stx = mix(cap2([x for x in top(ls["steady"][2]) if x[0] not in hot_ids], dl[:12], fx, tsh, dsh[:DROP_N], psh), 10)  # 👍 = 몰 섞기(10/24 Cowork '쿠팡 꾸준템도') · 🔥 줄에 나온 건 X
    body = (cp.replace('<section class="card" id="today"', '<section class="card" id="today" hidden', 1) + hot + re.sub(r"</section>$", f'<a class="more2" href="{BASE}c/toss/">토스 전체 보기 →</a></section>', hs_section("tossh", "💙 토스 특가", f"{len(tsh)}개", tsh, f"{BASE}c/toss/")) + MY + MY_JS + top_section(*tops) + deadline_section(dl, evs, today) + drop_section(dsh, today, len(ds))
            + hs_section("pick", "⭐ 오늘의 픽", md_of(day) if day else "", psh, f"{BASE}today/{day}/" if day else "")
            + hs_section("steady", "👍 꾸준히 주문 들어오는 것", f"{len(top(ls['steady'][2]))}개", stx, c_url("steady")) + (rec_nav(recs) or "")
            + ('<a class="u" style="display:block;padding:10px 2px 0;text-decoration:none" href="#today">📸 인스타·Threads 카드 번호로 찾기 →</a>' if 'id="today"' in cp else "")
            + f'<a class="btn2" href="{BASE}all.html">지난 딜 전체 보기 →</a>' + TAB_JS + LSW + LSW_JS) if posts else "<p>첫 딜을 준비 중이에요.</p>"
    hd = "쿠팡·토스·네이버 생필품·식품·화장품 특가를 매일 골라 정리해요. 오늘의 픽 3개, 지금 특가, 꾸준히 주문 들어오는 것까지."
    ld = json.dumps({"@context": "https://schema.org", "@graph": [{"@type": "WebSite", "name": TITLE, "alternateName": ALT_NAMES, "url": BASE, "inLanguage": "ko", "description": hd,
                                                                   "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": f"{BASE}?q={{search_term_string}}"}, "query-input": "required name=search_term_string"}},  # 11/7: 사이트 검색(SEARCH_JS ?q=)  # TT 10/27: 검색 '핫딜픽' 같은 이름 다른 곳보다 위로 — 다른 표기도 같은 사이트
                                                                  {"@type": "Organization", "name": TITLE, "alternateName": ALT_NAMES, "url": BASE, "logo": f"{BASE}icons/icon-512.png", "sameAs": [INSTA, THREADS, BLOG, CHANNEL]}]}, ensure_ascii=False)
    open(f"{out}/index.html", "w").write(page(f"{TITLE}(hotdealpick) - 오늘의 핫딜·특가 모음 (쿠팡·네이버·토스)", body + GUIDE_NAV.get("*", "") + HASH_JS,
                                              hd, BASE, top=INSTALL,
                                              head=f'<script type="application/ld+json">{ld}</script>{HREF_KO_EN}', cur="home", lead=band + f'<div class="la">{mall_nav(evs, evh)}{tiles(tuple(CAT_META), True)}</div><div class="lb">' + ev_banner([g for g in evs if g["tag"] not in ptags]) + quick_nav(evs, len(dl) + sum(g["until"] == today for g in evs), calendar.timegm(time.strptime(today, "%Y-%m-%d")) + 86400 - 9 * 3600, tops[0].startswith("🏆"), evh) + "</div>" if posts else "", dis=HOME_DIS))
    idx = search_index(it, {x[1].get("url"): p["tag"] for p, st, _ in ps_ if st != "past" and p.get("tag") for x in promo_goods(p, it, tagged)})
    json.dump(idx, open(f"{out}/search.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(suggest_words(it, idx, today), open(f"{out}/suggest.json", "w"), ensure_ascii=False)  # 11/23 검색창 추천 검색어(SEARCH_JS가 처음 초점 때 받음)
    try:
        prev = json.load(open(f"{out}/changes.json"))
        prev = prev if isinstance(prev, dict) else None
    except (OSError, ValueError):
        prev = None
    ch = changes_json(posts, it, ds, dl, now_ts, prev)
    json.dump(ch, open(f"{out}/changes.json", "w"), ensure_ascii=False, separators=(",", ":"))  # 10/24 Cowork '변경 찾기'(찜·알림 탭·🔔 점) — 나중 푸시(OneSignal)도 이것으로
    write(out, "saved/", page(f"찜한 딜 | {TITLE}", SAVED + CHG_JS, "이 폰에 찜해 둔 딜", f"{BASE}saved/", cur="saved", noindex=True))
    write(out, "alarm/", page(f"알림 받기 | {TITLE}", alarm_body(ch) + CHG_JS, "새 특가를 바로 받아 보는 방법", f"{BASE}alarm/", cur="alarm", noindex=True, top=INSTALL))
    open(f"{out}/manifest.webmanifest", "w").write(json.dumps(MANIFEST, ensure_ascii=False, indent=1))  # 웹앱(10/23 진우) — 아이콘은 cards.app_icons(docs/icons, 한 번 만들어 커밋)
    open(f"{out}/sw.js", "w").write(SW_JS % hashlib.md5(open(f"{out}/index.html", "rb").read() + open(f"{out}/manifest.webmanifest", "rb").read()).hexdigest()[:10])  # 홈·manifest(아이콘 주소)가 바뀐 배포마다 캐시 이름 바뀜(같으면 그대로 — 실행마다 커밋 X)
    hist = sorted(((i, p) for i, p in enumerate(posts) if not p["text"].startswith("📋") and i not in gone), key=lambda x: (x[1]["t"][:10], bool(shop_of(x[1])), x[1]["t"]), reverse=True)  # 날짜 최신 -> 그날 3사 먼저 -> 최신
    n = max(1, -(-len(hist) // PER))
    for k in range(1, n + 1):
        part, u = hist[(k - 1) * PER:k * PER], f"{BASE}all.html" if k == 1 else f"{BASE}all/{k}/"
        grp = {}
        for i, p in part:
            grp.setdefault(p["t"][:10], []).append((i, p))
        nav = '<nav class="pg" aria-label="쪽">' + (f'<a class="btn2" href="{BASE}all.html" rel="prev">← 처음</a>' if k == 2 else f'<a class="btn2" href="{BASE}all/{k - 1}/" rel="prev">← 이전 20개</a>' if k > 2 else "") \
            + (f'<a class="btn2" href="{BASE}all/{k + 1}/" rel="next">다음 20개 보기 →</a>' if k < n else "") + "</nav>"
        body = (f'<h1 class="h">지난 딜 전체{f" · {k}쪽" if k > 1 else ""}</h1><div class="t">핫딜픽에 올라온 딜 {len(hist)}개 · 최신 순</div>' + (f'<p class="t">{TOSS_LINE}</p>' if any(shop_of(p) == "toss" for _, p in part) else "")
                + "".join(f'<section class="sec day" id="d{m}" aria-labelledby="d{m}h"><h2 id="d{m}h">{int(d[5:7])}월 {int(d[8:])}일 딜</h2><div class="cards">{"".join(card(i, p, st(i, p)) for i, p in g)}</div></section>'
                          for m, (d, g) in enumerate(grp.items())) + nav)
        write(out, u[len(BASE):], page(f"지난 딜 전체{f' {k}쪽' if k > 1 else ''} | {TITLE}", body, f"핫딜픽에 올라온 딜 전체{f' · {k}쪽' if k > 1 else ''}", u))
    if os.path.isdir(f"{out}/all"):
        for d in os.listdir(f"{out}/all"):  # 줄어든 뒤쪽 옛 쪽 지움
            if d.isdigit() and int(d) > n:
                shutil.rmtree(f"{out}/all/{d}")
    steady_page(out)  # 지난 딜 전체·꾸준템 쪽 = 사이트맵 X(TT-2 ① — 칸 쪽 c/steady/가 같은 목록)
    alt = "a" if LINK_STYLE == "b" else "b"  # /link/ = LINK_STYLE('ab' = A·B 반반) · 다른 시안 미리보기 = /link/<글자>/(noindex — 사이트맵 X)
    write(out, "link/", link_page(LINK_STYLE, posts, it, out, today=today))
    write(out, f"link/{alt}/", link_page(alt, posts, it, out, alt=True, today=today))
    for d in {"a", "b"} - {alt}:  # 시안을 바꾸면 옛 미리보기 쪽 지움
        if os.path.isdir(f"{out}/link/{d}"):
            shutil.rmtree(f"{out}/link/{d}")
    write(out, "price/", page(f"가격 내려간 상품 | {TITLE}", f'<p class="t">가격 추적 쪽은 닫았어요.</p><a class="btn2" href="{c_url("drop")}">📉 가격 내려간 상품 보기 →</a>', "", f"{BASE}price/", noindex=True, head=f'<meta http-equiv="refresh" content="0;url={c_url("drop")}">'))  # 10/30 진우 '가격은 빼고': 옛 /price/ = /c/drop/으로(noindex · 사이트맵 X)
    urls += guide_pages(out, today)  # 11/2 /guide/ 비교 가이드(색인 O · lastmod = 고친 날·가격 바뀐 날)
    if SEO_V2:  # 11/16 점검용 1줄
        print(f"seo v2 주제 {len(tps)} · 가이드 링크 {len(GT_LINK['g2t'])} · 상품 링크 {seo_k}")
    urls += series_pages(posts, out, today, [x for x in ls["toss"][2] if not x[1].get("tid")] if "toss" in ls else ())  # 10/31 진우 '시리즈로 — 찾기 좋게'(/series/ · 색인 O)
    urls += en_pages(out, today)  # 10/30 /privacy·/en(영어 — 인덱스 O · hreflang)
    short_pages(out, {**{k: v[0] for k, v in ls.items()}, "women": "여성용품 → 생필품"})  # 11/1 짧은 주소(/<칸> → /c/<칸>/ — 사이트맵 X)
    site_status(out, posts, it, urls, now_ts)  # D 10:00 사이트 점검(Cowork git 계산 대신) — docs/status.json
    urls = [x for x in dict((u, (u, d)) for u, d in urls).values() if not noindex_file(out, x[0])]  # 11/7: 사이트맵에 noindex 쪽 0 · 같은 주소 1번
    print("sitemap", len(urls), "· p", sum(u.startswith(f"{BASE}p/") for u, _ in urls), "· noindex", pn[1])
    print("index todo 오늘 {}/{} · 줄 {}".format(*(lambda r: (r[0], INDEX_TODO_N, r[1]))(index_todo(out, urls, today))))  # 11/7 구글 색인 요청 목록(앞 사이트맵과 비교 — sitemap.xml 쓰기 전)
    open(f"{out}/sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                           + "".join(f"<url><loc>{u}</loc>{d and f'<lastmod>{d}</lastmod>'}</url>" for u, d in urls) + "</urlset>")
    open(f"{out}/robots.txt", "w").write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")  # 검색 로봇에게 사이트맵 위치(10/9) — '*' = 네이버 Yeti도 허용
    open(f"{out}/{INDEXNOW_KEY}.txt", "w").write(INDEXNOW_KEY)  # UU: IndexNow 키 파일(사이트 루트 — 보낼 때 keyLocation)
    md = f"{int(today[5:7])}/{int(today[8:10])}"
    nm = lambda p: parse(title_of(p["text"]))[1]
    unit1 = lambda xs: next((f"{u[0].split('당')[0]}당 값 1위 {nm(p)} {re.sub(r'원꼴$', '원', u[0].split(' ')[-1])}" for p in xs if shop_of(p) != "toss" and (u := unit_pair(p))), "")
    rss = [(f"오늘의 픽 {int(day[5:7])}월 {int(day[8:10])}일 — " + " · ".join(nm(p) for _, p, _ in ps if shop_of(p) != "toss"), f"{BASE}today/{day}/", [f"핫딜픽이 고른 오늘의 특가 {len(ps)}개"] + [f"{n}. {nm(p)}" for n, (_, p, _) in enumerate(ps, 1) if shop_of(p) != "toss"] + [f"{int(day[5:7])}/{int(day[8:10])} 확인"],
            f"{day} {PICK_HOUR:02d}:00", "", [p for _, p, _ in ps])] if ps and day else []  # 10/24 N1: 오늘의 픽 날짜 쪽 = RSS 첫 글(매일 새 글)
    rss += [(f"{CAT_META[k][1]} 특가 모음 ({md})", c_url(CAT_META[k][0]), [f"{CAT_META[k][1]} 특가 {len(ls[CAT_META[k][0]][2])}개 모음", " · ".join([nm(p) for _, p, _ in ls[CAT_META[k][0]][2][:PER] if shop_of(p) != "toss"][:3]), unit1([p for _, p, _ in ls[CAT_META[k][0]][2][:PER]]), f"{md} 업데이트"],
             f"{today} 00:00", f"c-{CAT_META[k][0]}-{today}", [p for _, p, _ in ls[CAT_META[k][0]][2][:PER]]) for k in TILES if ls[CAT_META[k][0]][2]]  # 10/24 N1: 타일 8칸 1쪽 = 날마다 새 글(guid에 날짜)
    rss += trss + [(f"{rec[0]} {rec[1]} 가격 비교 — 가격 기록 {len(rec[2])}개", f"{BASE}c/{k}.html", [f"{rec[0]} {rec[1]} 가격 기록 {len(rec[2])}개", f"{rec[1]} 값 1위 {nm(rec[2][0][3])} {rec[2][0][1].split()[-1]}", f"{int((d := max(r[3]['t'][:10] for r in rec[2]))[5:7])}/{int(d[8:10])} 기록"],
                    f"{d} 00:00", f"r-{k}-{today}", [r[3] for r in rec[2]]) for k, rec in recs.items()]
    smap = {u for u, _ in urls}
    rss = [x for x in rss if x[1] in smap][:30]  # 11/7 Cowork: RSS = 색인 남기는 쪽만(오늘의 픽·칸·주제·품목 기록 — p X) · 사이트맵·noindex와 안 어긋나게(사이트맵에 있는 쪽만)
    open(f"{out}/rss.xml", "w").write(rss_xml(out, rss))
    if TOSS_API_SITE:  # 11/6 Q 켬: 사이트에 올라간 토스 API 상품 수 · 가격 확인 1일 넘어 내린 수(다른 조건은 다 맞는데 1일만 넘은 것) — 수만(가격·이름 X)
        tp = [p for p in posts if p.get("tid")]
        print("toss api site", f"사이트 {sum(1 for _, p, _ in ls.get('toss', ('', '', []))[2] if p.get('tid'))}개 · 1일 넘어 내림 {sum(not tapi_ok(p) and tapi_ok(p, calendar.timegm(time.strptime(p['t'][:16], '%Y-%m-%d %H:%M')) - 9 * 3600) for p in tp)}개")
    return len(posts)


if __name__ == "__main__":
    posts = json.load(open("posts.json")) if os.path.exists("posts.json") else []
    print("site:", build(posts), "posts")

