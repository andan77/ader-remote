# 에이더 원격 브랜딩 자산 규격 · 팔레트 (v0.1.0)

이 폴더는 브랜드 클라이언트 빌드에 넣을 그림 자산과 규격을 정리한다.
`patches/apply-branding.py` 가 자동으로 복사하는 것은 **`branding/assets/scam-dialog.png` → `flutter/assets/scam.png`** 한 개이고, 나머지 아이콘은 아래 규격대로 파일을 만들어 **포크의 해당 경로에 직접 덮어쓴다**(v0.1.0 패키지에는 아이콘 파일 미포함).

## 1. 컬러 팔레트 (기존 `remote.ader.co.kr` 안내 페이지에서 추출)

| 이름 | HEX | 용도 |
|---|---|---|
| 에이더 네이비 (딥) | `#0B1730` | 어두운 배경, 헤더 |
| 잉크 | `#0F172A` | 본문 진한 글자 |
| 에이더 블루 (주색) | `#2563EB` | 체크·버튼·강조 |
| 블루 딥 | `#1D4ED8` | 호버·그라데이션 |
| 블루 다크 | `#1E3A8A` | SCAM 대체 다이얼로그 그라데이션 시작 |
| 블루 라이트 | `#93C5FD` / `#BFDBFE` | 장식선·보더 |
| 라이트 배경 | `#EFF6FF` / `#F8FAFC` | 밝은 카드 배경 |
| 보더 | `#E2E8F0` / `#CBD5E1` | 테두리 |
| 뮤트 텍스트 | `#64748B` | 보조 글자 |
| 화이트 | `#FFFFFF` | 주 배경·로고 |
| 성공(민트) | `#A7F3D0` / `#ECFDF5` | 안전·완료 뱃지 |
| 주의(앰버) | `#B45309` / `#92400E` | 경고 배너 (핑크 금지) |

- **금지 톤**: 형광 핑크(`#E242BC` / `#F4727C` — 업스트림 SCAM 다이얼로그 색), 빨강 경고 일색.
- SCAM 대체 다이얼로그 그라데이션은 `#1E3A8A → #2563EB` (top-right → bottom-left) 고정.

## 2. 아이콘·스플래시 규격 체크리스트

### 2.1 Windows

| 파일 | 위치(포크 루트 기준) | 규격 |
|---|---|---|
| 앱 아이콘 `.ico` | `flutter/windows/runner/resources/app_icon.ico` | 멀티 해상도 ICO: 16, 24, 32, 48, 64, 128, 256 px 포함. 투명 배경, 사각 여백 8% 이상 |
| (선택) 실행 파일 아이콘·설치 아이콘 | 빌드 산출물 | `build.py` 가 위 ico 를 사용. 별도 .ico 가 필요하면 `res/` 확인 |

- `.ico` 만들기(ImageMagick 예): `magick icon-1024.png -define icon:auto-resize=256,128,64,48,32,24,16 app_icon.ico`

### 2.2 Android 런처 아이콘

| 밀도 | 위치 | 크기 |
|---|---|---|
| mdpi | `flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher.png` | 48×48 |
| hdpi | `.../mipmap-hdpi/ic_launcher.png` | 72×72 |
| xhdpi | `.../mipmap-xhdpi/ic_launcher.png` | 96×96 |
| xxhdpi | `.../mipmap-xxhdpi/ic_launcher.png` | 144×144 |
| xxxhdpi | `.../mipmap-xxxhdpi/ic_launcher.png` | 192×192 |

- Android 8+ 적응형 아이콘을 쓰려면 `mipmap-anydpi-v26/ic_launcher.xml`(전경 108dp, 배경 `#FFFFFF` 또는 `#0B1730`)을 추가하고 전경 PNG(432×432, 안전 영역 66%)를 둔다. 업스트림에 적응형 아이콘이 없다면 **레이거시 PNG 5종만 교체해도 동작**한다.
- 런처 아이콘은 **에이더AI랩 로고/방패 심볼**(흰 바탕 + `#2563EB` 심볼) 권장. 글자 워드마크는 작은 크기에서 안 읽히므로 넣지 않는다.

### 2.3 다이얼로그 그림 (자동 반영)

| 파일 | 규격 | 처리 |
|---|---|---|
| `branding/assets/scam-dialog.png` | 720×720 PNG, 투명 배경, 흰 방패+블루 체크+`에이더 원격` 워드마크 | `apply-branding.py` 가 `flutter/assets/scam.png` 로 복사 |

- 다이얼로그 배경이 블루 그라데이션이라 **흰색·연한 파랑 위주**로 그린다. 글자는 흰색 워드마크만.
- 그림 교체 시 `flutter/assets/scam.png` 의 원 업스트림 그림은 절대 남기지 않는다(핑크 `SCAM` 도장).

### 2.4 (선택) 스플래시·브랜딩 이미지

- RustDesk Flutter 앱은 별도 스플래시 설정 파일보다 **앱 시작 화면(서버 연결/메인)** 이 먼저 보인다. 시작 스플래시를 바꾸려면 Android `res/drawable*/launch_background.xml`(있으면)와 `styles.xml` 확인 후 배경 `#EFF6FF` + 중앙 로고 96dp 로 맞춘다. (업스트림 구조 버전별 확인 필요)

## 3. 파일 이름 규칙(권장)

```
branding/assets/
  scam-dialog.png                 # 필수(자동 복사) — 720×720
  app_icon.ico                    # Windows (수동 복사)
  ic_launcher-mdpi.png            # 48
  ic_launcher-hdpi.png            # 72
  ic_launcher-xhdpi.png           # 96
  ic_launcher-xxhdpi.png          # 144
  ic_launcher-xxxhdpi.png         # 192
```

## 4. 브랜딩 자산 체크리스트

- [ ] `scam-dialog.png` 720×720 투명 PNG — 핑크 `SCAM` 도장 없음, `apply-branding.py --check` 통과
- [ ] Windows `app_icon.ico` 멀티 해상도(16~256) 교체
- [ ] Android `mipmap-*` 5밀도 아이콘 교체
- [ ] 아이콘 배경·기호가 `#0B1730`/`#2563EB`/`#FFFFFF` 팔레트 안에 있음
- [ ] 형광 핑크·빨강 경고 일색 사용 안 함
- [ ] 저작권·오픈소스 고지(별도 문서 `AGPL_COMPLIANCE_CHECKLIST.md`) 게시
