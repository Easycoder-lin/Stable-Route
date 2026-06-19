#!/usr/bin/env python
"""Validate final report metadata and claim wording."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROHIBITED = [
    "customers are willing to pay",
    "guaranteed settlement",
    "guaranteed savings",
    "stablecoin is always cheaper",
    "fully compliant",
    "risk-free",
    "real-time",
    "live data",
    "https://github.com/yourname/project",
    "TODO",
    "TBD",
]


def load_config(path: Path) -> dict[str, Any]:
    """Load submission config."""
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def validate_github_url(url: str) -> bool:
    """Return whether a GitHub URL is syntactically valid."""
    return bool(re.match(r"^https://github\.com/[^/\s]+/[^/\s]+/?$", url or ""))


def expected_pdf_name(student_id: str) -> str:
    """Return required PDF filename."""
    return f"{student_id}.pdf"


def scan_text(text: str) -> list[str]:
    """Scan report text for prohibited wording."""
    lower = text.lower()
    return [phrase for phrase in PROHIBITED if phrase.lower() in lower]


def validate_report(config_path: Path, report_path: Path | None = None, strict_metadata: bool = True) -> tuple[bool, list[str], list[str]]:
    """Validate metadata and report wording."""
    config = load_config(config_path)
    errors: list[str] = []
    warnings: list[str] = []
    student_id = (config.get("student", {}) or {}).get("student_id", "")
    github_url = (config.get("repository", {}) or {}).get("github_url", "")
    if strict_metadata and not student_id:
        errors.append("student.student_id is required before generating final PDF")
    if strict_metadata and not github_url:
        errors.append("repository.github_url is required before generating final PDF")
    if github_url and not validate_github_url(github_url):
        errors.append("repository.github_url must be a real GitHub repository URL")
    if report_path and report_path.exists():
        text = report_path.read_text(encoding="utf-8")
        hits = scan_text(text)
        if hits:
            errors.extend(f"prohibited or unsupported wording found: {hit}" for hit in hits)
        if "proxy" not in text.lower():
            errors.append("report must describe willingness to pay as a proxy")
        if "demo" not in text.lower() and "fixture" not in text.lower():
            errors.append("report must label demo or fixture-based results")
    else:
        warnings.append("report source not found; wording scan skipped")
    return not errors, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/submission.yaml")
    parser.add_argument("--report", default="report/generated/final_report.md")
    parser.add_argument("--allow-missing-metadata", action="store_true")
    args = parser.parse_args()
    ok, errors, warnings = validate_report(Path(args.config), Path(args.report), strict_metadata=not args.allow_missing_metadata)
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    print("Report validation:", "PASS" if ok else "FAIL")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
