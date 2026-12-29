# AGPL-3.0 준수 체크리스트 — 에이더 원격 브랜드 클라이언트 v0.1.0

> 이 문서는 실무 체크리스트이며 **법률 자문이 아니다**. 배포 전 최종 판단은 필요 시 전문가 확인을 받는다.
> 기준: RustDesk 클라이언트 `rustdesk/rustdesk` 및 서버 OSS(`hbbs`/`hbbr`, `rustdesk/rustdesk-server`) = **AGPL-3.0**. `lejianwen/rustdesk-api` = MIT(별도 확인).

## 0. 한 줄 요약

- **수정한 RustDesk 클라이언트(`.exe`/`.apk`)를 고객에게 배포하면, 그 수정 소스 전체를 AGPL-3.0으로 공개**해야 한다.
- **우리가 별도로 만든 서비스**(안내 페이지, `hcp` 콘솔, 고객 포털, 결제, `remote.ader.co.kr` 웹 관리 화면 등)는 RustDesk 파생물이 아니면 **비공개로 둘 수 있다**.
- 서버 OSS(`hbbs`/`hbbr`)는 **수정하지 않았으면** 업스트림 소스 링크로 충분하고, 수정했다면 수정본 소스를 네트워크 이용자에게 제공해야 한다(AGPL §13).

---

## 1. 배포 전 체크리스트

### A. 클라이언트(우리가 수정·배포하는 `.exe` / `.apk`)

- [ ] **수정 소스 공개 위치**가 있다 — 예: GitHub 공개 포크 `https://github.com/<org>/ader-remote-client` (브랜치·태그 예: `ader-v0.1.0`). 저장소에는 최소한 다음이 들어간다:
  - [ ] 업스트림 RustDesk 소스(포크) + `libs/hbb_common` 서브모듈 커밋 고정
  - [ ] 우리 패치: `patches/ader-branding.config.json`, `patches/apply-branding.py`
  - [ ] 빌드 워크플로: `.github/workflows/build-ader-remote.yml`
  - [ ] 브랜딩 자산: `branding/` (교체한 `scam.png` 포함)
  - [ ] `LICENSE`(AGPL-3.0 원문) 유지
- [ ] **배포본 버전 = 공개 태그**를 1:1로 맞춘다 (배포한 `.exe`/`.apk`가 어느 태그에서 나왔는지 기록).
- [ ] **저작권·라이선스 표기 유지** — `flutter/windows/runner/Runner.rc` 의 `CompanyName`/`LegalCopyright` 등 업스트림 표기를 지우거나 바꾸지 않는다.
- [ ] **수정 소스 제공 방법**을 다운로드 페이지·앱 정보에 적는다 (아래 2장 고지 문구).
- [ ] 비공개 포크로 운영할 경우: **서면 소스 제공 절차**(요청 창구·이메일, 요청 시 해당 배포본 소스 제공)를 마련하고, 비용은 "실제 복제·전송 비용"을 넘지 않게 안내한다.
- [ ] 소스 요청은 **배포 기간 동안 + 배포 종료 후 최소 3년** 유지하는 것을 권장(AGPL §6 취지).

### B. 서버 (`hbbs` / `hbbr`, `remote.ader.co.kr`)

- [ ] 서버 바이너리·설정을 **수정하지 않았는지** 확인했다. 수정하지 않았으면 업스트림 소스 링크(`rustdesk/rustdesk-server`) + 우리 `docker-compose.yml` 설정을 공개하면 충분하다.
- [ ] 만약 서버를 수정(패치·포크)했다면: **그 수정본 소스와 빌드 방법**도 공개하고, 네트워크 사용자가 받을 수 있게 한다(AGPL §13).
- [ ] `lejianwen/rustdesk-api` 라이선스(MIT 추정) 원문과 저작권 표기를 확인해 고지에 포함한다.
- [ ] 우리가 작성한 `nginx` 설정·`public/index.html` 안내 페이지는 별도 저작물로 비공개 가능(고지에 "RustDesk는 AGPL-3.0이며 에이더AI랩 안내 페이지는 별도"라고 구분).

### C. 별도 자체 서비스(비공개 가능 범위)

- [ ] `hcp.ader.co.kr`·`work.ader.co.kr`·고객 포털·결제·상담 이력·만료 알림·무통장 입금 안내 → **RustDesk 코드를 포함하지 않는 별도 서비스**라 비공개 유지.
- [ ] 단, RustDesk 클라이언트 소스나 `lejianwen/rustdesk-api` 코드를 복사해 재사용했다면 그 부분은 해당 라이선스를 따른다. (현재 v0.1.0·2단계 계획은 **연동만** 하지 코드 복사 없음 → 확인 필요)

