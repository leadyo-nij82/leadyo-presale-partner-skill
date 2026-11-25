# 업로드 및 이미지 공통 계약 (v2.2.0)

베이직과 프리미엄에 동일하게 적용한다. 상품의 페이지 수·정보 깊이·프리미엄 모션 규칙은 products.md를 따른다. 사용자 제공 원문은 [leadyo-upload-spec.md](leadyo-upload-spec.md)에 보존되어 있다. 업로드 제작 시 반드시 함께 읽는다.

## 출력 대상

`delivery.target`: `leadyo-upload` 또는 `local-preview`. 신규 프로젝트 기본값은 업로드. 이전 schema_version=2 데이터의 delivery 생략은 호환성을 위해 로컬 시안으로만 처리한다. 이전 프로젝트를 업로드하려면 명시적으로 target을 바꾸고 favicon 자산을 준비한다. 로컬 시안 ZIP을 리드요용이라고 전달하지 않는다.

`delivery.favicon`: assets에 등록된 실제 정사각형 PNG 자산 ID, 최소180×180. 없으면 현장 로고 또는 현장명 기반의 간결한 아이콘을 만든다. 예제의 단색 테스트 파비콘은 실제 납품에 재사용하지 않는다. 생성기는 images/favicon.png에 복사하고 각 문서에서 참조한다.

`delivery.form`은 사용자가 변경을 요청했을 때만 제공한다. requested_by에 실제 사용자 요청을 기록한다. 허용 필드: title(30자), button(12자), questions(최대5), privacy, third_party. 질문은 name(20자), type(dropdown/choice/text/hidden), options(문자열 배열), required(boolean), placeholder, value로 작성한다. 드롭다운 선택지2~20개, choice2~5개, 각30자. hidden value30자. text는 플랫폼의 단일행50자 필드를 사용하며 별도의 입력창을 만들지 않는다. 동의문은 평문, 종류마다 페이지당1개. 알림톡200자 제한을 고려해 짧게 작성한다.

`delivery.no_form_reason`: 사용자가 폼을 원하지 않는다고 명시한 경우에만 그 요청을 기록한다. 임의로 켜지 않는다.

`delivery.external_allowlist`: 추가 제공받은 script/style/font의 정확한 호스트 배열. `allowlist_source`에 허용 목록 출처를 기록한다. 기존 허용: style fonts.googleapis.com, font fonts.gstatic.com, script googleads.g.doubleclick.net. 새로운 임베드나 API 권한을 뜻하지 않는다.

## 이미지 계약: 모든 출력 공통

- PDF 추출·크롭·리사이즈·회전 보정 후 **최종 파일**을 읽어 실측한다. 원본 PDF 페이지 크기, 예전 현장 수치 또는 화면 표시 크기를 쓰지 않는다.
- PNG/JPEG/WebP/GIF는 실제 파일 형식도 확인한다. EXIF 회전은 먼저 픽셀에 반영하고 정규화한다. SVG에는 픽셀 개념이 없으므로 명시적인 width/height 또는 viewBox 비율을 읽는다. 기준이 없으면 실패하며 추측하지 않는다.
- img의 src 파일 실측값, picture의 각 source 별 실측값을 width/height에 기록한다. 같은 srcset 안의 후보는 동일 비율이어야 한다. 다른 비율은 별도 media source로 나눈다. source에 여러 해상도가 있으면 가장 큰 후보 크기를 기록한다.
- 평형/동호수 전환, 스플래시 동적 이미지에도 크기 데이터를 넣고 **src 변경 전에** width/height를 설정한다. JS가 생성하는 source에도 동일하다.
- 주야간 히어로는 PC img와 모바일 source에서 각각 야간 파일의 실측 크기를 확인한다. `data-night-width`와 `data-night-height`는 야간 파일이 바뀔 때 함께 갱신한다.
- 기본 img CSS는 max-width:100%, height:auto. 승인된 크롭 이미지는 이를 전역 !important로 강제하지 않고 크기가 확보된 부모와 object-fit으로 표시한다. background-image는 부모의 min-height/height/aspect-ratio를 확인한다.
- 파일 교체 후 반드시 재생성한다. 속성만 남기고 이미지를 갈아끼우면 verify/audit 실패.

## 업로드 계약

생성기는 자체 시안 폼/제출 동작을 제거하고 div[data-leadyo-form]을 출력한다. 폼 자체 디자인은 리드요가 담당한다. 섹션 ID consultation(추가 위치는 consultation-2), 기존 앵커 연결도 갱신한다. 폼 래퍼는 여백과 max-width만 지정하며 폼을 숨기거나 높이를 제한하지 않는다.

금지 CSS 문자열은 주석도 검사한다. 허용 폼 클래스만 #consultation 범위에서 사용하고 버튼색은 --cta/--cta-fg로 지정한다. 기존 자체 UI의 CSS는 주입 폼 하위 요소를 제외한다. 전체 페이지의 복사·키 입력·선택을 막지 않는다.

