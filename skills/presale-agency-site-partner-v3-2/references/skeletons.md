# 섹션 스켈레톤 운영

## 구조와 목록
`VERSION`은 배포 버전이다. `assets/templates/{basic,premium}`는 페이지 셸이고 `@@S:section-id@@`를 참조한다. `assets/skeletons/*/definition.json`을 자동 탐색한다. 후보 폴더는 `assets/skeleton-candidates/`에 보관하고 검수 후 이동한다.

홈 콘텐츠는 hero, benefits, event, overview, video, location, premium, siteplan, landscape, buildings, community, units, interior, faq, reservation이다. 방문예약 페이지에는 위치 안내(directions)도 제공한다. 단지안내는 siteplan/landscape/buildings를 묶는 페이지 구성이다. 공통 헤더·폼·푸터·CTA·Lightbox는 기존 런타임과 계약 코드를 재사용한다.

v3.2에는 헤더·푸터·상세 페이지 히어로를 포함해 총 64개 유형이 등록되어 있다. `list`는 활성 유형을, `list --all`은 호환·이전 유형까지 표시한다. `manual_only: true` 유형은 명시적으로 선택한다.

| 분류 | 추가 유형 | 자동 선택 자료 |
|---|---|---|
| 헤더 | 기본형, 확장형 | 새 프로젝트는 두 레이아웃 모두 헤더 확장형 기본 |
| 히어로 | 확장형, 세로 카드형, 주야간 전환형 | 새 프로젝트는 세로 카드형 기본. 카드 숨김을 요청한 현장은 기본형. [주야간 전환형](hero-background.md#주야간-전환형)은 명시적으로 선택 |
| 혜택 | 카드형, 설명 목록형 | 혜택 수, 설명 길이 |
| 이벤트 | 기본형(혜택 카드 배치), 조건 집중형 | 보상 항목 수, 자격·제한 설명 길이 |
| 사업개요 | 사업정보 표형 | 조감도 비율 |
| 동영상 | 기본 | 주소 또는 MP4가 있으면 무음 반복 배경으로 표시 |
| 입지 | 지도 집중형, 제목·지도 병렬형 | 첫 지도 비율 |
| 프리미엄 | 균등형, 설명 병렬형, 캐러셀형, 무한 루프 캐러셀형 | 자료 수, 설명 길이 |
| 단지배치 | 전체폭형, 설명 병렬형 | 배치도 비율 |
| 조경 | 균등형, 설명 병렬형, 캐러셀형, 무한 루프 캐러셀형 | 자료 수, 설명 길이 |
| 동호수 | 동·호수 안내 기본형, 동호수표 집중형 | 동 수 |
| 커뮤니티 | 확장형, 확장 균등형, 기본 병렬형, 캐러셀형, 무한 루프 캐러셀형 | 확인된 구성 수, 자료 수, 설명 길이 |
| 평형 | 평면도 집중형, 정보 병렬형 | 주택형 수 |
| 인테리어 | 대표형, 균등형, 교차형, 캐러셀형, 무한 루프 캐러셀형 | 자료 수, 비율, 설명 길이, 중요도 |
| FAQ | 두 열형, 읽기 집중형 | 질문 수, 답변 길이 |
| 방문예약 | 기본형 | 홈과 전용 페이지에서 공유 |
| 방문 위치 안내 | 기본형 | 방문예약 페이지에서 사용 |

새 유형은 PC 확장형에서 배치를 달리하며, 모바일과 모바일 고정형에서는 기존 세로 배치를 사용한다. 원본 문구·자료 순서·유의사항·폼·탭·동 선택·확대보기 마커를 유지한다. 프리미엄·조경·커뮤니티의 기존 입력과 section_galleries 입력 모두 지원한다.


프리미엄·조경·커뮤니티·인테리어 캐러셀형은 출처가 확인된 `section_galleries` 이미지 2장 이상을 사용한다. PC와 모바일에서 한 번에 한 장을 표시한다. 이전·다음 버튼으로 이동하며 모바일에서는 좌우로 스와이프할 수도 있다. 이미지 9장부터 자동 선택에서 캐러셀형에 추천 점수가 붙는다.

무한 루프 캐러셀형(`*-carousel-loop`)은 이미지 3장 이상일 때 선택할 수 있다. 초기 화면에서 첫 이미지는 가운데, 마지막 이미지는 왼쪽, 다음 이미지는 오른쪽에 표시한다. PC·모바일 모두 버튼으로 양방향 순환하며 모바일에서는 스와이프도 지원한다. 확대가 연결된 유형에서는 좌우 이미지를 클릭하면 해당 이미지가 가운데로 이동한다. 세 이미지의 세로 중심을 맞추고 가운데 이미지 아래 텍스트를 가운데 정렬한다.

인테리어는 사진을 눌러 표시 중인 사진을 확대한다. 프리미엄 유형 전체는 사진을 정적으로 표시한다. 두 섹션의 ‘전체 원본 보기’ 버튼은 생략한다. 모바일 갤러리 제목은 20px, 설명은 16px이다. PC 확장형의 두 캐러셀은 기존 제목 크기를 사용하고 설명에는 16px과 설명 색상 `#606060`을 적용한다.

평형 설명과 도움말은 PC와 모바일에서 같은 줄에 이어 표시한다. 문구가 영역보다 길면 설명 줄에서 가로로 스크롤한다.

```sh
python scripts/skeletons.py list
python scripts/skeletons.py list --all
python scripts/skeletons.py check --project /path/project.json
```

기본 텍스트는 검정과 회색 계열을 사용한다. 제목은 `#222`, 본문은 `#383838`, 라벨은 `#454545`, 설명과 안내 문구는 `#606060`이다. 이미지나 어두운 배경에 겹치는 글자는 대비에 맞춰 밝은 중립색을 사용한다. 실제 사이트 제작 시 현장 브랜드와 콘텐츠 위계에 맞춰 강조할 텍스트를 정한다. 편집 화면에서 개별 저장한 색상은 기본값보다 우선한다.

섹션 하단의 안내 문구는 한 개의 `<p>`에 모으고 각 문구 사이는 `<br>`로 나눈다. 여러 이벤트를 표시할 때는 각 이벤트의 조건을 해당 이벤트 안에서 줄바꿈한다.

히어로 기본형과 확장형의 모바일 섹션 및 배경 이미지 표시 영역은 3:5로 맞춘다. 히어로 기본형에서는 장점 카드를 표시하지 않는다. 히어로 확장형은 PC에서 장점 카드와 회전 문구를 하단 좌우에 배치한다. 모바일에서는 장점 카드를 하단 중앙에 표시한다. 회전 문구는 현장 영문명(`identity.english_name`)을 대문자로 표시한다.

## 선택과 재선택
자료·출처 입력을 먼저 완료한다. 새 프로젝트 초기 자동 선택:
```sh
python scripts/skeletons.py plan --project /path/project.json
```
기존 프로젝트는 기존 배치를 보존하여 기록한다:
```sh
python scripts/skeletons.py plan --project /path/project.json --mode legacy
```
명시적 선택 및 페이지별 선택:
```sh
python scripts/skeletons.py plan --project /path/project.json --set interior=interior-feature --reason "대표 사진 강조"
python scripts/skeletons.py plan --project /path/project.json --set interior@units.html=interior-alternating --reason "상세 페이지 공간별 설명"
python scripts/skeletons.py plan --project /path/project.json --reselect interior
```
페이지별 지정이 공통 지정보다 우선한다. 재선택은 지정한 공통 분류만 해제하며 페이지별 수동 지정은 보존한다. 일반 plan과 build는 기록된 선택을 변경하지 않는다. 기록이 없는 기존 입력은 `*-default`로 연결한다. 호환 버전은 이전 `skill_version`과 유형 선택을 그대로 사용한다. 지원 범위 밖의 버전은 이전 ZIP으로 재현하거나 백업 후 버전 변경을 검토한다.

헤더와 히어로는 화면 레이아웃과 카드 노출 의도에 따라 추천한다. 자료 중심 분류는 정의 파일의 recommendations 점수를 적용한다. metric은 count, first_ratio, longest_description, first_importance 중 하나이며 min/max 범위 안이면 score를 합산한다. 동점은 ID 역순으로 결정한다. 사진 비율은 파일에서 측정한다. 갤러리는 items의 수와 설명을 사용하고, 기존 입력은 해당 분류의 템플릿 슬롯·평형·동·FAQ·이벤트 자료를 측정한다. 자료가 없는 생략 섹션과 비활성 이벤트는 기본형으로 기록하며 렌더링하지 않는다.

active 상태, 필수 조건, 레이아웃, 해당 상품의 실제 생성 페이지와 섹션 매핑을 모두 만족하는 유형만 후보이다. 페이지별 수동 선택은 공통 자동 선택보다 우선한다. 이벤트 기본형은 기존 혜택 카드형의 ID인 `event-cards`를 사용한다. 예전에 `event-default`를 명시적으로 저장한 프로젝트는 기존 배치로 재현한다. 새 분류별 유형은 폴더의 recommendations를 작성하면 생성기 수정 없이 추천에 참여한다. 새로운 입력 구조나 인터랙션이 필요한 경우 계약·생성기를 함께 확장해야 한다. 선택 이유에 실제 측정값과 점수를 기록한다.

2.5.0 프로젝트는 원본 ZIP·JSON을 보관한 뒤 작업 사본의 skill_version을 2.6.0으로 명시적으로 변경한다. 기존 section_skeletons를 유지하면 같은 ID를 사용한다. 새 추천을 적용할 분류만 --reselect로 지정한다. 버전만 변경했다고 기존 선택을 자동 교체하지 않는다.

## 입력과 조건
기존 section_galleries 구조를 유지한다. 사진별 title/description/stat/importance를 추가 지원한다. 기존 asset/kind/caption/alt/purpose/selection_reason/required_notices와 출처 검증은 그대로이다. 선택 텍스트가 없으면 해당 요소를 렌더링하지 않는다. 섹션 원래 설명이 새 입력에 포함되지 않으면 보존용 블록에 남긴다. 자동 요약하거나 없애지 않는다.

조경과 커뮤니티 카드는 사진 아래에 제목과 설명을 배치한다. 별도 제목이 없는 카드는 기존 `caption`을 제목 자리에 표시한다. 조경에서 제목과 다른 보조 캡션은 보존한다. 커뮤니티는 별도 제목이 있으면 카드 하단의 캡션을 숨긴다. 이미지 대체 텍스트와 섹션 하단 유의사항은 해당 입력을 사용한다. 커뮤니티 기본형의 한 장 소개와 탭 메뉴형의 제목은 각 유형의 섹션 제목과 탭에 표시한다.

인테리어 신규 유형은 section_galleries.s-interior 입력을 사용한다. 기존 interior_gallery는 interior-default로 계속 생성하며 신규 유형 사용 시 출처와 유의 문구를 확인하여 section_galleries로 명시적으로 옮긴다. 자동 변환으로 출처를 추정하지 않는다.

- feature: 1~30장, PC 첫 사진 전체 폭·나머지 2열. 첫 사진 중요도3/가로비율1.8 이상을 추천 근거로 사용한다.
- grid: 1~30장, PC 1장1열·2장2열·3장 이상3열. 짧은 설명에 적합하다.
- alternating: 2~30장, PC 사진과 설명 2열·짝수 항목 좌우 전환. 사진 순서는 유지한다. 100자 이상 설명에 추천 점수를 준다.
- 세 유형 모두 모바일 및 모바일 고정형에서는 1열이다. 제목·설명 없는 사진은 캡션을 사용하고 빈 설명을 만들어 넣지 않는다.
- 이미지 비율·설명 분량은 권장 조건이며 자르거나 삭제하는 근거로 사용하지 않는다. 최소·최대 개수, required 입력, 지원 레이아웃·페이지는 필수 조건이다.

## 동영상

베이직·프리미엄 홈의 사업개요 다음에 표시한다. 프로젝트 JSON의 `home_video`에 `sources`에 등록된 `source`, 선택 `title`, 그리고 `url` 또는 `path` 하나를 지정한다.

```json
"home_video": {
  "path": "media/property-intro.mp4",
  "source": "official-video",
  "title": "단지 소개 영상"
}
```

- `url`은 임베드가 허용된 YouTube·Vimeo HTTPS 영상 주소를 사용한다. Vimeo 영상의 화면 채움에는 `aspect`를 `16:9`, `4:3`, `1:1`, `9:16`, `21:9` 중 하나로 지정할 수 있다.
- `path`는 프로젝트 폴더 내 20MB 이하 MP4 파일이며 생성본에 포함된다. 브라우저 호환성을 위해 H.264 영상과 AAC 오디오를 권장한다.
- `video-default`는 섹션 배경으로 무음 자동·반복 재생한다. 클릭·터치·키보드 조작, 확대 창, 자체 플레이어 UI는 제공하지 않는다.
- YouTube는 플레이어 면적의 절반보다 많이 화면에 보이면 자동재생을 시작한다. YouTube 자체 표시는 제공사 설정을 따른다. Vimeo는 영상 계정의 배경 임베드 지원과 브라우저의 자동재생 설정이 적용된다.
- 예전에 저장한 `video-background` 선택은 재현할 수 있다. 라이브러리와 신규 선택에서는 제외한다.
- 리드요 업로드용 생성본에서는 YouTube와 MP4를 사용한다. Vimeo 주소는 라이브러리와 로컬 시안에서 사용하며 외부 재생은 영상별 임베드 권한을 따른다.

## 섹션과 유형 코드

섹션 코드는 분류 ID의 대문자 표기를 쓴다. 유형 코드는 `HERO-TYPE-1`처럼 섹션 코드 뒤에 `-TYPE-`과 번호를 붙인다. 번호는 각 `definition.json`의 `code`에서 관리한다. 새 후보는 같은 섹션의 마지막 번호 다음부터 지정한다. 편집기 카드와 `skeletons.py list`에서 코드를 확인할 수 있다.

```sh
python scripts/skeletons.py plan --project /path/project.json --set HERO=HERO-TYPE-1 --reason "기본 히어로 적용"
```

## 새 유형 추가 최소 예제
기존 입력을 쓰는 4열 갤러리를 추가하는 예제이다. 실제 사용할 ID로 수정하고 검수한다.
```sh
python scripts/add_skeleton.py --from interior-grid --id interior-four-column --name "인테리어 4열"
```
복사된 style.css에서 3을 4로 바꾸고 definition.json의 behavior와 recommendations를 실제 배치에 맞춘다. 샘플도 함께 갱신한다. 미검수 유형은 candidates 폴더에서 작업한다. 후보는 생성에 사용되지 않는다. 후보 검수 시 별도 개발 사본의 skeletons 폴더에 옮겨 검증한다.

각 폴더에는 definition.json, template.html, style.css, sample.json이 있다. 공통 섹션의 프리미엄 상세는 선택된 유형의 홈 템플릿을 재사용한다. 상세 전용 섹션과 갤러리 없이 작성된 구형 커뮤니티 프로젝트는 전용 HTML을 사용한다. gallery.html/event template도 허용한다. templates는 product/page/section ID를 실제 파일에 대응한다. 새 gallery 유형은 gallery_template을 지정하고 샌드박스 Jinja를 사용한다. title/description/items가 제공되며 텍스트는 자동 escape된다. 이미지 자리는 @@A:asset@@를 유지한다. HTML에 임의 스크립트를 추가하지 않는다.

inputs.required/optional은 입력 경로를 사용한다. items[].asset처럼 배열 각 항목 필드를 검사할 수 있다. conditions는 min_images/max_images/requires_gallery를 지원한다. 조건에 새 이름을 넣으면 오류다. behavior/adjustable/on_mismatch는 설명 정보이고 실행 조건은 conditions와 recommendations에 둔다. 샘플은 전체 프로젝트가 아니라 해당 fixture 위에 적용할 overlay이다. 실제 현장 데이터를 샘플로 덮어쓰지 않는다.

전용 CSS의 모든 선택자를 __SCOPE__로 시작한다. @media/@supports만 허용하며 외부 CSS URL은 금지한다. 런타임에서 고유 섹션 범위로 치환된다. variant 데스크톱 규칙은 화면 폭뿐 아니라 desktop-expanded 레이아웃도 제한한다. 공통 갤러리 열 배치는 gallery-layout.css 한곳에서 관리한다. 기본 섹션의 기존 스타일은 호환성을 위해 기존 런타임 CSS에서 재사용하며, 새 전용 규칙은 각 skeleton/style.css에 둔다. 공통 폰트 스택·본문 폭·섹션 여백·글자 크기는 design-system.css에서 관리한다. 현장 색상 입력은 project.json의 brand가 원본이며 생성된 project-tokens.css가 적용한다. 레거시 CSS의 동일 폰트 스택과 공통 본문 폭·섹션 여백은 이 토큰을 참조한다.

## 수정·폐기·릴리스
같은 분류의 스타일을 재사용할 때 `base_style`로 기본 유형을 지정할 수 있다. 기본 유형의 원본 CSS와 새 유형의 CSS를 순서대로 결합해 새 유형의 범위에 적용한다. 각 유형의 편집 파일과 이력은 별도다.

호환 오류 수정은 ID를 유지하고 버전을 올린다. 구조나 필수 입력을 바꾸면 새 ID로 추가한다. status=deprecated는 신규 자동 추천/list에서 제외하지만 기록된 프로젝트는 생성할 수 있다. compatibility도 기존 재현에 사용한다. 완전히 삭제하기 전 이전 배포본을 보관한다.

1. 원본 ZIP과 프로젝트/자료를 보존하고 별도 개발 경로에서 변경한다.
2. VERSION, SKILL.md, agents/openai.yaml, 모든 definition.version과 릴리스 문서를 같은 버전으로 갱신한다.
3. `python scripts/release_lock.py --version 2.6.0`으로 개발 배포 잠금을 생성한다. 일반 사이트 제작에서 잠금 우회를 위해 사용하지 않는다.
4. self_test.py와 모든 test_*.py를 실행한다. 브라우저 관련 테스트는 해당 실행 환경을 갖춘 경우 실행하고 별도 보고한다.
5. PC/모바일 개별 섹션과 전체 사이트, 폼·Lightbox·탭·평형·동 선택을 실제 브라우저로 확인한다. 화면 검수 불가 시 미검수 배포 후보임을 명시한다.
6. 변경 내용·검사 결과·제한을 기록하고 ZIP을 새 버전 이름으로 배포한다. 소스 수정 후에는 잠금과 검사 결과를 다시 갱신한다.

버전 기록만으로 재현되지 않는다. 배포 ZIP과 project.json 및 원본 미디어를 함께 보존한다. 스켈레톤 수정은 이미 납품한 정적 사이트를 자동 변경하지 않는다.

브라우저 자동 검사를 실행하려면 별도 검수 환경에 Playwright와 Chromium을 설치하고 `python scripts/test_skeletons_browser.py --out /path/browser-evidence`를 실행한다. 이 검사는 열 수·가로 넘침과 캡처를 확인한다. 캡처를 직접 검토하고 기존 `test_mobile_header_browser.py` 및 상호작용 수동 검수를 함께 수행한다.


### 커뮤니티 PC 1440

기본형은 PC와 모바일에서 이미지가 한 장일 때 섹션명 라벨, 제목, 설명, 대표 이미지 순서로 가운데 배치한다. 대표 이미지는 최대 960px이며 원본 비율을 유지한다. 기본 병렬형은 이미지와 설명을 나란히 보여 준다. 두 유형의 ID는 각각 `community-default`, `community-alternating`이다.

두 구성 이상이면 `presentation.community_groups`에 구성명(`label`)과 소속 이미지 순번(`items`, 0부터 시작)을 입력한다. 제목·설명은 구성의 `title`·`description` 또는 소속 갤러리 항목의 필드에 적는다. 확장형(`community-expanded`)은 구성별로 위아래에 배치한다. 탭 메뉴형(`community-grid`)은 PC와 모바일에서 구성명을 같은 너비의 가로 탭으로 배치하고 선택한 구성만 보여 준다. 자동 선택은 명시된 구성이 2개이고 이미지 설명이 짧으면 탭 메뉴형, 구성 수가 더 많거나 이미지 설명이 길면 확장형을 우선한다. 기존에 저장된 유형 선택은 유지한다.

커뮤니티 탭 메뉴형은 구성에 지정한 시설명을 탭에 표시한다. 구성이 없으면 갤러리의 제목과 캡션을 사용하며 같은 시설명의 이미지는 함께 배치한다. 선택한 탭에 시설 설명과 대표 이미지의 확대 보기 버튼을 표시한다. 시설 설명 자료가 없으면 이미지 확인 안내를 표시한다.

## 상세 페이지 히어로

프리미엄의 상세 7페이지와 두 상품의 방문예약 상단에는 `s-page-hero`를 사용한다. 기존 프로젝트와 미지정 페이지는 제목 배너형을 유지한다. 페이지별 유형 지정 예시는 `section_skeletons["page-hero@complex.html"] = {"id":"page-hero-image","reason":"단지 대표 이미지 사용"}`이다.

실제 사이트에서는 `page_heroes["complex.html"]`에 `desktop_asset`과 `mobile_asset`을 현장 `assets` ID로 지정한다. 배경 이미지형은 적어도 한 개의 이미지가 필요하며, 한 화면용 이미지만 지정하면 두 화면에서 사용한다. 제목·영문 라벨·설명은 각각 `title`, `label`, `description`으로 필요할 때 지정한다.

라이브러리의 공통 홈, 프리미엄 상세, 방문예약을 선택한다. 상세 페이지 설정은 `assets/page-hero-presets/<페이지>/editor.json`에 저장하며 섹션 및 전체 페이지 샘플에서 사용한다. PC와 모바일 샘플은 별도로 저장된다. 상세 미리보기에서는 공통 홈과 겹치는 본문에 최신 공통 스켈레톤과 저장된 샘플·스타일을 사용한다. 광역 교통계획, 스마트홈, 타입별 세대수 등 상세 전용 섹션은 해당 페이지에서 생성한 배치를 유지한다.


## 2.6.6 공통 영역

헤더 기본형(`header-default`)과 푸터 기본형(`footer-default`)을 같은 선택·편집·저장 경로로 제공한다. 현재 총 등록 유형은 54개다. 전 페이지의 실제 생성 결과에서 `header#site-header`와 `footer#site-footer`를 편집 대상으로 사용한다. PC 확장형 1001px 이상에서 메뉴 버튼은 숨기며, 1000px 이하와 모바일 고정형에서 메뉴·중앙 로고·방문예약을 유지한다.

## 2.6.7 헤더 확장형

header-expanded를 명시 선택한다. PC는 좌우 30px, 로고와 대표번호·예약 사이의 가운데 내비게이션. 모바일은 기본형과 동일하다. 전체 55개 등록 유형.
