#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
에이더 원격 (Ader Remote) PC 고객용 초심플 UI · 브랜드 패치 적용 스크립트  v0.1.0
대상: andan77/ader-remote (rustdesk/rustdesk 포크, AGPL-3.0) · Flutter 3.24.5 · RustDesk 1.5.5

무엇을 하나 (2026-12-30 하사원님 확정안):
  A. 고객용 화면 파일 생성
     patches/ader-customer-ui/ader_customer_home_page.dart 템플릿의 자리표시자를
     patches/ader-simple-ui.config.json 값으로 채워
     flutter/lib/desktop/pages/ader_customer_home_page.dart 로 복사.
       - --mode customer : kAderCustomerUi = true  (고객용 초심플 화면)
       - --mode agent    : kAderCustomerUi = false (순정 RustDesk 전체 화면 = 상담원용)
  B. desktop_tab_page.dart : build() 맨 앞에 고객/상담원 게이트 추가 + import
  C. desktop_setting_page.dart : 고객용 설정 탭/항목 제한
       - 탭 숨김: 네트워크 · 디스플레이 · 계정 · 프린터  (고객용에 남는 탭: 일반 · 보안 · 정보)
       - 일반: 오디오 입력 장치만 남김 (서비스/테마/언어/하드웨어 코덱/녹화/기타/MCP/단축키 숨김)
       - 보안: 비밀번호 + 2FA 만 남김 (권한/ID 변경/고급 보안 숨김)
       - 정보: 에이더 원격 버전 + AGPL-3.0 고지 카드로 교체
     (kAderCustomerUi = false 인 상담원용에서는 위 게이트가 모두 꺼져 순정과 동일)
  D. 로고·아이콘 교체 (고객용/상담원용 공통)
       flutter/assets/icon.svg·icon.png·logo*.png, Windows app_icon.ico, 트레이·res 아이콘

사용법:
    python3 patches/apply-simple-ui.py --repo .                  # 설정의 ui_mode(기본 customer)로 적용
    python3 patches/apply-simple-ui.py --repo . --mode customer  # 고객용 초심플 UI
    python3 patches/apply-simple-ui.py --repo . --mode agent     # 상담원용(전체 기능)
    python3 patches/apply-simple-ui.py --repo . --check          # 변경 없이 적용 상태만 확인
    python3 patches/apply-simple-ui.py --repo . --dry-run        # 미리보기(파일을 쓰지 않음)

설계 원칙 (apply-branding.py 와 동일):
- 모든 변경을 메모리에서 먼저 검증한 뒤 한 번에 쓴다.
- 이미 같은 상태면 'already' 로 통과(여러 번 실행해도 안전).
- 예상 앵커가 없거나 여러 곳이면 조용히 넘어가지 않고 실패한다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

# Windows GitHub Actions 콘솔(cp1252)에서 한글 로그 출력 시 UnicodeEncodeError 방지
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

KIT_VERSION = "0.1.0"


class ApplyError(RuntimeError):
    pass


def dart_escape(value: str) -> str:
    """Dart 작은따옴표 문자열 안에 넣을 값 이스케이프."""
    return (
        value.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace("$", "\\$")
        .replace("\r", "")
        .replace("\n", "\\n")
    )


def read_text(path: Path) -> str:
    if not path.is_file():
        raise ApplyError(f"필요한 파일이 없습니다: {path}")
    return path.read_text(encoding="utf-8")


# ---- desktop_setting_page.dart 앵커 (RustDesk 1.5.5 · 2026-12-30 확인) ------

SETTING_IMPORT_ANCHOR = "import 'package:flutter_hbb/desktop/pages/desktop_home_page.dart';\n"

