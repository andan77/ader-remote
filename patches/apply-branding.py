#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
에이더 원격 (Ader Remote) 브랜드 클라이언트 패치 적용 스크립트  v0.1.0
대상: rustdesk/rustdesk 포크 (AGPL-3.0). 업스트림 master 1.5.5 기준으로 패턴을 검증했다(2026-12-30).

사용법:
    python3 patches/apply-branding.py                 # 현재 디렉터리(포크 루트)에 패치 적용
    python3 patches/apply-branding.py --repo .        # 포크 루트 지정
    python3 patches/apply-branding.py --check         # 변경 없이 적용 상태만 확인 (모두 적용됐으면 exit 0)
    python3 patches/apply-branding.py --config patches/ader-branding.config.json

설계 원칙:
- 모든 변경은 "먼저 메모리에서 전부 검증한 뒤 한 번에 파일에 쓴다" (일부만 패치된 상태를 남기지 않는다).
- 이미 적용된 값이면 'already'로 통과(재실행 가능). 예상 패턴이 없으면 그 파일·규칙을 지목하고 중단한다.
- 업스트림 코드가 바뀌어 패턴이 달라지면 조용히 넘어가지 않고 실패한다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

# Windows GitHub Actions cp1252 콘솔에서 한글 로그 출력 시 UnicodeEncodeError 방지
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

KIT_VERSION = "0.1.0"


class ApplyError(RuntimeError):
    pass


def rust_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def read_text(path: Path) -> str:
    if not path.is_file():
        raise ApplyError(f"필요한 파일이 없습니다: {path}")
    return path.read_text(encoding="utf-8")


