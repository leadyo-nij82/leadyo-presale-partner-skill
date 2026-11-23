# 섹션 스켈레톤 운영 — 2.6.0

## 구조와 목록
`VERSION`은 배포 버전이다. `assets/templates/{basic,premium}`는 페이지 셸이고 `@@S:section-id@@`를 참조한다. `assets/skeletons/*/definition.json`을 자동 탐색한다. 후보 폴더는 `assets/skeleton-candidates/`에 보관하고 검수 후 이동한다.

13개 분류: hero, benefits, event, overview, location, premium, siteplan, landscape, buildings, community, units, interior, faq. 단지안내는 siteplan/landscape/buildings를 묶는 페이지 구성이다. 공통 헤더·폼·푸터·CTA·Lightbox는 기존 런타임과 계약 코드를 재사용한다.

공통 홈은 50개 구현이며 상세 페이지 히어로 2개를 포함해 총 52개다. interior-default는 과거 interior_gallery 입력 호환용이며 신규 목록에서 제외된다. 히어로는 기본형과 확장형을 제공한다. 기존 프로젝트의 hero-image와 hero-split은 호환을 위해 유지한다. 기본 list는 49개, list --all은 52개를 표시한다.

| 분류 | 추가 유형 | 자동 선택 자료 |
|---|---|---|
| 히어로 | 확장형, 세로 카드형 | 기본형 |
| 혜택 | 카드형, 설명 목록형 | 혜택 수, 설명 길이 |
| 이벤트 | 기본형(혜택 카드 배치), 조건 집중형 | 보상 항목 수, 자격·제한 설명 길이 |
| 사업개요 | 사업정보 표형 | 조감도 비율 |
| 입지 | 지도 집중형, 제목·지도 병렬형 | 첫 지도 비율 |
| 프리미엄 | 균등형, 설명 병렬형, 캐러셀형, 무한 루프 캐러셀형 | 자료 수, 설명 길이 |
| 단지배치 | 전체폭형, 설명 병렬형 | 배치도 비율 |
| 조경 | 균등형, 설명 병렬형, 캐러셀형, 무한 루프 캐러셀형 | 자료 수, 설명 길이 |
| 동호수 | 동호수표 집중형, 동 선택 병렬형 | 동 수 |
| 커뮤니티 | 확장형, 확장 균등형, 기본 병렬형, 캐러셀형, 무한 루프 캐러셀형 | 확인된 구성 수, 자료 수, 설명 길이 |
| 평형 | 평면도 집중형, 정보 병렬형 | 주택형 수 |
| 인테리어 | 대표형, 균등형, 교차형, 캐러셀형, 무한 루프 캐러셀형 | 자료 수, 비율, 설명 길이, 중요도 |
| FAQ | 두 열형, 읽기 집중형 | 질문 수, 답변 길이 |

새 유형은 PC 확장형에서 배치를 달리하며, 모바일과 모바일 고정형에서는 기존 세로 배치를 사용한다. 원본 문구·자료 순서·유의사항·폼·탭·동 선택·확대보기 마커를 유지한다. 프리미엄·조경·커뮤니티의 기존 입력과 section_galleries 입력 모두 지원한다.


프리미엄·조경·커뮤니티·인테리어 캐러셀형은 출처가 확인된 `section_galleries` 이미지 2장 이상을 사용한다. PC와 모바일에서 한 번에 한 장을 표시한다. 이전·다음 버튼으로 이동하며 모바일에서는 좌우로 스와이프할 수도 있다. 이미지 9장부터 자동 선택에서 캐러셀형에 추천 점수가 붙는다.

무한 루프 캐러셀형(`*-carousel-loop`)은 이미지 3장 이상일 때 선택할 수 있다. 초기 화면에서 첫 이미지는 가운데, 마지막 이미지는 왼쪽, 다음 이미지는 오른쪽에 표시한다. PC·모바일 모두 버튼으로 양방향 순환하며 모바일에서는 스와이프도 지원한다. 좌우 이미지를 클릭하면 해당 이미지가 가운데로 이동하며, 가운데 이미지를 클릭하면 확대된다. 세 이미지의 세로 중심을 맞추고 가운데 이미지 아래 텍스트를 가운데 정렬한다.

```sh
python scripts/skeletons.py list
python scripts/skeletons.py list --all
python scripts/skeletons.py check --project /path/project.json
```

