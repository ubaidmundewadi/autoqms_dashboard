#!/usr/bin/env python3
"""Standalone repository validator for autoqms_dashboard (Python 3.14+)."""

from __future__ import annotations

import json
import py_compile
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "autoqms_dashboard"


def assert_true(condition: bool, message: str) -> None:
	if not condition:
		raise AssertionError(message)


def validate_python_files() -> int:
	ignored_dirs = {".venv", "venv", "__pycache__", ".git", "node_modules"}
	py_files = sorted(
		path for path in ROOT.rglob("*.py") if not any(part in ignored_dirs for part in path.parts)
	)
	for path in py_files:
		py_compile.compile(str(path), doraise=True)
	return len(py_files)


def validate_toml_and_locks() -> None:
	with (ROOT / "pyproject.toml").open("rb") as f:
		pyproject = tomllib.load(f)

	assert_true(
		pyproject["project"]["name"] == "autoqms_dashboard",
		"pyproject.toml project.name must be autoqms_dashboard",
	)
	assert_true(
		"3.14" in pyproject["project"]["requires-python"],
		"pyproject.toml requires-python must target Python 3.14",
	)
	frappe_dep = pyproject["tool"]["bench"]["frappe-dependencies"]["frappe"]
	assert_true("16.63.1" in frappe_dep, "pyproject.toml must pin Frappe 16.63.1")

	lock = json.loads((ROOT / "frappe-version.lock.json").read_text(encoding="utf-8"))
	assert_true(lock["frappe"]["pinned_version"] == "16.63.1", "Lockfile must pin 16.63.1")
	assert_true(lock["frappe"]["git_tag"] == "v16.63.1", "Lockfile must pin v16.63.1 tag")

	apps = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))
	assert_true(apps[0]["branch"] == "v16.63.1", "apps.json must pin v16.63.1")


def validate_json_metadata() -> int:
	json_files = sorted(APP_DIR.rglob("*.json"))
	assert_true(len(json_files) > 0, "Expected JSON metadata files inside autoqms_dashboard/")

	for path in json_files:
		data = json.loads(path.read_text(encoding="utf-8"))
		doctype = data.get("doctype")
		assert_true(bool(doctype), f"Missing 'doctype' in {path}")

		if doctype == "DocType":
			field_order = data.get("field_order", [])
			fields = [fld["fieldname"] for fld in data.get("fields", [])]
			assert_true(
				field_order == fields,
				f"field_order mismatch in {path}: {set(field_order) ^ set(fields)}",
			)
			assert_true(len(data.get("permissions", [])) >= 1, f"Missing permissions in {path}")

		if doctype == "Workspace":
			content_blocks = json.loads(data["content"])
			assert_true(isinstance(content_blocks, list) and len(content_blocks) > 0, f"Empty content in {path}")

		if doctype == "Workspace Sidebar":
			assert_true(len(data.get("sidebar_items", [])) > 0, f"Empty sidebar_items in {path}")

		if doctype == "Sidebar":
			assert_true(len(data.get("items", [])) > 0, f"Empty items in {path}")

	return len(json_files)


def validate_js_files() -> int:
	node_bin = "/opt/homebrew/opt/node@24/bin/node"
	if not Path(node_bin).exists():
		node_bin = "node"
	js_files = sorted(APP_DIR.rglob("*.js"))
	for path in js_files:
		proc = subprocess.run([node_bin, "--check", str(path)], capture_output=True, text=True)
		assert_true(proc.returncode == 0, f"JS syntax error in {path}: {proc.stderr}")
	return len(js_files)


def main() -> int:
	assert_true(sys.version_info >= (3, 14), f"Expected Python 3.14+, got {sys.version}")
	py_count = validate_python_files()
	validate_toml_and_locks()
	json_count = validate_json_metadata()
	js_count = validate_js_files()
	print(
		f"Validation passed (Python {sys.version.split()[0]}): "
		f"{py_count} Python files, {json_count} JSON files, {js_count} JS files."
	)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