class Plan:
    """파일별 변경안을 모아 두었다가 마지막에 커밋한다."""

    def __init__(self, repo: Path, check_only: bool):
        self.repo = repo
        self.check_only = check_only
        self.originals: dict[Path, str] = {}
        self.contents: dict[Path, str] = {}
        self.results: list[dict] = []
        self.binary_copies: list[tuple[Path, Path]] = []

    def text(self, rel: str) -> tuple[Path, str]:
        path = self.repo / rel
        if path not in self.contents:
            data = read_text(path)
            self.originals[path] = data
            self.contents[path] = data
        return path, self.contents[path]

    def set_text(self, path: Path, new: str) -> None:
        self.contents[path] = new

    def record(self, rel: str, rule: str, status: str, detail: str = "") -> None:
        self.results.append(
            {"file": rel, "rule": rule, "status": status, "detail": detail}
        )
        mark = {"patched": "PATCH", "already": "OK   ", "skipped": "SKIP "}.get(
            status, status
        )
        line = f"[{mark}] {rel} :: {rule}"
        if detail:
            line += f" — {detail}"
        print(line)

    # ---- 개별 패치 규칙 -------------------------------------------------

    def sub_once(
        self, rel: str, rule: str, pattern: str, repl, flags: int = 0
    ) -> None:
        """정규식이 정확히 1곳 일치하면 치환. repl는 문자열 또는 콜백."""
        path, data = self.text(rel)
        matches = list(re.finditer(pattern, data, flags))
        if len(matches) != 1:
            raise ApplyError(
                f"{rel} :: {rule} — 패턴이 정확히 1곳이어야 하는데 {len(matches)}곳 일치. "
                f"업스트림 변경 여부를 확인하세요. pattern={pattern!r}"
            )
        new = re.sub(pattern, repl, data, count=1, flags=flags)
        if new == data:
            self.record(rel, rule, "already")
        else:
            self.set_text(path, new)
            self.record(rel, rule, "patched")

    def patch_hbb_config(self, cfg: dict) -> None:
        rel = "libs/hbb_common/src/config.rs"
        server = cfg["server"]
        path, data = self.text(rel)

        # 1) RENDEZVOUS_SERVERS 상수
        servers = server["rendezvous_servers_const"]
        arr = ", ".join(f'"{rust_escape(s)}"' for s in servers)
        target = f"pub const RENDEZVOUS_SERVERS: &[&str] = &[{arr}];"
        m = re.search(r"pub const RENDEZVOUS_SERVERS\s*:\s*&\[&str\]\s*=\s*&\[[^\]]*\];", data)
        if not m:
            raise ApplyError(
                f"{rel} :: RENDEZVOUS_SERVERS — 상수를 찾지 못했습니다. "
                "업스트림에서 서버 기본값 구조가 바뀌었을 수 있습니다."
            )
        if m.group(0) == target:
            self.record(rel, "RENDEZVOUS_SERVERS", "already")
        else:
            self.set_text(path, data[: m.start()] + target + data[m.end() :])
            data = self.contents[path]
            self.record(rel, "RENDEZVOUS_SERVERS", "patched", ", ".join(servers))

        # 2) RS_PUB_KEY 상수
        key = server["rs_pub_key"]
        target = f'pub const RS_PUB_KEY: &str = "{rust_escape(key)}";'
        m = re.search(r'pub const RS_PUB_KEY\s*:\s*&str\s*=\s*"[^"]*";', data)
        if not m:
            raise ApplyError(
                f"{rel} :: RS_PUB_KEY — 상수를 찾지 못했습니다. 업스트림 구조를 확인하세요."
            )
        if m.group(0) == target:
            self.record(rel, "RS_PUB_KEY", "already")
        else:
            self.set_text(path, data[: m.start()] + target + data[m.end() :])
            data = self.contents[path]
            self.record(rel, "RS_PUB_KEY", "patched", "remote.ader.co.kr 공개키")

        # 3) (선택) 내부 APP_NAME 기본값
        app = cfg["app"]
        if app.get("patch_internal_app_name"):
            name = app["internal_app_name"]
            target = f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{rust_escape(name)}".to_owned());'
            m = re.search(
                r'pub static ref APP_NAME:\s*RwLock<String>\s*=\s*RwLock::new\("[^"]*"\.to_owned\(\)\);',
                data,
            )
            if not m:
                raise ApplyError(f"{rel} :: APP_NAME — 선언을 찾지 못했습니다.")
            if m.group(0) == target:
                self.record(rel, "APP_NAME", "already")
            else:
                self.set_text(path, data[: m.start()] + target + data[m.end() :])
                self.record(rel, "APP_NAME", "patched", name)
        else:
            self.record(rel, "APP_NAME", "skipped", "patch_internal_app_name=false")

    def patch_api_server(self, cfg: dict) -> None:
        rel = "src/common.rs"
        api = cfg["server"]["api_server"]
        old_q = '"https://admin.rustdesk.com".to_owned()'
        new_q = f'"{rust_escape(api)}".to_owned()'
        path, data = self.text(rel)
        # get_api_server_ 함수 본문만 떼어내 그 안의 마지막 기본 반환값을 바꾼다.
        head = re.search(r'fn get_api_server_\(api: String, custom: String\) -> String \{', data)
        if not head:
            raise ApplyError(
                f"{rel} :: API_SERVER fallback — get_api_server_ 함수 선언을 찾지 못했습니다."
            )
        end = data.find("\n}\n", head.end())
        if end < 0:
            raise ApplyError(f"{rel} :: API_SERVER fallback — 함수 끝을 찾지 못했습니다.")
        block = data[head.start() : end + 2]
        if old_q in block:
            if block.count(old_q) != 1:
                raise ApplyError(
                    f"{rel} :: API_SERVER fallback — 기존 기본값이 {block.count(old_q)}곳입니다."
                )
            new_block = block.replace(old_q, new_q, 1)
            self.set_text(path, data[: head.start()] + new_block + data[end + 2 :])
            self.record(rel, "API_SERVER fallback", "patched", api)
        elif new_q in block:
            self.record(rel, "API_SERVER fallback", "already")
        else:
            raise ApplyError(
                f"{rel} :: API_SERVER fallback — get_api_server_ 안에 기본 반환값(" 
                f"{old_q} 또는 {new_q})이 없습니다. 업스트림 변경을 확인하세요."
            )

    def patch_scam_dialog_dart(self, cfg: dict) -> None:
        rel = "flutter/lib/mobile/pages/server_page.dart"
        sc = cfg["scam_dialog"]
        path, data = self.text(rel)

        top = sc["gradient_color_top_right"]
        bottom = sc["gradient_color_bottom_left"]
        for old, new, label in (
            ("Color(0xffe242bc)", f"Color({top})", "gradient top-right"),
            ("Color(0xfff4727c)", f"Color({bottom})", "gradient bottom-left"),
        ):
            count = data.count(old)
            if count == 0 and new in data:
                self.record(rel, label, "already")
            elif count == 1:
                data = data.replace(old, new)
                self.set_text(path, data)
                self.record(rel, label, "patched")
            else:
                raise ApplyError(
                    f"{rel} :: {label} — '{old}' 가 {count}곳 있어 1곳 치환을 보장할 수 없습니다."
                )

        # 헤더 라벨: translate("Warning") → translate("ader_scam_header")
        hk = sc["header_key"]
        old_s = 'translate("Warning"),'
        new_s = f'translate("{hk}"),'
        count = data.count(old_s)
        if count == 0 and new_s in data:
            self.record(rel, "header label", "already")
        elif count == 1:
            data = data.replace(old_s, new_s)
            self.set_text(path, data)
            self.record(rel, "header label", "patched", hk)
        else:
            raise ApplyError(
                f"{rel} :: header label — '{old_s}' 가 {count}곳 있습니다."
            )

    def patch_lang(self, rel: str, strings: dict) -> None:
        path, data = self.text(rel)
        for key in ("scam_title", "scam_text1", "scam_text2"):
            if key not in strings:
                raise ApplyError(f"{rel} :: 설정에 '{key}' 문구가 없습니다.")
            val = rust_escape(strings[key])
            pat = re.compile(r'(\("' + re.escape(key) + r'",\s*")[^"]*("\),)')
            m = pat.search(data)
            if not m:
                raise ApplyError(
                    f"{rel} :: {key} — 언어 파일에서 키를 찾지 못했습니다."
                )
            if m.group(1) + val + m.group(2) == m.group(0):
                self.record(rel, key, "already")
                continue
            data = data[: m.start()] + m.group(1) + val + m.group(2) + data[m.end() :]
            self.set_text(path, data)
            self.record(rel, key, "patched")

        # 헤더 키를 scam_title 앞에 추가
        hk = strings.get("ader_scam_header")
        if hk:
            has = re.search(r'\("' + re.escape("ader_scam_header") + r'",\s*"[^"]*"\),', data)
            line_re = re.compile(r'(^[ \t]*)\(\s*"scam_title",', re.M)
            lm = line_re.search(data)
            if not lm:
                raise ApplyError(f"{rel} :: ader_scam_header — scam_title 줄을 찾지 못했습니다.")
            if has:
                if has.group(0) == f'("ader_scam_header", "{rust_escape(hk)}"),':
                    self.record(rel, "ader_scam_header", "already")
                else:
                    data = (
                        data[: has.start()]
                        + f'("ader_scam_header", "{rust_escape(hk)}"),'
                        + data[has.end() :]
                    )
                    self.set_text(path, data)
                    self.record(rel, "ader_scam_header", "patched")
            else:
                indent = lm.group(1)
                insert = f'{indent}("ader_scam_header", "{rust_escape(hk)}"),\n'
                data = data[: lm.start()] + insert + data[lm.start() :]
                self.set_text(path, data)
                self.record(rel, "ader_scam_header", "patched")

    def patch_android(self, cfg: dict) -> None:
        app = cfg["app"]

        # 1) applicationId
        rel = "flutter/android/app/build.gradle"
        path, data = self.text(rel)
        pkg = app["android_application_id"]
        m = re.search(r'applicationId\s+"[^"]+"', data)
        if not m:
            raise ApplyError(f"{rel} :: applicationId 를 찾지 못했습니다.")
        target = f'applicationId "{pkg}"'
        if m.group(0) == target:
            self.record(rel, "applicationId", "already", pkg)
        else:
            self.set_text(path, data[: m.start()] + target + data[m.end() :])
            self.record(rel, "applicationId", "patched", pkg)

        # 2) AndroidManifest.xml 라벨 2곳
        rel = "flutter/android/app/src/main/AndroidManifest.xml"
        path, data = self.text(rel)
        for old, new, label in (
            ('android:label="RustDesk"', f'android:label="{app["android_label"]}"', "label"),
            (
                'android:label="RustDesk Input"',
                f'android:label="{app["android_input_label"]}"',
                "input label",
            ),
        ):
            c = data.count(old)
            if c == 0 and new in data:
                self.record(rel, label, "already")
            elif c == 1:
                data = data.replace(old, new)
                self.set_text(path, data)
                self.record(rel, label, "patched")
            else:
                raise ApplyError(f"{rel} :: {label} — '{old}' 가 {c}곳입니다.")

        # 3) strings.xml
        rel = "flutter/android/app/src/main/res/values/strings.xml"
        path, data = self.text(rel)
        old_app = "<string name=\"app_name\">RustDesk</string>"
        new_app = f'<string name="app_name">{app["android_label"]}</string>'
        c = data.count(old_app)
        if c == 0 and new_app in data:
            self.record(rel, "app_name", "already")
        elif c == 1:
            data = data.replace(old_app, new_app)
            self.set_text(path, data)
            self.record(rel, "app_name", "patched")
        else:
            raise ApplyError(f"{rel} :: app_name — 기대 패턴 {c}곳.")

        m = re.search(
            r'(<string name="accessibility_service_description">)[^<]*(</string>)', data
        )
        if not m:
            raise ApplyError(f"{rel} :: accessibility_service_description 를 찾지 못했습니다.")
        desc = app["android_accessibility_description_ko"]
        target = m.group(1) + desc + m.group(2)
        if m.group(0) == target:
            self.record(rel, "accessibility description", "already")
        else:
            data = data[: m.start()] + target + data[m.end() :]
            self.set_text(path, data)
            self.record(rel, "accessibility description", "patched")

    def patch_windows(self, cfg: dict) -> None:
        rel = "flutter/windows/runner/Runner.rc"
        path, data = self.text(rel)
        app = cfg["app"]
        pairs = (
            (
                r'VALUE "FileDescription", "[^"]*" "\\0"',
                f'VALUE "FileDescription", "{app["windows_file_description"]}" "\\0"',
                "FileDescription",
            ),
            (
                r'VALUE "ProductName", "[^"]*" "\\0"',
                f'VALUE "ProductName", "{app["windows_product_name"]}" "\\0"',
                "ProductName",
            ),
        )
        for pat, target, label in pairs:
            m = re.search(pat, data)
            if not m:
                raise ApplyError(f"{rel} :: {label} — 값을 찾지 못했습니다.")
            if m.group(0) == target:
                self.record(rel, label, "already")
            else:
                data = data[: m.start()] + target + data[m.end() :]
                self.set_text(path, data)
                self.record(rel, label, "patched")

    def plan_scam_image(self, cfg: dict) -> None:
        sc = cfg["scam_dialog"]
        if not sc.get("replace_scam_image"):
            self.record("flutter/assets/scam.png", "scam image", "skipped", "설정 비활성")
            return
        src = self.repo / sc["scam_image_source"]
        dst = self.repo / "flutter/assets/scam.png"
        if not src.is_file():
            raise ApplyError(
                f"scam 이미지 원본이 없습니다: {src}. "
                "Kit의 branding/assets/scam-dialog.png 를 같은 경로에 두세요."
            )
        if dst.is_file() and dst.read_bytes() == src.read_bytes():
            self.record("flutter/assets/scam.png", "scam image", "already")
        else:
            self.binary_copies.append((src, dst))
            self.record("flutter/assets/scam.png", "scam image", "patched")

    # ---- 실행 -----------------------------------------------------------

    def run(self, cfg: dict) -> int:
        self.patch_hbb_config(cfg)
        self.patch_api_server(cfg)
        self.patch_scam_dialog_dart(cfg)
        self.patch_lang("src/lang/ko.rs", cfg["scam_dialog"]["ko"])
        self.patch_lang("src/lang/en.rs", cfg["scam_dialog"]["en"])
        self.patch_android(cfg)
        self.patch_windows(cfg)
        self.plan_scam_image(cfg)

        changed_text = [
            p for p in self.contents if self.contents[p] != self.originals[p]
        ]
        patched = sum(1 for r in self.results if r["status"] == "patched")
        already = sum(1 for r in self.results if r["status"] == "already")
        skipped = sum(1 for r in self.results if r["status"] == "skipped")

        if self.check_only:
            print(
                f"\n[check] patched-needed={patched} already={already} skipped={skipped} "
                f"text-files-to-change={len(changed_text)} binaries-to-copy={len(self.binary_copies)}"
            )
            return 0 if patched == 0 else 1

        if not changed_text and not self.binary_copies:
            print(f"\n이미 모두 적용되어 있습니다. (already={already}, skipped={skipped})")
            return 0

        for p in changed_text:
            p.write_text(self.contents[p], encoding="utf-8")
            print(f"[write] {p.relative_to(self.repo)}")
        for src, dst in self.binary_copies:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            print(
                f"[copy ] {dst.relative_to(self.repo)} "
                f"sha256={hashlib.sha256(dst.read_bytes()).hexdigest()[:16]}…"
            )
        print(
            f"\n완료: patched={patched} already={already} skipped={skipped} "
            f"text={len(changed_text)} binary={len(self.binary_copies)}"
        )
        return 0


def main() -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="에이더 원격 브랜드 클라이언트 패치 v0.1.0")
    ap.add_argument("--repo", default=".", help="RustDesk 포크 루트 (기본: 현재 디렉터리)")
    ap.add_argument(
        "--config",
        default=str(here / "ader-branding.config.json"),
        help="브랜딩 설정 JSON 경로",
    )
    ap.add_argument("--check", action="store_true", help="변경 없이 적용 상태만 확인")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    cfg_path = Path(args.config)
    if not cfg_path.is_absolute():
        cfg_path = (Path.cwd() / cfg_path).resolve()
    if not cfg_path.is_file():
        print(f"[ERROR] 설정 파일이 없습니다: {cfg_path}", file=sys.stderr)
        return 2
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    print(f"ader-remote apply-branding v{KIT_VERSION} | repo={repo} | config={cfg_path.name}")
    try:
        return Plan(repo, args.check).run(cfg)
    except ApplyError as e:
        print(f"\n[ERROR] {e}", file=sys.stderr)
        print("어떤 파일도 수정하지 않았습니다. 업스트림 버전/패턴을 확인하세요.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
