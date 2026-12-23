#!/usr/bin/env python3
"""从 build_fabric.yml 与 support_version.txt 自动同步 Issue 模板的 mc-version 下拉选项。"""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_FILE = ROOT / ".github" / "workflows" / "build_fabric.yml"
TEMPLATES = [
    ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report_zh.yml",
    ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report_en.yml",
]

LEGACY_UPSTREAM_OPTIONS = [
    "1.21.9/1.21.10",
    "1.21.6/1.21.7/1.21.8",
    "1.21.5",
    "1.21.4",
    "1.21.2/1.21.3",
    "1.21.0/1.21.1",
    "1.20.5/1.20.6",
    "1.20.3/1.20.4",
    "1.20/1.20.1/1.20.2",
    "1.19.3/1.19.4",
    "1.19.1/1.19.2",
    "1.19",
    "1.18.x",
    "1.17.x",
    "1.16.x",
]


def parse_version_key(version_label: str) -> tuple[int, ...]:
    first = version_label.split("/")[0]
    return tuple(int(part) for part in re.findall(r"\d+", first))


def read_support_label(mc_version: str) -> str:
    support_file = ROOT / "fabric" / f"fabric-{mc_version}" / "support_version.txt"
    if not support_file.is_file():
        return mc_version
    raw = support_file.read_text(encoding="utf-8").strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return "/".join(parts) if parts else mc_version


def collect_active_options() -> list[str]:
    workflow_text = WORKFLOW_FILE.read_text(encoding="utf-8")
    fabric_versions = re.findall(r'-\s*minecraft:\s*"([^"]+)"', workflow_text)
    labels = [read_support_label(v) for v in fabric_versions]
    if (ROOT / "legacy" / "forge-1.7.10").is_dir() and "1.7.10" not in labels:
        labels.append("1.7.10")
    labels.sort(key=parse_version_key, reverse=True)
    return labels


def sync_template(path: Path, options: list[str]) -> bool:
    content = path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(id:\s*mc-version\b.*?options:\n)((?:\s*-\s*\"[^\"]+\"\n?)+)",
        re.DOTALL,
    )
    match = pattern.search(content)
    if not match:
        raise ValueError(f"未在 {path} 中找到 mc-version 下拉框 options 区块")

    options_block = "".join(f'         - "{opt}"\n' for opt in options)
    new_content = content[: match.start(2)] + options_block + content[match.end(2) :]
    if new_content == content:
        return False
    path.write_text(new_content, encoding="utf-8")
    return True


def main() -> None:
    active = collect_active_options()
    merged: list[str] = []
    for opt in active + LEGACY_UPSTREAM_OPTIONS:
        if opt not in merged:
            merged.append(opt)

    changed = False
    for template in TEMPLATES:
        if sync_template(template, merged):
            print(f"Updated: {template.relative_to(ROOT)}")
            changed = True
    if not changed:
        print("Issue templates already up to date.")


if __name__ == "__main__":
    main()
