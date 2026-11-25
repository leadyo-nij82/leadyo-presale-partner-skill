# Codex·Claude Code 실행과 미리보기

ChatGPT 데스크톱 앱의 Codex에서 **이 컴퓨터**를 작업 환경으로 선택하고 현장 작업 폴더를 연다. Claude Code는 같은 작업 폴더에서 시작한다. Windows와 Mac 모두 Python 3.12를 권장한다. Codex는 OS를 확인해 기존 Python으로 프로젝트 가상환경을 만들고, 같은 환경에 `scripts/requirements.txt`를 설치한다. Python이 빠져 있으면 해당 OS의 [공식 Python 설치 안내](https://www.python.org/downloads/)를 알려준다. Windows에서 시간대 라이브러리는 requirements 설치에 포함된다.

Windows 가상환경의 실행 파일은 `Scripts/python.exe`, Mac은 `bin/python`이다. PowerShell에서는 `$env:PYTHONUTF8 = "1"`을 현재 실행 세션에 설정한다. 둘 다 Python 파일 실행 시 `-X utf8`을 붙일 수 있다. 브라우저 자동 검수나 라이브러리에서 전체 스킬 ZIP을 발행할 때는 동일한 환경에 `python -m pip install playwright`와 `python -m playwright install chromium`으로 검사 도구를 설치한다.

## 스켈레톤 라이브러리

스킬 폴더 밖의 미리보기 폴더를 지정해 `scripts/build_editor_preview.py --out <preview>`를 실행한다. 같은 Python으로 `scripts/editor_server.py --preview <preview> --port 8941`을 실행한다. Codex 내장 브라우저나 Claude Code에서 사용하는 기본 브라우저로 `http://127.0.0.1:8941/`을 연다. 서버가 실행되는 동안 열 수 있다. 라이브러리에서 직접 저장한 변경은 이 컴퓨터의 설치본과 저장 이력에 반영된다.

## 가상 현장과 실제 사이트

가상 현장을 요청하면 `new_project.py --layout desktop-expanded --product basic --target local-preview --fixture --out <project>`로 시작한다. 사용자 요청에 따라 레이아웃과 상품을 바꾼다. `site_factory.py build`와 `verify`를 실행한다. 실제 새 현장은 스킬의 세 단계 질문부터 시작하고 현장 자료는 별도 작업 폴더에 둔다.

사이트 미리보기는 결과 폴더로 `python -m http.server 8000 --bind 127.0.0.1 --directory <preview>`를 실행하고 브라우저에서 `http://127.0.0.1:8000/`을 연다. 리드요 업로드용 사이트 ZIP은 해당 생성본을 [검증](verification.md)한 뒤 `site_factory.py package`로 만든다.
