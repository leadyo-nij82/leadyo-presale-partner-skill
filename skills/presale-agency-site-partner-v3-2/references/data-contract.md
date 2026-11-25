# 현장 데이터 작성

`examples/compact-property`와 `examples/second-property`에는 화면과 생성을 확인하기 위한 가상 자료가 들어 있다. 새 현장은 원본 자료를 읽어 별도로 작성한다.

## 데이터 구조

- `schema_version`: 2. 필드 누락/알 수 없는 최상위 키는 실패. 선택 키 delivery, campaign, site_chrome 및 아래 v2.4 필드를 추가 허용. campaign이 없는 이전 프로젝트도 유효.
- `project_id`: 현장 고유 ID. 이전 현장 ID를 재사용하지 않는다.
- `product`: basic/premium. Basic의 `features.splash`, `side_motion`은 모두 false.
- `identity`: name, name_lines(최대3줄), english_name, phone. name_lines를 이어 붙인 이름이 name과 같아야 한다.
- `brand`: background, on_brand, action, on_action. 6자리 HEX. 배경/글자 대비4.5 이상.
- `content`: 승인 텍스트 슬롯. `assets/slots.json`의 context로 섹션 위치를 찾는다. 슬롯값은 일반 텍스트이며 HTML을 실행하지 않는다. `{name}`, `{phone}`, `{english_name}`을 쓸 수 있다. 임의 CSS·HTML 슬롯은 없다.
- `evidence`: 모든 content 키 → sources의 ID. 반복된 같은 문구는 같은 슬롯을 사용한다. 서로 달라야 하는 의미라면 템플릿 릴리스로 슬롯을 분리한다.
- `sources`: ID → {kind, reference}. 파일·페이지·적용 시점을 reference에 기입. 실제 수치의 정확성은 사람이 원본과 대조한다. 자동 검사는 참조 유무만 증명한다.
- `assets`: 의미별 ID → {path, source, framing?}. 선택 framing은 {"fit":"cover" 또는 "full","position":[가로%,세로%]}이며 각 위치는 0~100이다. 사진 기본값은 cover/50,50. 평면도·지도 등 정보 이미지는 이 옵션과 무관하게 전체 표시를 유지한다. 작업 폴더 아래의 실제 이미지. 이미지 안에 들어 있는 이전 현장 이름도 직접 확인한다. 새 이미지는 비율·크롭을 다시 검수한다.
- `units`: id, count, specs([라벨,값]), image(assets ID), full_image(선택 전체 원본 assets ID), columns, areas, source. 1개는 탭 없음,2개 이상 탭. areas의 각 행은 행 제목+columns 수만큼의 셀.
- `blocks`: id, label, sheet, buildings. 각 동은 id, types, image, source. 1블록은 블록 탭 숨김, 다블록은 탭+동선택. types는 units에 존재해야 한다.
- `faq`: question, answer([{text,strong?,href?}]), source. 기본5개,1~10개 허용. 질문36자 이내이고 모바일 한 줄 실측도 통과해야 한다. 초기 모두 닫힘.
- `splash`: duration_ms(1~2800), image, logo, slogan, english_lines, position_desktop, position_mobile. 프리미엄만 출력된다.
- `forbidden_terms`: 이전 현장명·전화번호·블록명 등을 등록. 새 현장에서는 반드시 이전 현장 식별자를 포함하고 이미지도 점검한다.

## 교체 순서

원본 자료 사실표 → 이미지 대응 → 현장 정보 → 계약 혜택3개 → 섹션 문구 → 평형/블록/FAQ → 출처 → 금칙 잔존어 → 브라우저 검증. 계약금·이자조건은 히어로와 본문·FAQ에서 서로 일치하는지 수동 대조한다. 특정 혜택이 없으면 다른 입증된 핵심 정보로 같은 3칸을 채운다. '저렴함'은 비교 근거 없이 추가하지 않는다.

텍스트 슬롯 전체를 복사해서 현장명만 바꾼 것은 교체 완료가 아니다. 데이터 출처 연결 검사와 실제 내용 검토는 서로 다르다. v2.4 선택 섹션 자료가 없으면 layout-planning.md의 home_sections에 사유를 기록하고 생략한다. 필수 정보는 확인할 수 있는 작업을 계속하며 부족한 내용을 보고한다. 임의 사실을 채워 납품 검사를 통과시키지 않는다.

## 납품 대상

`delivery`의 필드와 기본값은 [upload-contract.md](upload-contract.md)를 따른다. 이미지 크기는 입력 데이터로 추측해서 적지 않고 생성기가 실제 파일에서 읽는다.

## 고객 문자 광고

문자 제공 시 [customer-ad.md](customer-ad.md)를 따른다. 선택 필드 campaign은 공개 문구를 자유 HTML로 추가하는 기능이 아니라 기존 슬롯과 조건을 연결하는 검증 자료다. 확인된 행사만 고정 이벤트 섹션으로 생성한다. 원문·검토 기록은 납품 ZIP에 포함하지 않는다.

## 푸터·상담사 변수

`site_chrome`에서 주소·로고·상담사·사업자 정보을 편집한다. 현장명과 대표번호는 기존 `identity`를 사용한다. [공통 푸터 규칙](site-chrome.md)을 참고한다.

## v2.4 추가 필드

layout, production, intake, selling_points, intro_facts, home_sections, interior_gallery는 [기획·레이아웃 계약](layout-planning.md)을 따른다. 활성 템플릿의 텍스트 슬롯은 필수이고 생략 섹션에서만 사용하던 슬롯은 생략 가능하다.

## v2.4.1 이미지 기획

image_review, section_galleries는 [공식 홍보 이미지 계약](promotional-images.md)을 따른다. 신규 제작은 원본 후보를 비교하고 주제에 맞는 공식 CG·이미지컷·사진을 선택한다. 고정 이미지 칸 수에 맞춘 자르기·반복 채우기는 하지 않는다.


## v2.4.4 홈 구성

[홈 섹션 디자인](home-sections.md)을 공통 기준으로 사용한다. 단지배치·조경·동호수는 단지안내로 통합하고, 커뮤니티 다음에 평형·인테리어를 연속 배치한다. 유의 문구는 항목별 저장 데이터를 보존하면서 해당 섹션 맨 아래로 모은다. `benefit_points`는 선택 배열로 `selling_points`와 같은 필드·검증을 사용하며 3개·6개·8개를 지정한다. 히어로 `selling_points` 3개는 별도로 유지한다. `test_home_design_contract.py`와 실제 PC/모바일 화면을 함께 확인한다.
