# 에이더 원격 (Ader Remote) 브랜딩 빌드 가이드 — v0.1.0

| 항목 | 내용 |
|---|---|
| 문서명 | **에이더 원격 클라이언트 자체 브랜딩 빌드 가이드 (Windows EXE + Android APK)** |
| 버전 | `v0.1.0` (2026-12-30) |
| 작성 | 하비서(피클) · 에이더AI랩 |
| 기준 업스트림 | `rustdesk/rustdesk` **master · VERSION 1.5.5** (2026-12-30 확인) · 라이선스 **AGPL-3.0** |
| 상태 | **설계·패치 스크립트·GitHub Actions 워크플로 초안·검증 완료. 실제 `.exe`/`.apk` 빌드는 아직 실행하지 않음** (GitHub 저장소 연결 후 첫 `workflow_dispatch`에서 확인) |
| 짝 문서 | `README.md`(빠른 시작) · `AGPL_COMPLIANCE_CHECKLIST.md` · `branding/README.md` · `patches/ader-branding.config.json` |
| 비밀값 | **0건** — 키스토어·비밀번호·토큰·인증서 값은 이 문서·패키지 어디에도 없다 |

> **한 줄 요약**: RustDesk 오픈소스 클라이언트(AGPL-3.0) 포크에 ① 서버 주소·공개키를 **사전 내장**(고객이 입력할 것 0개), ② 형광 핑크 `SCAM` 팝업을 **에이더AI랩 블루/화이트 신뢰형 안내**로 교체, ③ 앱 이름 `에이더 원격`·패키지 `kr.co.ader.remote` 로 Windows `.exe`·Android `.apk` 를 **GitHub Actions** 에서 자동 빌드한다. Pro Custom Client Builder(연 $286.56) 없이 라이선스비 0원. 대신 **AGPL-3.0 수정 소스 공개 의무**와 **서명 없는 Windows EXE의 SmartScreen 경고**를 감수한다.

---

## 0. 한눈에 보기

| 산출물 | 이름 | 비고 |
|---|---|---|
| Windows x64 (portable) | `AderRemote-1.5.5-windows-x64.exe` | 서명 인증서 없으면 SmartScreen "알 수 없는 게시자" 경고 |
| Android ARM64 | `AderRemote-1.5.5-android-arm64.apk` | 자체 키스토어로 서명. 사이드로드(직접 설치) |

| 사전 내장 값 | 값 |
|---|---|
| ID/랑데부 서버 (`RENDEZVOUS_SERVER`) | `remote.ader.co.kr` |
| 릴레이 서버 (`RELAY_SERVER`) | `remote.ader.co.kr:21117` |
| API 서버 (`API_SERVER`) | `https://remote.ader.co.kr` |
| 공개키 (`RS_PUB_KEY`) | `qhlYjnMgv68M3RQn58syc1fiV6PsyhbInM5rVcCOBfU=` |
| 앱 표시 이름 | `에이더 원격` (Android 라벨·접근성 라벨 `에이더 원격 입력`·Windows 제품명) |
| Android 패키지 ID | `kr.co.ader.remote` (namespace `com.carriez.flutter_hbb` 는 유지) |

---

## 1. 사전 준비물

### 1.1 GitHub 저장소 (포크)

1. `rustdesk/rustdesk` 를 GitHub **Fork** 한다 (기본 브랜치 `master`).
   - ⚠️ `libs/hbb_common` 은 **git submodule**(`rustdesk/hbb_common`)이다. 워크플로가 `submodules: recursive` 로 받으므로 포크만 하면 된다.
2. 이 키트의 `patches/`·`branding/`·`.github/workflows/build-ader-remote.yml` 을 포크 루트에 같은 경로로 커밋한다.
3. **AGPL-3.0 공개 레포 운영을 권장**: 배포하는 `.exe`/`.apk` 는 수정 소스 공개 의무가 있다. 포크를 공개로 두면 수정 소스·패치·워크플로가 자연스럽게 공개되어 의무 이행이 가장 쉽다 (자세한 것은 `AGPL_COMPLIANCE_CHECKLIST.md`). 비공개 포크로 운영하면 "소스 요청 시 제공" 절차와 다운로드 페이지 고지를 반드시 갖춘다.
4. (참고) 서버 주소·공개키는 어차피 바이너리에 컴파일되는 **공개 값**이다. 비밀값은 키스토어·인증서 비밀번호뿐이다.

