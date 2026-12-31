#!/usr/bin/env python3
"""Validate Unraid Community Apps profile and Docker template XML files."""

from __future__ import annotations

import pathlib
import re
import sys
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_BASE = "https://raw.githubusercontent.com/hononeko/unraid-templates/main/"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
HTML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
WEBUI_PORT_RE = re.compile(r"\[PORT:(\d+)\]")
RESTART_FLAG_RE = re.compile(r"(^|\s)--restart(\s|=|$)")

VALID_CONFIG_TYPES = {"Port", "Path", "Variable", "Label", "Device"}
VALID_DISPLAY_VALUES = {"always", "advanced", "always-hide", "advanced-hide"}


def fail(errors: list[str]) -> int:
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    return 1


def check_repo_asset(url: str, label: str, errors: list[str]) -> None:
    if not url.startswith(RAW_BASE):
        errors.append(f"{label} must use repo-hosted raw URL starting with {RAW_BASE!r}, got {url!r}")
        return
    rel = url.removeprefix(RAW_BASE)
    asset = REPO_ROOT / rel
    if not asset.is_file():
        errors.append(f"{label} references missing repo file: {rel}")


def check_plain_single_line(value: str, label: str, errors: list[str]) -> None:
    if HTML_TAG_RE.search(value):
        errors.append(f"{label} must be plain text only (HTML tags detected)")
    if "\r" in value or "\n" in value:
        errors.append(f"{label} must not contain manual hard line breaks")


def validate_profile(errors: list[str]) -> None:
    path = REPO_ROOT / "ca_profile.xml"
    if not path.is_file():
        errors.append("Missing root ca_profile.xml")
        return
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        errors.append(f"ca_profile.xml is not valid XML: {exc}")
        return

    if root.tag != "CommunityApplications":
        errors.append(f"ca_profile.xml root element must be <CommunityApplications>, got <{root.tag}>")

    profile = (root.findtext("Profile") or "").strip()
    if not profile:
        errors.append("ca_profile.xml must contain a non-empty <Profile> element")

    icon = (root.findtext("Icon") or "").strip()
    if not icon:
        errors.append("ca_profile.xml must contain a non-empty <Icon> element")
    else:
        check_repo_asset(icon, "ca_profile.xml <Icon>", errors)


def validate_template(path: pathlib.Path, errors: list[str]) -> None:
    rel = path.relative_to(REPO_ROOT).as_posix()
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        errors.append(f"{rel} is not valid XML: {exc}")
        return

    if root.tag != "Container" or root.attrib.get("version") != "2":
        errors.append(f'{rel} must have root <Container version="2">')

    name = (root.findtext("Name") or "").strip()
    if not NAME_RE.match(name):
        errors.append(f"{rel} <Name> {name!r} is invalid (must match {NAME_RE.pattern})")

    repository = (root.findtext("Repository") or "").strip()
    if not repository:
        errors.append(f"{rel} must define a non-empty <Repository>")

    overview = root.findtext("Overview") or ""
    if not overview.strip():
        errors.append(f"{rel} must define a non-empty <Overview>")
    check_plain_single_line(overview, f"{rel} <Overview>", errors)

    requires = root.findtext("Requires")
    if requires is not None and requires.strip():
        check_plain_single_line(requires, f"{rel} <Requires>", errors)

    support = (root.findtext("Support") or "").strip()
    project = (root.findtext("Project") or "").strip()
    if not support or not project:
        errors.append(f"{rel} must define both <Support> and <Project>")

    categories = (root.findtext("Category") or "").split()
    if not categories:
        errors.append(f"{rel} must define at least one <Category>")
    for category in categories:
        if category.startswith("Status:"):
            errors.append(f"{rel} <Category> must not use legacy Status:* tag {category!r} (use <Beta> if needed)")

    extra_params = (root.findtext("ExtraParams") or "").strip()
    if RESTART_FLAG_RE.search(extra_params):
        errors.append(f"{rel} <ExtraParams> must not include --restart (conflicts with Unraid Auto-Start)")

    template_url = (root.findtext("TemplateURL") or "").strip()
    expected_template_url = f"{RAW_BASE}{rel}"
    if template_url != expected_template_url:
        errors.append(f"{rel} <TemplateURL> must be {expected_template_url!r}, got {template_url!r}")

    icon = (root.findtext("Icon") or "").strip()
    if not icon:
        errors.append(f"{rel} must define <Icon>")
    else:
        check_repo_asset(icon, f"{rel} <Icon>", errors)

    port_targets: set[str] = set()
    seen_targets: set[tuple[str, str]] = set()
    for idx, cfg in enumerate(root.findall("Config"), start=1):
        cfg_name = cfg.attrib.get("Name", f"#{idx}")
        cfg_type = cfg.attrib.get("Type", "")
        display = cfg.attrib.get("Display", "")
        target = cfg.attrib.get("Target", "")
        default_val = cfg.attrib.get("Default", "")
        text_val = (cfg.text or "").strip()

        if cfg_type not in VALID_CONFIG_TYPES:
            errors.append(f"{rel} Config {cfg_name!r} has invalid Type {cfg_type!r}")
        if display not in VALID_DISPLAY_VALUES:
            errors.append(f"{rel} Config {cfg_name!r} has invalid Display {display!r}")
        if "Mode" not in cfg.attrib:
            errors.append(f"{rel} Config {cfg_name!r} must include a Mode attribute (use Mode=\"\" for variables)")
        if not target:
            errors.append(f"{rel} Config {cfg_name!r} is missing Target")
        else:
            key = (cfg_type, target)
            if key in seen_targets:
                errors.append(f"{rel} duplicate Config for Type={cfg_type!r} Target={target!r}")
            seen_targets.add(key)

        if cfg_type == "Port":
            port_targets.add(target)

        if cfg_type in {"Port", "Path"} and "|" not in default_val and text_val:
            errors.append(
                f"{rel} non-dropdown {cfg_type} Config {cfg_name!r} should be self-closing and rely on Default "
                "(avoids interfering with Community Apps default appdata rewriting)"
            )

        if "|" in default_val and text_val:
            choices = default_val.split("|")
            if text_val not in choices:
                errors.append(f"{rel} dropdown Config {cfg_name!r} value {text_val!r} not in Default choices {choices}")

        if cfg.attrib.get("Mask", "").lower() == "true":
            if default_val.strip() or text_val:
                errors.append(f"{rel} masked secret Config {cfg_name!r} must not hardcode a default or value")

    webui = (root.findtext("WebUI") or "").strip()
    if webui:
        match = WEBUI_PORT_RE.search(webui)
        if match and match.group(1) not in port_targets:
            errors.append(f"{rel} <WebUI> references [PORT:{match.group(1)}] not declared in any Port <Config>")


def main() -> int:
    errors: list[str] = []

    if not (REPO_ROOT / "LICENSE").is_file():
        errors.append("Missing root LICENSE file (OSI-approved license required by Unraid CA)")

    validate_profile(errors)

    templates = sorted((REPO_ROOT / "templates").glob("*.xml"))
    if not templates:
        errors.append("No templates/*.xml files found")
    for template in templates:
        validate_template(template, errors)

    if errors:
        return fail(errors)

    print(f"OK: validated ca_profile.xml and {len(templates)} template(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
