# 에이더 원격 (Ader Remote) · PC 고객용 초심플 UI 가이드 v0.1.0

> 2026-12-30 하사원님 확정안 기준. 기준 소스: `rustdesk/rustdesk` master · 1.5.5 (포크 `3d0d3fe`)
> 적용 스크립트: `patches/apply-simple-ui.py` · 설정: `patches/ader-simple-ui.config.json` · 화면 템플릿: `patches/ader-customer-ui/ader_customer_home_page.dart`

## 1. 빌드 모드 (같은 소스에서 두 가지 PC 앱)

| 모드 | 적용 명령 | `kAderCustomerUi` | 화면 |
|---|---|---|---|
| **customer (고객용)** | `python3 patches/apply-simple-ui.py --repo . --mode customer` | `true` | 초심플 홈 + 간소화 설정 3탭 |
| **agent (상담원용)** | `python3 patches/apply-simple-ui.py --repo . --mode agent` | `false` | 순정 RustDesk 전체 기능 |

- GitHub Actions(`build-ader-remote.yml`)를 수동 실행(workflow_dispatch)할 때 입력값 **`ui_mode`** 로 고르면 Windows 잡에서 적용한다. 태그(`ader-v*`) 푸시 빌드의 기본값은 `customer`.
  - 이 workflow 수정(`build-ader-remote.yml` 에 `ui_mode` 입력 + Windows 잡의 `apply-simple-ui.py` 스텝)은 GitHub App 토큰에 `workflows` 권한이 없어 브랜치 커밋에 직접 넣지 못했다. 같은 내용의 diff 를 `patches/ader-customer-ui/build-ader-remote-workflow-ui_mode.patch` 로 넣어 두었으니, `workflows` 권한이 있는 계정(웹 편집기 등)에서 적용하거나 아래 두 곳을 그대로 추가하면 된다.
  - workflow 를 아직 안 바꾼 상태에서 수동 빌드하려면: Actions → Build Ader Remote → Run workflow 전에 `master` 에서 `python3 patches/apply-simple-ui.py --repo . --mode customer` 가 도는 스텝이 필요하다(또는 build.py 앞에서 수동 실행).
- 고객용 빌드에도 **숨김 상담원 모드**가 들어 있다(`enable_agent_toggle: true`):
  - `Ctrl + Shift + Alt + A` 또는 로고 아이콘 **7연타**(4초 안) → 같은 실행에서 순정 전체 UI로 전환(창 1180×760, 크기 조절 가능).
  - 전환 상태는 저장하지 않으므로 앱을 다시 켜면 고객 화면으로 돌아온다. 끄려면 설정의 `enable_agent_toggle` 을 `false` 로.
- 적용 전 미리보기/검증:

```bash
python3 patches/apply-simple-ui.py --repo . --mode customer --dry-run   # 파일 안 씀
python3 patches/apply-simple-ui.py --repo . --mode customer             # 적용
python3 patches/apply-simple-ui.py --repo . --mode customer --check     # 적용 상태(완료면 exit 0)
```

## 2. 고객용 화면 디자인 (화이트 · 블루)

- 배경 `#F8FAFC`, 카드 `#FFFFFF` (radius 18, 은은한 그림자), 포인트 블루 `#2563EB` / `#1D4ED8`, 상태 초록 `#16A34A` · 주황 `#D97706` · 빨강 `#DC2626`. 글자 `#0F172A` / 보조 `#64748B`.
- **홈 (720×560 고정 창)**
  - 상단 얇은 막대(40px): 창 끌기 · 최소화 · 닫기(X = 트레이로 숨김, 서비스는 계속 실행)
  - 에이더 원격 심볼 + 제목 + 부제 `에이더AI랩 원격지원`
  - **내 ID** 카드: 3자리 간격 큰 숫자(tabular) + `복사` 버튼(복사 후 `복사됨` 2초)
  - **일회용 비밀번호** 카드: 큰 글씨 + `새로고침` 버튼(`mainUpdateTemporaryPassword`)
  - 상태 배지: `준비됨 · 원격 지원 대기 중` / `연결 중...` / `서버에 연결할 수 없음` / `서비스가 중지되었습니다`
  - 하단: `상담원에게 위 번호와 비밀번호를 알려 주세요.` + 작은 footer(`설정 · © 에이더AI랩 · AGPL-3.0 오픈소스 고지(링크) · v<버전>`)
- **설정 (footer 의 작은 `설정` 링크로 진입, 좌상단 `뒤로`)** — 순정 설정 페이지를 재사용하되 고객용 게이트로 항목을 제한한다.

## 3. 설정 탭별 확정안 (2026-12-30)