### 1.2 Android 키스토어 (필수 — 자체 서명)

공식 RustDesk 앱과 패키지 ID가 달라(`kr.co.ader.remote`) 공식 앱 위에 덮어쓰기 설치는 안 된다. 대신 **우리 APK 업데이트는 같은 키스토어로 서명해야 설치**된다. 한 번 만들고 비밀번호와 함께 안전하게 보관한다.

```bash
# 1) 키스토어 생성 (예시 이름 — 비밀번호는 직접 정하고 절대 저장소에 커밋하지 않는다)
keytool -genkeypair -v -keystore ader-remote-release.jks -alias aderremote \
  -keyalg RSA -keysize 4096 -validity 10000
# 2) Actions Secret 용 base64
base64 -w 0 ader-remote-release.jks > ader-remote-release.jks.b64
```

- GitHub → Settings → Secrets and variables → Actions → **New repository secret**:

| Secret 이름 | 값 | 필수 |
|---|---|---|
| `ANDROID_SIGNING_KEY` | `ader-remote-release.jks.b64` 내용 (base64) | ✅ |
| `ANDROID_ALIAS` | 예: `aderremote` | ✅ |
| `ANDROID_KEY_STORE_PASSWORD` | 키스토어 비밀번호 | ✅ |
| `ANDROID_KEY_PASSWORD` | 키(key) 비밀번호 (보통 위와 같음) | ✅ |

- ⚠️ 키스토어를 잃으면 기존 설치 기기에 **업데이트 설치가 불가**하다(삭제 후 재설치만). 지갑·금고(Vault)와 오프라인 백업 2곳 이상에 보관한다.
- 비밀을 채우지 않으면 워크플로는 **디버그 서명**으로 빌드한다. 테스트 전용이며 고객 배포에 쓰지 않는다.

### 1.3 (선택) Windows 코드서명 인증서 — 없으면 SmartScreen 경고

| 상황 | 결과 |
|---|---|
| 인증서 **없음** | 실행 시 **"Windows의 PC 보호 — 알 수 없는 게시자"** SmartScreen 경고, Edge 다운로드 경고도 뜸. 고객이 "추가 정보 → 실행"을 눌러야 함. → 공식 다운로드 페이지에 **파일명·크기·SHA-256** 과 "에이더AI랩이 배포하는 파일" 안내를 올리고, 가능하면 안내 전화에서 함께 확인 |
| OV 인증서 | 서명하면 게시자 이름 표시. 신뢰도 누적 전까지 SmartScreen 경고가 한동안 남을 수 있음 |
| EV 인증서 (토큰/HSM) | SmartScreen 평판이 즉시 붙는 경우가 많음. 비용·관리 부담 큼 |

- 인증서를 준비하면 GitHub Secret에 `WINDOWS_CERT_PFX_BASE64`(PFX base64)와 `WINDOWS_CERT_PASSWORD` 를 넣는다. 워크플로의 "Sign exe (optional)" 단계가 `signtool`로 서명한다.
- 초기 배포는 **서명 없이**(경고 감수) 시작하고, 고객이 늘면 OV/EV를 검토한다.

### 1.4 전체 Secrets 요약

| Secret | 필수 | 용도 |
|---|---|---|
| `ANDROID_SIGNING_KEY` | 배포용 ✅ | 키스토어 base64 |
| `ANDROID_ALIAS` | 배포용 ✅ | 키 별칭 |
| `ANDROID_KEY_STORE_PASSWORD` | 배포용 ✅ | 키스토어 비밀번호 |
| `ANDROID_KEY_PASSWORD` | 배포용 ✅ | 키 비밀번호 |
| `WINDOWS_CERT_PFX_BASE64` | 선택 | 코드서명 PFX |
| `WINDOWS_CERT_PASSWORD` | 선택 | 코드서명 비밀번호 |

> 서버 주소·공개키·앱 이름은 **Secrets 가 아니라** `patches/ader-branding.config.json` 에 있다. 값이 바뀌면 설정 JSON만 고치고 다시 빌드한다.

---

## 2. 사전 내장(Hardcoded Default) 설정 — 고객 입력 0번

