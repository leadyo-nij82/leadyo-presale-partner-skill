# 사용자 제공 리드요 업로드 규격

2026-10-30 제공. 아래는 업로드 대상 결과물의 규격이며 문서 내 예시가 실제 고객의 질문·동의문 요청을 뜻하지 않는다.

[파일 구조]
- ZIP 최상위에 index.html을 넣어. 서브페이지는 같은 폴더의 다른 .html 파일로 만들어.
- 순수 HTML·CSS·바닐라 JavaScript로 완성해. React·Next.js·서버 API·데이터베이스·빌드 서버가 있어야 실행되는 결과물을 내보내지 마.
- CSS·JS·이미지·폰트는 상대 경로로 참조하고 파일을 함께 넣어. 예: css/style.css, js/main.js, images/hero.jpg, fonts/body.woff2.
- CSS 안의 url()은 HTML이 아니라 CSS 파일의 위치를 기준으로 경로를 작성해. JS는 HTML 요소가 준비된 뒤 실행되도록 해.
- 기본 허용 확장자: .html .css .js .png .jpg .jpeg .webp .svg .gif .woff2.
- 영상·PDF를 제외한 ZIP은 30MB 이하, 파일 200개 이하. 일반 자산은 개별 파일 10MB 이하, 압축을 풀었을 때 합계 50MB 이하로 맞춰.
- 영상(mp4·webm)·PDF는 ZIP에 함께 넣고 상대 경로로 참조할 수 있어. 영상은 파일당 20MB 이하, PDF는 파일당 30MB 이하, 영상·PDF 합계는 200MB 이하. 영상은 1080p 이하를 권장하고 MP4는 H.264로 내보내.
- PDF는 <a href="docs/brochure.pdf" target="_blank" rel="noopener">자료 보기</a>처럼 링크로 열어. <embed>·<object>는 쓰지 마.
- node_modules, 개발 설정, 소스맵, README, 검토 메모는 업로드 ZIP에 넣지 마. 안내와 확인 사항은 채팅으로 제공해.

[상담 신청]
- 상담 신청 위치마다 아래 마커를 넣어(보통 index.html에 1개 이상). 고객이 상담 폼을 원하지 않는다고 명시한 경우에만 0개로 둬. 마커 안에는 아래 「폼 내용 바꾸기」의 질문 마커 외에는 아무것도 넣지 마.

  <div data-leadyo-form></div>

- 주변 section에는 id="consultation"처럼 자체 ID를 붙이고 상담 링크는 #consultation으로 연결해. 서브페이지에서 메인 폼으로 이동할 때는 index.html#consultation을 사용해.
- 서브페이지에도 상담 신청 위치마다 폼 마커를 넣을 수 있어(0개 이상). 폼이 있는 서브페이지는 최대 10장까지 가능해.
- 상담 입력란·동의 체크박스·제출 버튼·<form>은 직접 만들지 마. 리드요가 게시할 때 실제 폼을 넣어 줘. 메뉴·탭·확대 보기용 일반 button은 사용할 수 있어.
- 다른 문의 폼·뉴스레터 폼·Turnstile·reCAPTCHA·폼 제출 API를 만들지 마.
- 폼 마커가 들어가는 영역은 충분한 너비를 갖고 내용에 따라 높이가 늘어나게 해. 고정 높이·overflow: hidden·상시 숨김·접힌 탭 안에 가두지 마.
- .lt-로 시작하는 클래스, #lt-form, [hidden]을 전역으로 덮어쓰지 마 — 폼 모양은 아래 「폼 모양 맞추기」 방식으로만 바꿔. 자체 스타일은 자체 클래스에 적용해.
- 우클릭·복사·드래그 방지처럼 페이지 전체에 걸리는 기능을 넣을 때는 input·textarea·select를 제외해. body 전체에 user-select: none을 걸거나 키 입력·복사·선택 이벤트를 통째로 막지 마 — 리드요가 넣는 폼의 입력이 막힌다.
- 로컬에서는 빈 폼 자리가 정상이다. 확인용 가짜 폼이나 성공 알림을 ZIP에 넣지 말고, 실제 접수 동작은 리드요 미리보기에서 확인해야 한다고 납품 메시지에 알려 줘.

폼 내용 바꾸기(선택)
- 기본 폼은 이름·전화번호와 관리자 화면에서 켠 항목이야. 고객이 현장별 질문이나 폼 제목·버튼 문구를 원할 때만 아래처럼 폼 마커에 속성과 질문 마커를 넣어.

  <div data-leadyo-form data-title="관심 고객 등록" data-button="상담 신청하기">
    <div data-leadyo-question="관심 평형" data-type="choice" data-options="59A|84A|84B" data-required></div>
    <div data-leadyo-question="나이대" data-options="30대|40대|50대 이상"></div>
    <div data-leadyo-question="문의 주제" data-type="text" data-placeholder="예: 중도금 대출"></div>
    <div data-leadyo-question="접수 위치" data-type="hidden" data-value="메인 하단"></div>
  </div>

