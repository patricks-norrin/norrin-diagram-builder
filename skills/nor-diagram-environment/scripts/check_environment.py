#!/usr/bin/env python3
"""Read-only local prerequisites; never starts an MCP server or makes requests."""

import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse


def version_check(executable, minimum, env):
    try:
        result = subprocess.run(
            [executable, "--version"], env=env, capture_output=True,
            text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"Version command failed: {exc}"
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", result.stdout.strip())
    if result.returncode or not match:
        return False, "Version command failed or did not return a semantic version."
    version = tuple(map(int, match.groups()))
    return version >= minimum, f"{executable}: {result.stdout.strip()}"


def find_desktop(explicit=None):
    if explicit:
        path = Path(explicit).expanduser()
        if path.is_file():
            return str(path.resolve()) if os.access(path, os.X_OK) else None
        return shutil.which(str(path))
    for name in ("drawio", "draw.io.exe"):
        executable = shutil.which(name)
        if executable:
            return executable
    candidates = []
    if sys.platform == "darwin":
        candidates = [
            Path("/Applications/draw.io.app/Contents/MacOS/draw.io"),
            Path.home() / "Applications/draw.io.app/Contents/MacOS/draw.io",
        ]
    elif sys.platform == "win32":
        for key, suffix in (
            ("ProgramFiles", "draw.io/draw.io.exe"),
            ("LOCALAPPDATA", "Programs/draw.io/draw.io.exe"),
        ):
            if os.environ.get(key):
                candidates.append(Path(os.environ[key]) / suffix)
    elif sys.platform == "linux" and (
        "microsoft" in platform.release().lower() or os.environ.get("WSL_DISTRO_NAME")
    ):
        candidates = [Path("/mnt/c/Program Files/draw.io/draw.io.exe")]
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def check_environment(project, mode, config=None, server="drawio", export=False,
                      desktop=None):
    checks = []

    def add(status, check_id, message):
        checks.append({"status": status, "id": check_id, "message": message})

    project = Path(project).expanduser().resolve()
    add("PASS" if project.is_dir() else "BLOCKER", "project",
        f"Consumer project: {project}")
    add("PASS" if sys.version_info >= (3, 10) else "BLOCKER", "python",
        f"Python {sys.version.split()[0]}; bundled checks require 3.10+.")

    if mode != "files":
        candidates = [
            project / ".vscode/mcp.json", project / ".mcp.json",
            project / ".cursor/mcp.json",
        ]
        if config is not None:
            config = Path(config).expanduser().resolve()
        else:
            found = [path for path in candidates if path.is_file()]
            if len(found) == 1:
                config = found[0]
            else:
                add("BLOCKER", "config-selection",
                    "Specify --config: found no config or multiple host configs.")
        if config is not None:
            check_config(config, server, mode, add)
        add("ACKNOWLEDGMENT", "live-mcp",
            "In the intended host, trust/enable one server, discover tools, and "
            "call get_drawio_reference. Static checks do not prove a connection.")
        add("ACKNOWLEDGMENT", "editor",
            "Verify browser/editor access from the MCP host, save a synthetic "
            ".drawio file, and confirm the edited result persists on disk.")
    else:
        add("SKIPPED", "mcp", "File-only mode does not require Node, npx, or MCP.")
        add("ACKNOWLEDGMENT", "visual-review",
            "Open/render the saved file separately; XML checks are not visual review.")

    if export:
        executable = find_desktop(desktop)
        add("PASS" if executable else "BLOCKER", "desktop",
            f"draw.io Desktop CLI located (not launched): {executable}" if executable else
            "Desktop executable not found. Check custom/per-user/other-drive "
            "installations and pass --desktop with the full executable path; "
            "PATH absence alone does not prove Desktop is uninstalled.")
        add("ACKNOWLEDGMENT", "export-rendering",
            "Test Desktop rendering and display/headless support; never disable "
            "sandboxing as a setup shortcut.")
    else:
        add("SKIPPED", "desktop", "Desktop is optional unless local export is requested.")
        if desktop:
            add("BLOCKER", "desktop-option", "--desktop requires --export.")

    statuses = {check["status"] for check in checks}
    status = ("blocked" if "BLOCKER" in statuses else
              "needs-manual-checks" if "ACKNOWLEDGMENT" in statuses else "ready")
    return {"status": status, "checks": checks}


def check_config(config, server, mode, add):
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        add("BLOCKER", "config", f"Cannot read strict JSON config {config}: {exc}")
        return
    if not isinstance(data, dict):
        add("BLOCKER", "config", "MCP config must be a JSON object.")
        return
    roots = [key for key in ("servers", "mcpServers") if key in data]
    if len(roots) != 1 or not isinstance(data[roots[0]], dict):
        add("BLOCKER", "config", "Expected exactly one servers/mcpServers object.")
        return
    servers = data[roots[0]]
    selected = servers.get(server)
    if not isinstance(selected, dict):
        add("BLOCKER", "server", f"Missing server object: {server}")
        return
    if selected.get("disabled") is True or selected.get("enabled") is False:
        add("BLOCKER", "server", f"Selected server {server} is disabled.")
        return
    add("PASS", "config", f"Selected {server} in {config}")
    equivalents = [
        name for name, value in servers.items()
        if isinstance(value, dict) and (
            "drawio" in name.lower() or "draw.io" in str(value.get("url", ""))
            or (isinstance(value.get("args"), list)
                and any("@drawio/mcp" in str(arg) for arg in value["args"]))
        )
    ]
    if len(equivalents) > 1:
        add("ACKNOWLEDGMENT", "duplicate-servers",
            "Potential overlapping draw.io servers: " + ", ".join(equivalents))
    add("ACKNOWLEDGMENT", "config-scope",
        "Only this config was inspected. Check user, plugin, and other host "
        "settings for duplicate servers and environment overrides.")
    if mode == "http":
        url = selected.get("url")
        parsed = urlparse(url) if isinstance(url, str) else None
        valid = bool(parsed and parsed.scheme in ("http", "https") and parsed.hostname)
        valid = valid and selected.get("type", "http") == "http" and "command" not in selected
        add("PASS" if valid else "BLOCKER", "http",
            "HTTP endpoint configured (not contacted)." if valid else
            "Expected an http/https URL with HTTP transport and no stdio command.")
        add("ACKNOWLEDGMENT", "data-boundary",
            "Do not send project/sensitive diagrams to third-party endpoints. "
            "Confirm this is an approved self-hosted service; use public synthetic "
            "content only for third-party smoke tests. Shape search can use an "
            "external icon service.")
        return
    if "url" in selected or selected.get("type", "stdio") != "stdio":
        add("BLOCKER", "transport", "Selected server is not a stdio configuration.")
        return
    command = selected.get("command")
    args = selected.get("args")
    if (not isinstance(command, str) or Path(command).name not in ("npx", "npx.cmd")
            or not isinstance(args, list)
            or not all(isinstance(arg, str) for arg in args)
            or not any(arg == "@drawio/mcp" or arg.startswith("@drawio/mcp@")
                       for arg in args)):
        add("BLOCKER", "launcher",
            "Automatic checks support npx @drawio/mcp configurations only. "
            "Review custom launchers manually; no configured command was executed.")
        return
    overrides = selected.get("env", {})
    if not isinstance(overrides, dict) or not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in overrides.items()
    ):
        add("BLOCKER", "environment", "Server env must be an object of string values.")
        return
    env = dict(os.environ)
    for key, value in overrides.items():
        value = value.replace("${PATH}", os.environ.get("PATH", ""))
        value = value.replace("${env:PATH}", os.environ.get("PATH", ""))
        if "${" in value:
            add("BLOCKER", "environment",
                "Unresolved host placeholder in server env; inspect in the MCP host.")
            return
        env[key] = value
    if "${" in command:
        add("BLOCKER", "launcher", "Resolve command placeholders in the intended host.")
        return
    node = shutil.which("node", path=env.get("PATH"))
    npx = shutil.which(command, path=env.get("PATH"))
    if not node:
        add("BLOCKER", "node",
            "node not found on the configured MCP PATH. In WSL use a matching "
            "Linux Node/npx installation, not an accidental Windows launcher.")
    else:
        passed, message = version_check(node, (18, 0, 0), env)
        add("PASS" if passed else "BLOCKER", "node", message + "; minimum Node >=18.")
    if not npx:
        add("BLOCKER", "npx", "Configured npx executable not found.")
    elif node:
        passed, message = version_check(npx, (0, 0, 0), env)
        add("PASS" if passed else "BLOCKER", "npx", message)
    else:
        add("SKIPPED", "npx", f"Found {npx}; version check deferred until Node is available.")
    add("ACKNOWLEDGMENT", "npm-package",
        "Package availability, registry/proxy access, and execution approval "
        "are not tested. No package was installed and no MCP server was started.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--mode", choices=("files", "stdio", "http"), default="files")
    parser.add_argument("--config")
    parser.add_argument("--server", default="drawio")
    parser.add_argument("--export", action="store_true")
    parser.add_argument("--desktop", help="Desktop executable path or command; requires --export.")
    args = parser.parse_args()
    report = check_environment(
        args.project, args.mode, args.config, args.server, args.export, args.desktop,
    )
    print(json.dumps(report, indent=2))
    return 1 if report["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())