### 2.1 왜 소스 패치인가 (확인 결과)

- 업스트림 `rustdesk/rustdesk` **master `flutter-build.yml`(2026-12-30 확인)에는 `RS_PUB_KEY` / `RENDEZVOUS_SERVER` / `API_SERVER` 빌드 환경변수가 더 이상 연결되어 있지 않다.** (12-09 커밋 `8c6a6a2`로 잠깐 추가됐던 흔적은 있으나 현재 파일에는 없음. 빌드 환경변수 주입 PR #17634는 2026-12-27 닫힘 — "API_SERVER를 읽는 코드가 없다"는 지적 포함.)
- 그래서 이 키트는 **환경변수에 기대지 않고, 소스 상수를 직접 패치**한다. `patches/apply-branding.py` 가 아래 위치를 정확히 1곳씩 찾아 바꾸고, 못 찾으면 **아무 파일도 쓰지 않고 실패**한다.

### 2.2 패치 위치와 근거 (업스트림 master, 2026-12-30 직접 확인)

| 설정 | 파일 | 실제 코드(패치 전) | 패치 후 |
|---|---|---|---|
| ID/랑데부 서버 | `libs/hbb_common/src/config.rs` | `pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];` | `&["remote.ader.co.kr"]` |
| 공개키 | `libs/hbb_common/src/config.rs` | `pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APN0Y3pC1Iwpwn44JGqrQCsWqmBw=";` | `"qhlYjnMgv68M3RQn58syc1fiV6PsyhbInM5rVcCOBfU="` |
| API 서버 기본값 | `src/common.rs` (`get_api_server_`) | 마지막 반환 `"https://admin.rustdesk.com".to_owned()` | `"https://remote.ader.co.kr".to_owned()` |
| 릴레이 서버 | (패치 없음) | `relay-server` 옵션이 비면 `src/rendezvous_mediator.rs` `get_relay_server()` 가 **rendezvous 호스트 + 1 포트**를 사용 | `remote.ader.co.kr:21117` 자동 유도 |
| (선택) 내부 앱 이름 | `libs/hbb_common/src/config.rs` | `APP_NAME = RwLock::new("RustDesk".to_owned())` | 설정 `patch_internal_app_name: true` 일 때만 `AderRemote` |

- **왜 API 서버 패치가 필요한가**: 클라이언트는 `api-server` 옵션이 비어 있으면 `custom-rendezvous-server` 옵션으로 유도하는데, 위 ID 서버 상수 패치는 그 옵션을 채우지 않는다. 그대로 두면 API 기본값이 `admin.rustdesk.com` 이 되어 **주소록·로그인·감사 연동이 공식 서버로 향한다**. 그래서 `get_api_server_()` 의 최종 기본값을 우리 `https://remote.ader.co.kr` 로 바꿔야 한다.
- **내부 `APP_NAME` 은 기본적으로 바꾸지 않는다**(`patch_internal_app_name: false`). `APP_NAME` 은 설정 폴더 경로(`~/.config/<APP_NAME>`)·서비스 이름 등에 쓰여 바꾸면 기존 설치와 데이터 경로가 달라진다. 켜면 `isCustomClient()` 가 true가 되어 SCAM 팝업 카운트다운이 0초가 되고 서버 설정 UI 일부가 숨겨진다 — 첫 빌드 검증 뒤 선택.

### 2.3 빌드 없이 바로 확인하는 대안 (Windows, 빠른 테스트)

- RustDesk Windows 는 파일 이름 또는 `--config` 로 서버를 지정할 수 있다: `rustdesk.exe --config <문자열>` (공식 문서 *Client Configuration*).
- 즉 **브랜딩 없이 서버 내장만 먼저 확인**할 때는 공식 exe를 `rustdesk-host=remote.ader.co.kr,key=qhlYjnMgv68M3RQn58syc1fiV6PsyhbInM5rVcCOBfU=.exe` 처럼 이름을 바꿔 실행해 보거나 `--config` 로 설정하면 된다. (Android 와 브랜딩·SCAM 교체는 빌드가 필요하다.)

---

## 3. 형광 핑크 `SCAM` 팝업 교체

### 3.1 실제 소스 위치·키 (2026-12-30 `rustdesk/rustdesk` master에서 직접 확인)

| 항목 | 확인된 값 |
|---|---|
| 파일 | `flutter/lib/mobile/pages/server_page.dart` — 클래스 `ScamWarningDialog` / 함수 `showScamWarning()` |
| 언제 뜨나 | Android 에서 **서비스 시작 버튼**을 누를 때 — `gFFI.userModel.userName.value.isEmpty && bind.mainGetLocalOption(key: "show-scam-warning") != "N"` 이면 표시. (권한 화면의 `Screen Capture` 행도 같은 조건) |
| 카운트다운 | `int _countdown = bind.isCustomClient() ? 0 : 12;` — 버튼 잠금 12초 (커스텀 클라이언트면 0초) |
| 형광 핑크 배경 | `LinearGradient(colors: [ Color(0xffe242bc), Color(0xfff4727c) ])` (topRight → bottomLeft) |
| 형광 핑크 그림 | `Image.asset('assets/scam.png', width: 180)` → 실제 파일 `flutter/assets/scam.png` |
| 문구 키 | `scam_title` / `scam_text1` / `scam_text2` → `src/lang/ko.rs` 515~517행 / `src/lang/en.rs` |
| 헤더 라벨 | `translate("Warning")` (server_page.dart 338행, 이 파일에서 1곳) → ko `"경고"` |
| 버튼 | `I Agree`→`동의`, `Decline`→`거절`, `Don't show again`→`다시 표시하지 않음` (`show-scam-warning` 옵션을 `N` 으로 저장) |
| 데스크톱 | Windows/데스크톱 `flutter/lib/desktop/` 에는 같은 핑크 SCAM 다이얼로그가 **없음** (desktop `server_page.dart`·`connection_page.dart`·`remote_page.dart`·`common.dart` 검색 결과 scam 관련 0건). 즉 이 팝업은 **Android 전용** |

업스트림 한국어 원문(패치 전):

- `scam_title`: `사기를 당하고 있을 수 있습니다!`
- `scam_text1`: `알지 못하고 신뢰할 수 없는 사람이 전화를 걸어 RustDesk를 사용하고 서비스를 시작하라고 요청하는 경우 계속 진행하지 말고 즉시 전화를 끊으세요.`
- `scam_text2`: `사기꾼이 귀하의 돈이나 기타 개인 정보를 훔치려 할 가능성이 높습니다.`

### 3.2 왜 교체하는가 (2026-12-30 실전 테스트)

- 순정 RustDesk Android 앱에서 서비스를 시작하자 **형광 핑크 `SCAM` 도장 + "사기를 당하고 있을 수 있습니다!"** 팝업이 떴다. 일반 고객·어르신 A/S 상황에서는 **우리 회사가 사기인 것처럼 보여 바로 전화를 끊게 된다**. 자체 브랜딩 빌드가 필수인 이유가 실전에서 입증됐다.
- 단, **경고 자체를 없애지는 않는다.** "직접 요청하지 않은 원격 접속은 사기일 수 있다"는 신뢰 안내는 유지하되, **핑크 `SCAM` 도장 대신 에이더AI랩 블루/화이트 톤의 차분한 안내**로 바꾼다. 이것이 윤리·보안·법적 책임 범위에서도 맞다.

### 3.3 교체 문구 (설정 JSON `scam_dialog.ko` / `.en`)

| 키 | 한국어(교체 후) |
|---|---|
| `ader_scam_header` (신규) | `안내` |
| `scam_title` | `에이더 원격 · 안전한 원격지원 안내` |
| `scam_text1` | `지금 화면 공유를 시작하면 상대방이 이 휴대전화의 화면을 보고 조작할 수 있습니다. 에이더AI랩 지원 담당자가 먼저 요청한 경우에만 계속해 주세요.` |
| `scam_text2` | `직접 요청하지 않은 전화나 문자로 원격 접속을 부탁받았다면 사기일 수 있습니다. 즉시 전화를 끊고 이 창을 닫아 주세요. 에이더AI랩은 전화로 비밀번호나 인증번호를 먼저 요구하지 않습니다.` |

- 영어(`en.rs`)도 같은 톤으로 바꾼다: `Ader Remote · Remote Support Safety Check` / `Ader Remote · 안전한 원격지원 안내` 계열 문장.
- 버튼(`동의`/`거절`/`다시 표시하지 않음`)은 업스트림 번역을 그대로 쓴다(이미 자연스러운 한국어).
- `ader_scam_header` 키는 `ko.rs`·`en.rs` 의 `scam_title` 줄 바로 앞에 **새로 추가**하고, `server_page.dart` 의 `translate("Warning")` 1곳만 이 키로 바꾼다(다른 화면의 "경고" 문구는 건드리지 않음).

### 3.4 색·이미지 디자인 가이드

| 요소 | 값 |
|---|---|
| 다이얼로그 그라데이션 (top-right → bottom-left) | `0xFF1E3A8A` (딥 네이비) → `0xFF2563EB` (에이더 블루) — 흰색 글자 유지 |
| 교체 이미지 | `branding/assets/scam-dialog.png` (720×720, 투명 PNG, 흰 방패+블루 체크+`에이더 원격` 워드마크) → `flutter/assets/scam.png` 로 복사 |
| 텍스트 | 흰색 굵게(업스트림 스타일 유지) |
| 팔레트 | `branding/README.md` 참조 — 네이비 `#0B1730`/`#0F172A`, 블루 `#2563EB`/`#1D4ED8`/`#1E3A8A`, 라이트 `#EFF6FF`/`#F8FAFC`, 보더 `#E2E8F0`, 뮤트 `#64748B` |

- 새 그림이 없으면 `replace_scam_image: true` 상태에서 스크립트가 실패한다(핑크 도장이 남는 것을 막기 위함). 다른 그림으로 바꾸려면 `branding/assets/scam-dialog.png` 를 교체하라.

### 3.5 유지 원칙

- ✅ 유지: 원격 접속은 상대가 이 기기를 **보고 조작할 수 있다**는 고지, **직접 요청하지 않은 접속은 사기일 수 있다**는 경고, `다시 표시하지 않음` 옵션, 12초 카운트다운.
- ❌ 금지: 경고 자체를 삭제·무력화(카운트다운 0, 옵션 강제 `N`, 다이얼로그 제거)하는 패치. 고객 보호와 법적 책임 범위에서 하지 않는다.

### 3.6 버전별 확인 필요 사항 (정직하게)

- 위 파일·키·줄 위치는 **2026-12-30 master (VERSION 1.5.5)** 기준으로 확인했다. 업스트림이 버전을 올리면 클래스 이름·색상 값·키가 달라질 수 있다. `apply-branding.py` 는 패턴이 정확히 1곳이 아니면 **중단하고 어느 파일·규칙인지 출력**하므로, 그때 `flutter/lib/mobile/pages/server_page.dart` 와 `src/lang/ko.rs` 를 다시 확인해 패치 규칙을 갱신한다.
- `assets/scam.png` 경로는 `flutter/pubspec.yaml` 에서 `assets/` 폴더 전체를 포함하기 때문에 파일 교체만으로 반영된다(경로 변경 시 확인 필요).

---

## 4. Android 추가 브랜딩

| 대상 | 파일 | 패치 |
|---|---|---|
| 앱 이름 | `flutter/android/app/src/main/AndroidManifest.xml` | `android:label="RustDesk"` → `android:label="에이더 원격"` |
| 접근성 서비스 이름 | 같은 파일 | `android:label="RustDesk Input"` → `android:label="에이더 원격 입력"` |
| 앱 표시 이름(리소스) | `flutter/android/app/src/main/res/values/strings.xml` | `<string name="app_name">RustDesk</string>` → `에이더 원격` |
| 접근성 설명 | 같은 파일 | `accessibility_service_description` → `에이더 원격 화면 공유가 연결되면 다른 기기가 가상 터치로 이 휴대전화를 제어할 수 있도록 허용합니다.` |
| 패키지 ID | `flutter/android/app/build.gradle` | `applicationId "com.carriez.flutter_hbb"` → `applicationId "kr.co.ader.remote"` |
| **namespace 는 그대로** | `build.gradle` | `com.carriez.flutter_hbb` 유지 (Kotlin 소스·R 클래스 경로와 얽혀 있음. 업스트림 CI도 "custom client는 applicationId만 바꾼다, ffi.FFI는 이름 유지"라고 안내) |
| 앱 아이콘 | `flutter/android/app/src/main/res/mipmap-*/ic_launcher.png` | **선택** — `branding/README.md` 규격에 맞춘 파일을 두고 수동 교체(이번 v0.1.0 패키지에는 미포함) |

---

## 5. Windows 브랜딩

| 대상 | 파일 | 패치 |
|---|---|---|
| 파일 속성 `FileDescription` | `flutter/windows/runner/Runner.rc` | `RustDesk Remote Desktop` → `에이더 원격 (Ader Remote) — 에이더AI랩 원격지원` |
| 파일 속성 `ProductName` | 같은 파일 | `RustDesk` → `에이더 원격` |
| 저작권·회사명 | 같은 파일 | **유지** (`CompanyName`, `LegalCopyright` — AGPL 저작권 표기 제거 금지) |
| 창 제목·앱 이름 | 런타임 `APP_NAME` | 기본은 `RustDesk` 유지(`patch_internal_app_name: false`), 화면 표기는 Flutter 번역/OS 라벨 |
| 아이콘 | `flutter/windows/runner/resources/app_icon.ico` | **선택** — `branding/README.md` 규격의 `.ico` 로 수동 교체 |

---

## 6. 빌드 실행

1. 포크 저장소 → **Actions** 탭 → `Build Ader Remote (branded RustDesk)` → **Run workflow**
   - `platforms`: `all` / `windows` / `android`
   - `release_tag`: 예 `ader-v0.1.0` (비우면 아티팩트만)
   - 또는 `ader-v*` 태그를 push 하면 자동 실행된다.
2. 워크플로 구성(초안):
   - `bridge` → 업스트림 `./.github/workflows/bridge.yml` 재사용 (flutter-rust-bridge 생성)
   - `topmost-window` → 업스트림 `./.github/workflows/third-party-RustDeskTempTopMostWindow.yml` 재사용 (Windows 전용 DLL)
   - `windows-x64` → 체크아웃 → `python patches/apply-branding.py --repo .` → Flutter 3.24.5·Rust·vcpkg(libvpx/libyuv/opus/aom) → `python build.py --portable --flutter --skip-portable-pack --hwcodec --vram` → (선택) 서명 → 아티팩트/릴리스
   - `android-arm64` → 체크아웃 → `python3 patches/apply-branding.py --repo .` → Flutter 3.24.5·NDK r28c·cargo-ndk 3.1.2 → `aarch64-linux-android` 빌드 → `flutter build apk --release --target-platform android-arm64 --split-per-abi` → (키 있으면) 서명 → 아티팩트/릴리스
3. **첫 실행 시 반드시 볼 것** (초안이라 첫 실행에서 업스트림과 어긋나는 단계가 있을 수 있다):
   - `Apply Ader branding patches` 단계가 **ERROR 없이 통과**했는지 (패턴 불일치 = 업스트림 변경)
   - 업스트림 `flutter-build.yml` 최신본과 빌드 명령·버전(`VERSION`, `FLUTTER_VERSION`, `NDK_VERSION`, `VCPKG_COMMIT_ID`)이 맞는지 → 다르면 워크플로 상단 `env` 를 맞춘다
   - 캐시·아티팩트 이름(`bridge-artifact`, `topmostwindow-artifacts-x64`)이 업스트림과 같은지
   - Android 서명 단계가 실제 키스토어로 통과했는지 (`apksigner verify --print-certs` 로 서명자 확인)
   - 실행 머신 시간: Windows·Android 각각 수십 분~1시간대, 비공개 저장소는 Actions 분이 과금된다. **공개 저장소는 표준 러너 무료.**

---

## 7. 서명·배포

### 7.1 Android 사이드로드 — "제한된 설정 허용" 3가지 케이스 (2026-12-30 실제 갤럭시 확인 반영)

Android 13+ 에서는 직접 설치한 APK 의 접근성(Accessibility) 권한을 켜려면 **`제한된 설정 허용`**을 먼저 풀어야 한다. 실제 기기(삼성 갤럭시 One UI)에서 확인된 화면이 3가지다. 안내 페이지·상담 스크립트에 **세 경우를 모두** 적는다.

1. **최신/일부 기기**: `설정 → 애플리케이션 → 에이더 원격 → 오른쪽 위 ⋮ (점 3개) → 제한된 설정 허용` (지문/PIN 확인)
2. **구형 One UI 기기**: `⋮` 메뉴 없이 **`애플리케이션 정보 → 에이더 원격` 오른쪽 상단에 `제한된 설정 허용` 단독 알약(버튼)으로 표시**된다. 그 버튼을 누른다.
3. **둘 다 안 보일 때**:
   - 먼저 `설정 → 보안 및 개인정보 보호 → 보안 위험 자동 차단` 이 켜져 있지 않은지 확인하고 **잠깐 해제**한 뒤 다시 들어가 본다.
   - 그래도 없으면 PC USB + `adb` 1줄로 해제한다 (개발자 옵션 → USB 디버깅 켜고 연결):
     ```bash
     # 브랜드 빌드 (패키지 kr.co.ader.remote)
     adb shell appops set kr.co.ader.remote ACCESS_RESTRICTED_SETTINGS allow
     # 순정 RustDesk 앱 (패키지 com.carriez.flutter_hbb) — 기존 배포본·테스트용
     adb shell appops set com.carriez.flutter_hbb ACCESS_RESTRICTED_SETTINGS allow
     ```
   - 그다음 `설정 → 접근성 → 설치된 앱 → 에이더 원격 입력` 스위치를 켠다.

- 중간에 **`앱의 액세스가 거부됨`** 팝업이 뜨면 정상이다. `확인` → 위 1·2번 경로로 이동한다.
- 접근성 권한을 켜기 전에는 `에이더 원격 입력` 항목이 **회색으로 잠겨** 있다.
- 공식 RustDesk 앱이 이미 설치되어 있으면 **먼저 제거**해야 한다(패키지가 달라도 접근성 서비스 이름이 겹쳐 혼동됨).

### 7.2 Windows 배포

- 서명 없으면 SmartScreen 경고 → 다운로드 페이지에 **파일명·크기·SHA-256·"에이더AI랩 배포" 문구**를 올리고, 전화 안내에서 "추가 정보 → 실행"을 함께 안내한다.
- 배포 파일마다 SHA-256을 기록·공지한다 (`Get-FileHash -Algorithm SHA256`).

### 7.3 배포 채널

- 1차: 자체 안내 페이지(`remote.ader.co.kr`) 또는 고객 포털에서 직접 다운로드(APK/EXE) + 설치 사진 가이드.
- Play 스토어 등록은 **하지 않는다** — `AccessibilityService` 사용 앱에 대한 Play 정책 심사 난이도가 높다(초기 직접 배포 APK 유지).

---

## 8. 한계·리스크 (과장 없이)

| 항목 | 내용 |
|---|---|
| **AGPL-3.0** | 클라이언트를 수정·배포하면 **수정 소스 공개 의무**. `AGPL_COMPLIANCE_CHECKLIST.md` 필수 확인. 저작권 표기(`Purslane Tech Pte. Ltd.`·`LGPL/AGPL` 고지) 제거 금지. 별도 서버·웹 포털(`hcp`·안내 페이지·결제)은 비공개 가능 |
| **Android 사이드로드** | 위 3가지 케이스의 `제한된 설정 허용`을 고객이 직접 눌러야 함. 기기·One UI 버전마다 화면이 달라 **사진 가이드 + 전화 안내** 필수 |
| **Play 스토어** | `AccessibilityService` 정책 심사 리스크로 미등록. 직접 배포 APK만 |
| **iPhone(iOS)** | iPhone/iPad 는 **다른 기기를 조종하는 컨트롤러로만** 가능. **PC/Android/iPhone → iPhone/iPad 원격 보기·제어는 RustDesk OSS 미구현으로 불가** (FaceTime 화면 공유 등 별도 수단) |
| **Windows SmartScreen** | 인증서 없으면 "알 수 없는 게시자" 경고. 서명해도 평판 누적 전까지 경고 가능 |
| **빌드 취약성** | 업스트림 master 가 바뀌면 패치 위치·빌드 단계가 달라질 수 있음. `apply-branding.py` 가 실패로 알려 준다. 분기마다 1회 검증·재빌드 권장 |
| **공개 포크** | 서버 주소·공개키·패치가 공개된다(어차피 바이너리에 컴파일되는 값). 단, 공개 저장소의 Actions 로그·릴리스도 공개되니 키스토어 비밀번호는 **Secrets 에만** 둔다 |
| **실제 빌드 미검증** | 이 키트는 2026-12-30 현재 GitHub 환경에서 실제 빌드를 돌려본 기록이 없다. 첫 실행에서 단계·버전 조정이 필요할 수 있다 |
| **`SCAM` 다이얼로그 위치** | 업스트림 1.5.5 기준 확인. 버전이 바뀌면 `server_page.dart`·`ko.rs` 재확인 필요(스크립트가 중단으로 알림) |

---

## 9. 유지보수 (업스트림 동기화)

1. 업스트림 `rustdesk/rustdesk` 새 릴리스 확인(보안 패치 포함). 포크를 새 태그로 rebase/merge.
2. `python3 patches/apply-branding.py --repo . --check` 실행 → `patched-needed=0` 이면 그대로, 아니면 `python3 patches/apply-branding.py --repo .` 로 다시 적용.
   - 패턴 불일치 ERROR가 나면 파일·규칙명이 출력된다. 해당 파일을 열어 새 위치에 맞게 패치 규칙을 갱신한다.
3. Actions `workflow_dispatch` → Windows·Android 빌드 → 서명·SHA-256 기록.
4. 다운로드 페이지·AGPL 소스 링크의 버전·해시 갱신.
5. `patches/ader-branding.config.json` 의 `upstream.verified_version`/`verified_at` 과 워크플로 `env` 값을 새 버전으로 맞춘다.

---

## 10. 빌드 후 검증 체크리스트

- [ ] Windows: 설치 없이 portable exe 실행, 설정 → 네트워크에 **서버 주소가 비어 있어도** `remote.ader.co.kr` 로 접속/ID 표시됨
- [ ] Windows: 파일 속성 → 자세히에 `에이더 원격` 표시, (서명했다면) `signtool verify`
- [ ] Android: 설치 후 앱 목록 이름이 `에이더 원격`, 패키지 `kr.co.ader.remote` (`adb shell pm list packages | grep ader`)
- [ ] Android: 서비스 시작 시 **핑크 SCAM 대신** 블루 그라데이션 + 방패 그림 + `에이더 원격 · 안전한 원격지원 안내` 문구가 뜸, `안내` 헤더
- [ ] Android: `제한된 설정 허용` → 접근성 `에이더 원격 입력` 켜기 → 화면 공유 시작
- [ ] PC ↔ Android 실제 연결(홀펀칭 또는 21117 릴레이), API 로그인·주소록 연동(`https://remote.ader.co.kr`), 감사 로그에 접속 기록
- [ ] 외부 UDP 21116 도달 실측(배포 후 확인 항목)과 함께 최종 확인
- [ ] 배포 파일 SHA-256 기록, AGPL 소스 링크·고지 문구 게시

---

## 부록 · 근거 (2026-12-30 확인)

- `rustdesk/rustdesk` master: `.github/workflows/flutter-build.yml` (VERSION 1.5.5 · FLUTTER_VERSION 3.24.5 · NDK r28c · Android 서명 Secret 이름), `flutter/lib/mobile/pages/server_page.dart` (`ScamWarningDialog`), `src/lang/ko.rs`·`en.rs` (`scam_title`/`scam_text1`/`scam_text2`), `src/common.rs` (`get_api_server_`), `src/rendezvous_mediator.rs` (`get_relay_server`), `flutter/android/app/build.gradle`, `flutter/android/app/src/main/AndroidManifest.xml`, `flutter/android/app/src/main/res/values/strings.xml`, `flutter/windows/runner/Runner.rc`
- `rustdesk/hbb_common` master: `src/config.rs` (`RENDEZVOUS_SERVERS`, `RS_PUB_KEY`, `APP_NAME`)
- RustDesk 공식 문서 Client Configuration(수동 설정·`--config`·Relay 자동 유도): https://rustdesk.com/docs/en/self-host/client-configuration/
- 업스트림 PR #17634(빌드 환경변수 주입, closed) · PR #17511 · PR #5664(모바일 scam 경고 추가) · PR #6850
- 커뮤니티 빌더 참고: `NoirPi/rustdesk-preset-builder`, `inkss/rustdesk` (구조·Secrets 이름 참고만, 코드 미사용)
- 2026-12-30 05:34 하사원님 실제 갤럭시 화면: 구형 One UI 에서 `제한된 설정 허용` 단독 버튼 확인