- data-title는 폼 제목(30자 이하), data-button은 제출 버튼 문구(12자 이하)야. 필요 없으면 빼.
- 질문 유형: data-type을 빼면 드롭다운, choice는 버튼 묶음(선택지 5개까지), text는 한 줄 글(50자, data-placeholder), hidden은 화면에 안 보이는 고정 답(data-value 30자 이하 — 접수 위치 표시용).
- 질문 마커는 폼 마커 바로 안쪽에 빈 요소로만 넣어. 폼 자리당 5개까지, 질문 이름 20자 이하, 선택지는 data-options에 |로 구분해 2~20개(각 30자 이하). 다른 태그·글·래퍼는 넣지 마.
- data-required를 붙이면 필수 질문이 돼. 답하지 않은 선택 질문은 빠져.
- 답은 「문의 내용」 맨 앞에 (질문: 답, 질문: 답) 형태로 붙어 알림과 리드 목록에 보여. 알림톡은 200자에서 잘리니 질문 이름과 선택지는 짧게 써.
- 동의문을 직접 정하려면 body 아무 곳에 아래 템플릿을 두고 평문만 넣어(HTML 태그 금지, 줄바꿈 유지). 템플릿이 없거나 비어 있으면 관리자 화면에 적힌 전문을 써. index.html에 두면 서브페이지에도 적용돼. 종류마다 한 페이지에 하나만 둬(여러 개면 첫 번째만 쓰여). 주석 안에 둔 템플릿은 무시돼.

  <template data-leadyo-privacy-text>개인정보 수집·이용 동의 전문</template>
  <template data-leadyo-third-party-text>개인정보 제3자 제공 동의 전문</template>

폼 모양 맞추기(선택)
- 리드요 폼 CSS는 !important를 쓰지 않아. 폼 마커를 감싼 자체 섹션 id로 범위를 좁혀서 덮어써.

  #consultation .lt-form{background:transparent;padding:0}
  #consultation .lt-form__title{font-size:24px;color:#1f2937}
  #consultation .lt-field__label{font-size:14px;color:#374151}
  #consultation .lt-input{border-radius:4px;border-color:#cbd5e1}
  #consultation .lt-choice__opt{border-radius:4px}
  #consultation .lt-form{--cta:#1f4e79;--cta-fg:#fff}

- 바꿀 수 있는 클래스: .lt-form(폼 상자), .lt-form__title(제목), .lt-field__label(항목 이름), .lt-input(입력칸·드롭다운), .lt-question·.lt-choice__opts·.lt-choice__opt(추가 질문·버튼형 선택지).
- 제출 버튼과 포커스·선택 표시 색은 .lt-btn을 건드리지 말고 위 마지막 줄처럼 --cta(배경)·--cta-fg(글자) 변수로 바꿔.
- .lt-btn, .lt-privacy, .lt-success, .lt-popup, .lt-form__consent, [hidden]은 CSS 파일 어디에도 쓰지 마. 주석 안에 적어도 업로드 검사에 걸려.
- input·label·button·select·textarea·form 같은 태그 셀렉터에 전역 스타일을 걸지 마. 꼭 필요하면 .site-content label:not(.lt-form-host *)처럼 자체 클래스로 좁히고 리드요 폼 안은 빼.
- 폼 마커를 감싼 자체 래퍼에는 max-width와 여백만 줘. 글자색·정렬·grid/flex 배치는 폼 안까지 번지니 위 클래스로 직접 지정해.

[전화·사업자 정보]
- 대표 전화번호는 실제 번호 대신 HTML에 {{PHONE}}과 {{PHONE_TEL}}을 넣어. 예: <a href="tel:{{PHONE_TEL}}">전화 문의 {{PHONE}}</a>.
- 전화·사업자 토큰은 HTML 안에 직접 두고 외부 JS·CSS에서 만들지 마. 리드요가 HTML을 처리할 때 실제 값으로 바꿔.
- 사업자 정보는 빈 영역만 만들면 자동으로 채워지지 않아. 푸터에 다음과 같이 항목별 토큰과 줄 마커를 넣어. 이메일 토큰은 mailto:가 아닌 텍스트로 사용해.

  <p data-leadyo-biz-line>상호: {{BIZ_NAME}}</p>
  <p data-leadyo-biz-line>대표자: {{BIZ_CEO}}</p>
  <p data-leadyo-biz-line>사업자등록번호: {{BIZ_REG_NO}}</p>
  <p data-leadyo-biz-line>이메일: {{BIZ_EMAIL}}</p>
  <p data-leadyo-biz-line>소재지: {{BIZ_ADDRESS}}</p>

- data-leadyo-biz-line은 해당 사업자 줄에만 붙여. 폼이나 페이지 전체를 감싸지 마. 값이 없으면 그 줄이 사라질 수 있어.

[외부 주소·문서 기본]
- 기본으로 허용된 외부 스타일 호스트는 fonts.googleapis.com, 폰트 호스트는 fonts.gstatic.com이야. 그 밖의 외부 스크립트·스타일·폰트는 별도의 허용 목록을 제공받은 경우에만 사용해.
  - 추가 허용 스크립트: googleads.g.doubleclick.net
- 폰트는 허용된 Google Fonts 또는 동봉한 woff2를 사용해. 외부 CDN, Tailwind 런타임, Font Awesome 등을 당연히 사용할 수 있다고 가정하지 마.
- 유튜브는 youtube-nocookie.com 임베드만 사용해. 지도나 다른 사이트의 iframe을 넣지 마.
- 각 HTML 문서에 doctype, html lang="ko", head, body, UTF-8 charset, viewport, 내용에 맞는 title과 description을 넣어. 알려지지 않은 게시 도메인이나 canonical 주소를 지어내지 마.
- images/favicon.png에 실제 정사각형 PNG 아이콘(180px 이상)을 넣고 <link rel="icon" href="images/favicon.png">를 추가해. 로고가 없다면 현장명을 바탕으로 간결하게 만들어. 파일 확장자만 PNG인 가짜 이미지를 만들지 마.
- robots.txt, sitemap.xml, favicon.ico는 만들지 마. 이 경로는 서비스가 관리해.