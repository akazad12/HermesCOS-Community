"""Fail on files outside the export allowlist, sensitive patterns or nonstdlib Python imports."""
import ast
import ipaddress
import os
from pathlib import Path
import re
import sys
import tomllib

root = Path(__file__).resolve().parents[1]
allow = set((root / "tools/export-allowlist.txt").read_text().splitlines())
denied = re.compile(
    r"/(?:Users|home|Volumes)/[^\s/]+|\.ts\.net\b|"
    r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b|"
    r"-----BEGIN (?:[^-]*PRIVATE KEY|CERTIFICATE)-----|"
    r"\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)\w{16,}|"
    r"\b[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\b"
)
v4 = re.compile(r"(?<![\w.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![\w.])")
actual = set()
issues = []
for directory, subdirs, files in os.walk(root):
    if Path(directory) == root and ".git" in subdirs:
        subdirs.remove(".git")
    for name in subdirs + files:
        if (Path(directory) / name).is_symlink():
            issues.append(f"Unexpected symlink at {Path(directory).relative_to(root) / name}")
    for name in files:
        path = Path(directory) / name
        rel = path.relative_to(root).as_posix()
        actual.add(rel)
        if rel not in allow or path.is_symlink() or not path.is_file():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeError:
            issues.append(f"Nontext file {rel}")
            continue
        if "\0" in content:
            issues.append(f"Binary bytes in {rel}")
        if denied.search(content):
            issues.append(f"Sensitive pattern in {rel}")
        for value in v4.findall(content):
            try:
                address = ipaddress.IPv4Address(value)
            except ValueError:
                continue
            if str(address) != "127.0.0.1":
                issues.append(f"Unexpected address in {rel}")
        if path.suffix == ".py":
            for node in ast.walk(ast.parse(content, filename=rel)):
                modules = []
                if isinstance(node, ast.Import):
                    modules = [item.name for item in node.names]
                if isinstance(node, ast.ImportFrom) and node.level == 0:
                    modules = [node.module]
                for module in modules:
                    if module.split(".")[0] not in sys.stdlib_module_names | {"hermes_community"}:
                        issues.append(f"Unexpected dependency in {rel}")
for path in sorted(allow - actual):
    issues.append(f"Missing allowlisted file {path}")
for path in sorted(actual - allow):
    issues.append(f"Unexpected file {path}")
project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
if project["dependencies"]:
    issues.append("Unexpected third-party runtime dependency")
if issues:
    sys.exit("\n".join(issues))
print(f"PASS {len(actual)} allowlisted text files and zero third-party runtime dependencies")