SETTING_TAB_PATCHES = [
    (
        "hide Network tab",
        "    if (!bind.isDisableSettings() &&\n"
        "        bind.mainGetBuildinOption(key: kOptionHideNetworkSetting) != 'Y')\n"
        "      SettingsTabKey.network,\n",
        "    if (!kAderCustomerUi &&\n"
        "        !bind.isDisableSettings() &&\n"
        "        bind.mainGetBuildinOption(key: kOptionHideNetworkSetting) != 'Y')\n"
        "      SettingsTabKey.network,\n",
    ),
    (
        "hide Display tab",
        "    if (!bind.isIncomingOnly()) SettingsTabKey.display,\n",
        "    if (!kAderCustomerUi && !bind.isIncomingOnly()) SettingsTabKey.display,\n",
    ),
    (
        "hide Account tab",
        "    if (!bind.isDisableAccount()) SettingsTabKey.account,\n",
        "    if (!kAderCustomerUi && !bind.isDisableAccount()) SettingsTabKey.account,\n",
    ),
    (
        "hide Printer tab",
        "    if (isWindows &&\n"
        "        !bind.isDisableSettings() &&\n"
        "        bind.mainGetBuildinOption(key: kOptionHideRemotePrinterSetting) != 'Y')\n"
        "      SettingsTabKey.printer,\n",
        "    if (!kAderCustomerUi &&\n"
        "        isWindows &&\n"
        "        !bind.isDisableSettings() &&\n"
        "        bind.mainGetBuildinOption(key: kOptionHideRemotePrinterSetting) != 'Y')\n"
        "      SettingsTabKey.printer,\n",
    ),
]

GENERAL_CHILDREN_OLD = (
    "      children: [\n"
    "        if (!isWeb) service(),\n"
    "        theme(),\n"
    "        _Card(title: 'Language', children: [language()]),\n"
    "        if (!isWeb) hwcodec(),\n"
    "        if (!isWeb) audio(context),\n"
    "        if (!isWeb) record(context),\n"
    "        if (!isWeb) WaylandCard(),\n"
    "        other(),\n"
    "        if (showMcpServer) mcpServer(),\n"
    "        if (!bind.isIncomingOnly()) keyboardShortcuts(),\n"
    "      ],\n"
)
GENERAL_CHILDREN_NEW = (
    "      children: [\n"
    "        if (!kAderCustomerUi) ...[\n"
    "          if (!isWeb) service(),\n"
    "          theme(),\n"
    "          _Card(title: 'Language', children: [language()]),\n"
    "          if (!isWeb) hwcodec(),\n"
    "        ],\n"
    "        if (!isWeb) audio(context),\n"
    "        if (!kAderCustomerUi) ...[\n"
    "          if (!isWeb) record(context),\n"
    "          if (!isWeb) WaylandCard(),\n"
    "          other(),\n"
    "          if (showMcpServer) mcpServer(),\n"
    "          if (!bind.isIncomingOnly()) keyboardShortcuts(),\n"
    "        ],\n"
    "      ],\n"
)

SAFETY_CHILDREN_OLD = (
    "            preventMouseKeyBuilder(\n"
    "              block: locked,\n"
    "              child: Column(children: [\n"
    "                permissions(context),\n"
    "                password(context),\n"
    "                _Card(title: '2FA', children: [tfa()]),\n"
    "                if (!isChangeIdDisabled())\n"
    "                  _Card(title: 'ID', children: [changeId()]),\n"
    "                more(context),\n"
    "              ]),\n"
    "            ),\n"
)
SAFETY_CHILDREN_NEW = (
    "            preventMouseKeyBuilder(\n"
    "              block: locked,\n"
    "              child: Column(children: [\n"
    "                if (!kAderCustomerUi) permissions(context),\n"
    "                password(context),\n"
    "                _Card(title: '2FA', children: [tfa()]),\n"
    "                if (!kAderCustomerUi && !isChangeIdDisabled())\n"
    "                  _Card(title: 'ID', children: [changeId()]),\n"
    "                if (!kAderCustomerUi) more(context),\n"
    "              ]),\n"
    "            ),\n"
)

ABOUT_BUILD_OLD = (
    "class _AboutState extends State<_About> {\n"
    "  @override\n"
    "  Widget build(BuildContext context) {\n"
    "    return futureBuilder(future: () async {\n"
)
ABOUT_BUILD_NEW = (
    "class _AboutState extends State<_About> {\n"
    "  @override\n"
    "  Widget build(BuildContext context) {\n"
    "    if (kAderCustomerUi) {\n"
    "      return const AderCustomerAboutCard();\n"
    "    }\n"
    "    return futureBuilder(future: () async {\n"
)