전화는 HTML에 {{PHONE}}, tel:{{PHONE_TEL}}로 출력한다. 사업자는 footer의 개별 p[data-leadyo-biz-line]에 5개 토큰을 각각 출력한다. JS/CSS 치환 금지. 이메일은 평문.

파일 확장자/개수/용량 제한, HTML 메타데이터, 파비콘, 외부 호스트, 폼 구조, 질문/동의문 제한을 build/verify/package가 검사한다. 용량 MB는 1,000,000바이트로 계산한다. 동영상+PDF를 제외한 일반 파일의 ZIP 크기를 별도로 계산한다. [홈 동영상 슬롯](skeletons.md#동영상)은 동봉 MP4와 개인정보 보호 강화 모드 YouTube 임베드를 지원한다. 원문 규격에 따라 MP4는 H.264/1080p를 권장한다. PDF는 새 탭 링크로 제공한다.

외부 스크립트는 허용 목록에 있어도 사용자 요청/실제 필요가 있을 때만 추가한다. 임의 서버 API와 네트워크 제출 코드는 생성하지 않는다. inline script/style/이벤트는 이 생성기에서는 지원하지 않는 더 엄격한 제한이다. 알려진 게시 도메인이 필요한 canonical은 별도 검증된 패턴 릴리스 전 생략한다.

## 승인된 정적 사본의 압축파일

`project.json`으로 재현되지 않는 승인된 정적 사본이 현재 작업 원본이면 이 경로를 사용한다. 최근 수정한 페이지가 열린 미리보기와 실제 `index.html` 폴더가 일치하는지 먼저 확인한다. 원본 HTML·CSS·JS·이미지를 확인하고 대표번호를 사용자 지정값과 대조한다. 문의 영역 및 푸터에 기존 리드요 마커와 사업자 변수가 있어야 한다.

```sh
python3 <skill>/scripts/package_static.py prepare --source <site-copy> --out <new-staging> --phone <confirmed-phone>
python3 <skill>/scripts/package_static.py package --out <new-staging> --phone <confirmed-phone> --review <review.json> --zip <new.zip>
```

1. `prepare`는 새 검수 폴더에 파일을 복사하고, 확인된 대표번호와 전화 링크를 HTML 토큰으로 치환한다. 기존 폼 마커·동의문·사업자 변수를 유지한다. 이미지와 대체 파일 치수, 구성 파일, 앵커, 파비콘, 폼, 토큰과 업로드 규격을 확인한다. 승인된 외부 호스트나 명시적인 폼 제외 사유가 있으면 필요한 배송 설정만 담은 JSON을 두 명령 모두에 `--delivery`로 제공한다.
2. 검수 폴더에서 실제 페이지마다 360·390·1440px로 비교한다. 필수 화면과 상호작용을 기록하고 원본 전화 버튼과 검수본의 토큰 위치를 각각 확인한다. `prepare`가 출력한 `site_hash`와 캡처의 SHA-256을 [검수 기록](verification.md)에 넣는다. 검수 자료는 업로드 폴더 밖에 둔다.
3. `package`는 검사와 최신 화면 기록을 확인하고 ZIP 루트의 파일 목록과 CRC를 검증한다. 기존 ZIP을 덮어쓰지 않는다. 결과는 로컬 정적 사본 확인과 ZIP 생성으로 기록한다. 리드요에 실제 업로드·게시·폼 접수가 확인되면 각각 별도로 기록한다.

## 검사와 실제 확인의 경계

- `self_test.py`: 기존 패턴 회귀. `test_upload_contract.py`: 양 상품의 정상/위반 업로드 사례.
- `site_factory.py audit --project ... --out ...`: 실제 출력 파일 이미지·업로드 규격 검사. 원본 재현 검증은 별도의 verify가 필요하다.
- package는 verify + 공통 검사 + 최신 화면 증거가 모두 있어야 생성한다. 업로드 결과의 검수키는 reservation_preview 대신 leadyo_marker_visible이다. 로컬 빈 마커의 공간/노출 가능성을 확인한 뜻이며 실제 접수 성공을 뜻하지 않는다.
- 납품 시 “로컬에서는 폼 자리가 비어 있으며 실제 폼 표시·동의·추가 질문·접수 결과는 리드요 미리보기에서 확인해야 합니다.”를 알린다.
- 업로드 후 실제 삽입 폼의 높이, 텍스트 대비, 입력/동의, 성공/실패 처리, 모바일 앵커를 확인한다. 실제 제출 테스트는 사용자 승인 범위와 테스트 수신처를 확인한 뒤 수행한다. 이 단계 전 플랫폼 검증 완료로 보고하지 않는다.
- 정적 검사는 모든 JS/CSS 의미나 서비스 측 변경을 증명하지 못한다. 느린 이미지 로딩, 메뉴/동 선택, 스플래시, 앵커, 폼 주입 후 화면 밀림은 브라우저 검수 항목이다. CLS는 화면 밀림 지표이며 광고 점수와 동일시하지 않는다.