---

## 2. 고지 문구 예시 (복사해 안내 페이지·앱 정보에 붙여넣기)

### 2.1 다운로드 페이지 / 앱 정보란

**한국어**

> **오픈소스 고지 — 에이더 원격 (Ader Remote)**
> 이 앱은 **RustDesk**(Copyright © Purslane Tech Pte. Ltd., AGPL-3.0)를 에이더AI랩이 수정한 빌드입니다.
> - 수정 소스 및 빌드 방법: `https://github.com/<org>/ader-remote-client` (태그 `ader-v0.1.0`)
> - 사용 라이선스: GNU Affero General Public License v3.0 (AGPL-3.0) — `https://www.gnu.org/licenses/agpl-3.0.html`
> - 포함된 컴포넌트: RustDesk Client (AGPL-3.0), RustDesk Server OSS `hbbs`/`hbbr` (AGPL-3.0), `lejianwen/rustdesk-api` (라이선스 원문 참조)
> - 이 앱은 서버 주소 `remote.ader.co.kr` 로 연결되도록 설정되어 있으며, 연결·제어는 모두 고객의 요청과 동의가 있을 때만 진행합니다.
> - 수정 소스는 언제든 위 저장소에서 받을 수 있으며, 요청 시(이메일)에도 제공합니다.

**English**

> **Open Source Notice — Ader Remote**
> This app is a modified build of **RustDesk** (Copyright © Purslane Tech Pte. Ltd., licensed under AGPL-3.0), modified by Ader AI Lab.
> Corresponding source and build instructions: `https://github.com/<org>/ader-remote-client` (tag `ader-v0.1.0`), licensed under GNU AGPL v3.0. Includes RustDesk Client (AGPL-3.0), RustDesk Server OSS hbbs/hbbr (AGPL-3.0), and `lejianwen/rustdesk-api` (see its license).

### 2.2 앱 "정보 / 라이선스" 화면(가능하면)

- 앱 버전 옆에 `오픈소스: RustDesk (AGPL-3.0) 수정본 · 소스 보기` 링크 1줄을 넣는다.

### 2.3 서버(네트워크 서비스) 고지

> 이 원격 지원 서버는 **RustDesk Server OSS**(AGPL-3.0)와 `lejianwen/rustdesk-api`(별도 라이선스)를 사용합니다. 서버 소스: `https://github.com/rustdesk/rustdesk-server` · `https://github.com/lejianwen/rustdesk-api`. 에이더AI랩 콘솔·안내 페이지·고객 관리는 별도 저작물입니다.

---

## 3. 흔한 실수

| 실수 | 왜 문제인가 |
|---|---|
| 포크를 비공개로 두고 "소스 요청 시 제공" 절차 없이 배포 | 수정 소스 공개 의무 위반 |
| `Runner.rc` 의 `LegalCopyright`·`CompanyName` 삭제 | 업스트림 저작권 표기 제거 → 라이선스 위반 |
| SCAM 경고 다이얼로그를 "브랜딩"이라며 통째로 삭제 | 라이선스와 별개로 **사용자 보호·책임 범위 훼손** — 이 키트는 금지 |
| 서버를 패치해서 운영하면서 수정본 소스 미공개 | AGPL §13 위반 |
| `rustdesk-api` 를 RustDesk 파생물로 착각하거나, 반대로 클라이언트 소스 재사용 | 라이선스 범위 구분 필요 |
| 빌드에 쓴 키스토어·비밀번호를 공개 저장소에 커밋 | 보안 사고(AGPL와 별개) |

---

## 4. 배포 직전 최종 확인 (사본 서명)

| 확인 | 담당 | 날짜 | 결과 |
|---|---|---|---|
| 공개 저장소·태그에 수정 소스·패치·워크플로가 다 올라가 있음 | | | ☐ |
| 다운로드 페이지에 고지·소스 링크 게시 | | | ☐ |
| 배포 파일 SHA-256 기록·공지 | | | ☐ |
| `Runner.rc` 저작권 표기 유지 확인 | | | ☐ |
| 서버 OSS 수정 여부 확인(미수정 = 업스트림 링크) | | | ☐ |
| 비공개 포크일 경우 소스 요청 창구·절차 문서화 | | | ☐ |