| 탭 | 고객용(customer) | 상담원용(agent) |
|---|---|---|
| **일반** | **오디오 입력 장치**만 (기본값 `시스템 소리` — 루프백 지원 시) | 전체 그대로 |
| ↳ 서비스 시작/중지 | 숨김 | 유지 |
| ↳ 테마 | 숨김 (고객 화면은 화이트 고정) | 유지 |
| ↳ 언어 | 숨김 (한국어 고정) | 유지 |
| ↳ 하드웨어 코덱 | **UI 숨김 · 기본 ON 유지** — `enable-hwcodec` 는 옵션 미설정 시 `value != "N"` 이라 기본 ON. VM/구형 PC에서 HW 디코더 생성 실패 시 소프트웨어 디코더로 자동 fallback (`libs/scrap/src/common/codec.rs`). 첫 고객 PC에서 1회 실기 확인 권장 | 유지 |
| ↳ 녹화 | 숨김 | 유지 |
| ↳ 기타(Other) | 숨김 — 순정 항목: Unicode 입력, 다중 탭 닫기 확인, 툴바 도킹, 적응형 비트레이트, 배경화면 제거, 새 탭으로 연결, 포트포워딩 재사용, (Linux)소프트웨어 렌더링, 텍스처 렌더링, (Win)D3D 렌더링, 업데이트 확인, 자동 업데이트, (Win)DirectX 캡처, TCP/UDP 홀펀칭, IPv6 P2P, WebRTC P2P·릴레이 지연, 세션 간 클립보드 동기화, 세션 중 절전 방지, 연결 종료 메모, 모니터 전환 버튼 2종 | 유지 |
| ↳ MCP 서버 / 키보드 단축키 | 숨김 | 유지 |
| **보안** | **비밀번호(일회용/고정/둘 다) + 2FA**만 | 전체 그대로 |
| ↳ 권한(Permissions: 접근 모드 + 키보드/마우스·프린터·클립보드·파일·오디오·카메라·터미널·터널·재시작·녹화·입력 차단·프라이버시·원격 설정) | 숨김 (안전한 기본값 유지) | 유지 |
| ↳ ID 변경 | 숨김 | 유지 |
| ↳ 보안 기타(Security: RDP 공유, LAN 검색 거부, 직접 IP 접속, IP 블랙/화이트리스트, ID 화이트리스트, 자동 연결 해제, 세션 중 절전 방지, 연결 창만 열기, PIN 잠금 해제) | 숨김 | 유지 |
| **네트워크** | **탭 숨김** (ID/릴레이 서버·공개키·API 서버는 `ader-branding.config.json` 으로 코드에 내장) | 유지 |
| **디스플레이** | **탭 숨김** (화질 모드·화면 맞춤 등은 상담원용에서만) | 유지 |
| **계정** | **탭 숨김** | 유지 |
| **프린터** | **탭 숨김** | 유지 |
| **정보** | **유지 — 에이더 원격 카드**: 로고·이름·`버전 <x.y.z>`·`AGPL-3.0 오픈소스 고지` 링크·`© 에이더AI랩 · AGPL-3.0` | 순정 About 그대로 |

## 4. 로고 · 아이콘 교체 (`patches/ader-customer-ui/assets/`, 생성기 `gen_logo.py`)

| 에셋 | 적용 대상 | 쓰이는 곳 |
|---|---|---|
| `icon.svg`, `icon.png` | `flutter/assets/icon.svg`, `flutter/assets/icon.png` | 탭바·타이틀바 좌측 상단 `loadIcon(16)` (홈 탭 옆 로고), 고객 홈 로고 |
| `logo_light.png`, `logo_dark.png`, `logo.png` | `flutter/assets/logo*.png` | 홈 `loadLogo()` (밝은/어두운 테마용 워드마크) |
| `app_icon.ico` | `flutter/windows/runner/resources/app_icon.ico` | Windows exe·창 아이콘 (`IDI_APP_ICON`) |
| `tray-icon.ico` | `res/tray-icon.ico` | Windows 트레이 아이콘 (`src/tray.rs` `include_bytes!`) |
| `res-icon.ico`, `res-32/64/128/128@2x.png` | `res/` | 설치본·패키징용 아이콘 |

- 디자인: 파란 라운드 사각형(`#2563EB→#1D4ED8`) + 흰 방패 + 블루 번개. 워드마크는 `에이더 원격` + `ADER AI LAB · ADER REMOTE`.
- 다시 만들기: `python3 patches/ader-customer-ui/gen_logo.py` (PIL + `/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf`).

## 5. 바뀌는 파일 (customer 적용 기준)

- 새 파일: `flutter/lib/desktop/pages/ader_customer_home_page.dart` (템플릿에서 생성)
- 수정: `flutter/lib/desktop/pages/desktop_tab_page.dart` (게이트 1곳 + import)
- 수정: `flutter/lib/desktop/pages/desktop_setting_page.dart` (탭 조건 4곳, 일반/보안 목록, 정보 카드)
- 교체: 위 4번의 로고·아이콘 12개 파일

## 6. 알려진 한계 / 다음 확인

- 창 제목·트레이 툴팁 문자열은 Rust `APP_NAME` 기본값(`RustDesk`)을 쓴다. `ader-branding.config.json` 의 `patch_internal_app_name` 을 `true` 로 켜면 바뀌지만 설정 폴더 경로·SCAM 카운트다운까지 함께 바뀌므로 기존 방침대로 첫 빌드 검증 뒤 별도 진행.
- 본 패치는 Flutter 데스크톱(Windows) 기준. Android 쪽 UI/아이콘은 이번 범위 밖(PC 먼저).
- 이 저장소에는 `dart`/`flutter` 툴체인이 없어 CI 빌드로만 컴파일 검증된다. 적용 전 `--check` 는 통과.