기본 텍스트는 검정과 회색 계열을 사용한다. 제목은 `#222`, 본문은 `#383838`, 라벨은 `#454545`, 설명과 안내 문구는 `#606060`이다. 이미지나 어두운 배경에 겹치는 글자는 대비에 맞춰 밝은 중립색을 사용한다. 실제 사이트 제작 시 현장 브랜드와 콘텐츠 위계에 맞춰 강조할 텍스트를 정한다. 편집 화면에서 개별 저장한 색상은 기본값보다 우선한다.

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
페이지별 지정이 공통 지정보다 우선한다. 재선택은 지정한 공통 분류만 해제하며 페이지별 수동 지정은 보존한다. 일반 plan과 build는 기록된 선택을 변경하지 않는다. 기록이 없는 기존 입력은 `*-default`로 연결한다. 다른 버전이 기록된 프로젝트는 이전 ZIP으로 재현하거나 백업 후 버전 변경을 명시적으로 검토한다.

자동 선택은 모든 분류에 정의 파일의 recommendations 점수를 적용한다. metric은 count, first_ratio, longest_description, first_importance 중 하나이며 min/max 범위 안이면 score를 합산한다. 동점은 ID 역순으로 결정한다. 사진 비율은 파일에서 측정한다. 갤러리는 items의 수와 설명을 사용하고, 기존 입력은 해당 분류의 템플릿 슬롯·평형·동·FAQ·이벤트 자료를 측정한다. 자료가 없는 생략 섹션과 비활성 이벤트는 기본형으로 기록하며 렌더링하지 않는다.

active 상태, 필수 조건, 레이아웃, 해당 상품의 실제 생성 페이지와 섹션 매핑을 모두 만족하는 유형만 후보이다. 페이지별 수동 선택은 공통 자동 선택보다 우선한다. 이벤트 기본형은 기존 혜택 카드형의 ID인 `event-cards`를 사용한다. 예전에 `event-default`를 명시적으로 저장한 프로젝트는 기존 배치로 재현한다. 새 분류별 유형은 폴더의 recommendations를 작성하면 생성기 수정 없이 추천에 참여한다. 새로운 입력 구조나 인터랙션이 필요한 경우 계약·생성기를 함께 확장해야 한다. 선택 이유에 실제 측정값과 점수를 기록한다.

2.5.0 프로젝트는 원본 ZIP·JSON을 보관한 뒤 작업 사본의 skill_version을 2.6.0으로 명시적으로 변경한다. 기존 section_skeletons를 유지하면 같은 ID를 사용한다. 새 추천을 적용할 분류만 --reselect로 지정한다. 버전만 변경했다고 기존 선택을 자동 교체하지 않는다.

## 입력과 조건
기존 section_galleries 구조를 유지한다. 사진별 title/description/stat/importance를 추가 지원한다. 기존 asset/kind/caption/alt/purpose/selection_reason/required_notices와 출처 검증은 그대로이다. 선택 텍스트가 없으면 해당 요소를 렌더링하지 않는다. 섹션 원래 설명이 새 입력에 포함되지 않으면 보존용 블록에 남긴다. 자동 요약하거나 없애지 않는다.

인테리어 신규 유형은 section_galleries.s-interior 입력을 사용한다. 기존 interior_gallery는 interior-default로 계속 생성하며 신규 유형 사용 시 출처와 유의 문구를 확인하여 section_galleries로 명시적으로 옮긴다. 자동 변환으로 출처를 추정하지 않는다.

- feature: 1~30장, PC 첫 사진 전체 폭·나머지 2열. 첫 사진 중요도3/가로비율1.8 이상을 추천 근거로 사용한다.
- grid: 1~30장, PC 1장1열·2장2열·3장 이상3열. 짧은 설명에 적합하다.
- alternating: 2~30장, PC 사진과 설명 2열·짝수 항목 좌우 전환. 사진 순서는 유지한다. 100자 이상 설명에 추천 점수를 준다.
- 세 유형 모두 모바일 및 모바일 고정형에서는 1열이다. 제목·설명 없는 사진은 캡션을 사용하고 빈 설명을 만들어 넣지 않는다.
- 이미지 비율·설명 분량은 권장 조건이며 자르거나 삭제하는 근거로 사용하지 않는다. 최소·최대 개수, required 입력, 지원 레이아웃·페이지는 필수 조건이다.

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