SETTING_PATCHES = [
    ("general: keep audio input only", GENERAL_CHILDREN_OLD, GENERAL_CHILDREN_NEW),
    ("security: keep password + 2FA only", SAFETY_CHILDREN_OLD, SAFETY_CHILDREN_NEW),
    ("about: ader about card", ABOUT_BUILD_OLD, ABOUT_BUILD_NEW),
]

TAB_IMPORT_ANCHOR = "import 'package:flutter_hbb/desktop/pages/desktop_home_page.dart';\n"
TAB_BUILD_OLD = (
    "  @override\n"
    "  Widget build(BuildContext context) {\n"
    "    final tabWidget = Container(\n"
)
TAB_BUILD_NEW = (
    "  @override\n"
    "  Widget build(BuildContext context) {\n"
    "    if (kAderCustomerUi) {\n"
    "      return AderCustomerGate(agentBuilder: _buildFullUi);\n"
    "    }\n"
    "    return _buildFullUi(context);\n"
    "  }\n"
    "\n"
    "  Widget _buildFullUi(BuildContext context) {\n"
    "    final tabWidget = Container(\n"
)


class Plan:
    def __init__(self, repo: Path, cfg: dict, mode: str, check_only: bool, dry_run: bool):
        self.repo = repo
        self.cfg = cfg
        self.mode = mode
        self.check_only = check_only
        self.dry_run = dry_run
        self.originals: dict[Path, str] = {}
        self.contents: dict[Path, str] = {}
        self.binaries: list[tuple[Path, Path]] = []  # (src, dst)
        self.results: list[dict] = []

    def text(self, rel: str) -> tuple[Path, str]:
        path = self.repo / rel
        if path not in self.contents:
            data = read_text(path)
            self.originals[path] = data
            self.contents[path] = data
        return path, self.contents[path]

    def record(self, rel: str, rule: str, status: str, detail: str = "") -> None:
        self.results.append({"file": rel, "rule": rule, "status": status, "detail": detail})
        mark = {"patched": "PATCH", "already": "OK   ", "skipped": "SKIP "}.get(status, status)
        if self.dry_run and status == "patched":
            mark = "DRY  "
        line = f"[{mark}] {rel} :: {rule}"
        if detail:
            line += f" — {detail}"
        print(line)

    # ---- A) 고객용 화면 Dart 파일 생성 ------------------------------------

    def render_customer_page(self) -> str:
        texts = self.cfg["texts"]
        win = self.cfg["window"]
        template = read_text(self.repo / self.cfg["targets"]["template"])
        customer = self.mode == "customer"
        toggle = bool(self.cfg.get("enable_agent_toggle", False))

        replacements = {
            "__ADER_CUSTOMER_UI__": "true" if customer else "false",
            "__ADER_AGENT_TOGGLE__": "true" if toggle else "false",
            "__ADER_APP_NAME__": dart_escape(texts["app_name"]),
            "__ADER_TAGLINE__": dart_escape(texts["tagline"]),
            "__ADER_ID_LABEL__": dart_escape(texts["id_label"]),
            "__ADER_COPY_LABEL__": dart_escape(texts["copy_label"]),
            "__ADER_COPIED_LABEL__": dart_escape(texts["copied_label"]),
            "__ADER_TOAST_COPIED__": dart_escape(texts["toast_copied"]),
            "__ADER_PW_LABEL__": dart_escape(texts["pw_label"]),
            "__ADER_REFRESH_LABEL__": dart_escape(texts["refresh_label"]),
            "__ADER_REFRESHING_LABEL__": dart_escape(texts["refreshing_label"]),
            "__ADER_HELP_LINE__": dart_escape(texts["help_line"]),
            "__ADER_LEGAL_TEXT__": dart_escape(texts["legal_text"]),
            "__ADER_LEGAL_URL__": dart_escape(texts["legal_url"]),
            "__ADER_SETTINGS_LABEL__": dart_escape(texts["settings_label"]),
            "__ADER_BACK_LABEL__": dart_escape(texts["back_label"]),
            "__ADER_VERSION_LABEL__": dart_escape(texts["version_label"]),
            "__ADER_WINDOW_WIDTH__": f"{float(win['customer']['width']):.1f}",
            "__ADER_WINDOW_HEIGHT__": f"{float(win['customer']['height']):.1f}",
            "__ADER_AGENT_WINDOW_WIDTH__": f"{float(win['agent']['width']):.1f}",
            "__ADER_AGENT_WINDOW_HEIGHT__": f"{float(win['agent']['height']):.1f}",
        }
        out = template
        for key, val in replacements.items():
            out = out.replace(key, val)
        if "__ADER_" in out:
            raise ApplyError("템플릿에 채우지 못한 자리표시자(__ADER_…)가 남았습니다.")
        return out

    def plan_customer_page(self) -> None:
        rel = self.cfg["targets"]["generated"]
        path = self.repo / rel
        generated = self.render_customer_page()
        if path.is_file() and path.read_text(encoding="utf-8") == generated:
            self.record(rel, f"customer page ({self.mode})", "already")
            return
        self.contents[path] = generated
        self.originals.setdefault(path, path.read_text(encoding="utf-8") if path.is_file() else "")
        detail = "생성" if not path.is_file() else "내용 갱신"
        self.record(rel, f"customer page ({self.mode})", "patched", detail)

    # ---- B) desktop_tab_page.dart 게이트 ---------------------------------

    def plan_desktop_tab_page(self) -> None:
        rel = self.cfg["targets"]["gated_file"]
        path, data = self.text(rel)
        import_line = self.cfg["targets"]["import_line"]

        if import_line in data:
            self.record(rel, "import ader_customer_home_page", "already")
        else:
            cnt = data.count(TAB_IMPORT_ANCHOR)
            if cnt != 1:
                raise ApplyError(
                    f"{rel} :: import 앵커가 1곳이어야 하는데 {cnt}곳입니다. "
                    "업스트림 desktop_tab_page.dart 가 바뀌었는지 확인하세요."
                )
            data = data.replace(TAB_IMPORT_ANCHOR, TAB_IMPORT_ANCHOR + import_line + "\n", 1)
            self.contents[path] = data
            self.record(rel, "import ader_customer_home_page", "patched")

        gate_call = "return AderCustomerGate(agentBuilder: _buildFullUi);"
        full_ui = "Widget _buildFullUi(BuildContext context) {"
        if gate_call in data and full_ui in data:
            self.record(rel, "customer gate in build()", "already")
            return
        if gate_call in data or full_ui in data:
            raise ApplyError(
                f"{rel} :: 게이트가 반쯤 적용된 상태입니다. "
                "git checkout -- flutter/lib/desktop/pages/desktop_tab_page.dart 후 다시 적용하세요."
            )
        cnt = data.count(TAB_BUILD_OLD)
        if cnt != 1:
            raise ApplyError(
                f"{rel} :: build() 앵커가 1곳이어야 하는데 {cnt}곳입니다. "
                "업스트림 desktop_tab_page.dart 의 build() 구조가 바뀌었는지 확인하세요."
            )
        data = data.replace(TAB_BUILD_OLD, TAB_BUILD_NEW, 1)
        self.contents[path] = data
        self.record(rel, "customer gate in build()", "patched")

    # ---- C) desktop_setting_page.dart 고객용 탭/항목 제한 -----------------

    def plan_desktop_setting_page(self) -> None:
        rel = self.cfg["targets"]["settings_file"]
        path, data = self.text(rel)
        import_line = self.cfg["targets"]["import_line"]

        if import_line in data:
            self.record(rel, "import ader_customer_home_page", "already")
        else:
            cnt = data.count(SETTING_IMPORT_ANCHOR)
            if cnt != 1:
                raise ApplyError(
                    f"{rel} :: import 앵커가 1곳이어야 하는데 {cnt}곳입니다."
                )
            data = data.replace(SETTING_IMPORT_ANCHOR, SETTING_IMPORT_ANCHOR + import_line + "\n", 1)
            self.contents[path] = data
            self.record(rel, "import ader_customer_home_page", "patched")

        for rule, old, new in SETTING_TAB_PATCHES + SETTING_PATCHES:
            if new in data:
                self.record(rel, rule, "already")
                continue
            cnt = data.count(old)
            if cnt != 1:
                raise ApplyError(
                    f"{rel} :: {rule} — 앵커가 정확히 1곳이어야 하는데 {cnt}곳입니다. "
                    "업스트림 desktop_setting_page.dart 가 바뀌었는지 확인하세요."
                )
            data = data.replace(old, new, 1)
            self.contents[path] = data
            self.record(rel, rule, "patched")

    # ---- D) 로고·아이콘 교체 ----------------------------------------------

    def plan_assets(self) -> None:
        for item in self.cfg.get("assets", []):
            src = self.repo / item["src"]
            dst = self.repo / item["dst"]
            if not src.is_file():
                raise ApplyError(f"로고 에셋이 없습니다: {src}. gen_logo.py 를 먼저 실행하세요.")
            same = dst.is_file() and dst.read_bytes() == src.read_bytes()
            if same:
                self.record(item["dst"], "brand icon", "already")
            else:
                self.binaries.append((src, dst))
                self.record(item["dst"], "brand icon", "patched",
                            f"<- {item['src']} ({hashlib.sha256(src.read_bytes()).hexdigest()[:12]}…)")

    # ---- 실행 ------------------------------------------------------------

    def run(self) -> int:
        self.plan_customer_page()
        self.plan_desktop_tab_page()
        self.plan_desktop_setting_page()
        self.plan_assets()

        changed_text = [p for p in self.contents if self.contents[p] != self.originals.get(p, "")]
        patched = sum(1 for r in self.results if r["status"] == "patched")
        already = sum(1 for r in self.results if r["status"] == "already")
        n_changes = len(changed_text) + len(self.binaries)

        if self.check_only:
            print(
                f"\n[check] mode={self.mode} patched-needed={patched} already={already} "
                f"text-to-change={len(changed_text)} binaries-to-copy={len(self.binaries)}"
            )
            return 0 if patched == 0 else 1

        if self.dry_run:
            print(
                f"\n[dry-run] mode={self.mode} patched-needed={patched} already={already} "
                f"text-to-change={len(changed_text)} binaries-to-copy={len(self.binaries)} "
                "(파일을 쓰지 않았습니다)"
            )
            return 0

        if n_changes == 0:
            print(f"\n이미 모두 적용되어 있습니다. mode={self.mode} (already={already})")
            return 0

        for p in changed_text:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(self.contents[p], encoding="utf-8")
            print(f"[write] {p.relative_to(self.repo)}")
        for src, dst in self.binaries:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(f"[copy ] {dst.relative_to(self.repo)} sha256={hashlib.sha256(dst.read_bytes()).hexdigest()[:12]}…")
        print(
            f"\n완료: mode={self.mode} patched={patched} already={already} "
            f"text={len(changed_text)} binary={len(self.binaries)}"
        )
        return 0


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="에이더 원격 PC 고객용 초심플 UI 패치 v0.1.0")
    ap.add_argument("--repo", default=".", help="RustDesk 포크 루트 (기본: 현재 디렉터리)")
    ap.add_argument(
        "--config",
        default=str(here / "ader-simple-ui.config.json"),
        help="설정 JSON 경로 (기본: patches/ader-simple-ui.config.json)",
    )
    ap.add_argument(
        "--mode",
        choices=["customer", "agent"],
        default=None,
        help="customer=고객용 초심플 UI, agent=상담원용 전체 기능 (기본: 설정의 ui_mode)",
    )
    ap.add_argument("--check", action="store_true", help="변경 없이 적용 상태만 확인 (적용 완료면 exit 0)")
    ap.add_argument("--dry-run", action="store_true", help="미리보기만 하고 파일을 쓰지 않음")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    cfg_path = Path(args.config)
    if not cfg_path.is_absolute():
        cfg_path = (Path.cwd() / cfg_path).resolve()
    if not cfg_path.is_file():
        print(f"[ERROR] 설정 파일이 없습니다: {cfg_path}", file=sys.stderr)
        return 2
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    mode = args.mode or cfg.get("ui_mode", "customer")
    print(f"ader-remote apply-simple-ui v{KIT_VERSION} | repo={repo} | mode={mode} | config={cfg_path.name}")
    try:
        return Plan(repo, cfg, mode, args.check, args.dry_run).run()
    except ApplyError as e:
        print(f"\n[ERROR] {e}", file=sys.stderr)
        print("어떤 파일도 수정하지 않았습니다. 업스트림 버전/패턴을 확인하세요.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
