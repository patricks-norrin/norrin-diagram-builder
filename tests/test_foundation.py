import base64
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote
import xml.etree.ElementTree as ET
import zlib


ROOT = Path(__file__).resolve().parents[1]


def load_script(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ENVIRONMENT = load_script(
    "environment", "skills/nor-diagram-environment/scripts/check_environment.py",
)
VALIDATION = load_script(
    "validation", "skills/nor-diagram-validation/scripts/validate_drawio.py",
)

MODEL = """<mxGraphModel><root>
<mxCell id="0"/><mxCell id="layer" value="Fabric" parent="0"/>
<object id="workspace" label="Analytics" archId="fabric.analytics.workspace">
<mxCell vertex="1" parent="layer" style="swimlane;html=1;">
<mxGeometry x="40" y="40" width="600" height="300" as="geometry"/>
</mxCell></object>
<mxCell id="stream" value="Eventstream" vertex="1" parent="workspace">
<mxGeometry x="40" y="60" width="140" height="60" as="geometry"/>
</mxCell>
<mxCell id="semantic" value="Semantic Model" vertex="1" parent="workspace">
<mxGeometry x="400" y="60" width="140" height="60" as="geometry"/>
</mxCell>
<mxCell id="query" edge="1" parent="workspace" source="semantic" target="stream">
<mxGeometry relative="1" as="geometry"/>
</mxCell>
</root></mxGraphModel>"""


def mxfile(model=MODEL, second=True):
    return (
        '<mxfile><diagram id="fabric-page" name="Fabric">' + model + "</diagram>"
        + ('<diagram id="context" name="Context">' + MODEL + "</diagram>" if second else "")
        + "</mxfile>"
    )


class PackageTests(unittest.TestCase):
    def test_manifests_versions_and_marketplaces(self):
        manifests = [
            json.loads((ROOT / host / "plugin.json").read_text())
            for host in (".claude-plugin", ".cursor-plugin")
        ]
        self.assertEqual(manifests[0], manifests[1])
        self.assertEqual(manifests[0]["name"], "norrin-diagram-builder")
        version = manifests[0]["version"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"## {version}\n", (ROOT / "CHANGELOG.md").read_text())
        for host in (".claude-plugin", ".cursor-plugin"):
            marketplace = json.loads((ROOT / host / "marketplace.json").read_text())
            self.assertEqual(marketplace["name"], "norrin-diagram-plugins")
            self.assertEqual(marketplace["plugins"][0]["source"], ".")
            self.assertEqual(marketplace["plugins"][0]["name"], manifests[0]["name"])
            self.assertEqual(marketplace["plugins"][0]["version"], version)

    def test_discovery_frontmatter_and_skill_resources(self):
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 3)
        agents = list((ROOT / "agents").glob("*.agent.md"))
        self.assertEqual(len(agents), 1)
        for path in skills + agents:
            text = path.read_text()
            frontmatter = text.split("---", 2)[1]
            fields = dict(line.split(": ", 1) for line in frontmatter.strip().splitlines())
            self.assertEqual(fields["name"], path.parent.name if path in skills
                             else path.name.removesuffix(".agent.md"))
            self.assertGreater(len(json.loads(fields["description"])), 50)
            self.assertNotIn("model", fields)
            if path in skills:
                self.assertLess(len(text.splitlines()), 500)
            for target in re.findall(r"\]\((\./[^)#]+)\)", text):
                self.assertTrue((path.parent / target).exists(), target)

    def test_config_examples_and_pin_are_consistent(self):
        examples = list((ROOT / "examples/mcp").glob("*.json"))
        self.assertEqual(len(examples), 6)
        for example in examples:
            config = json.loads(example.read_text())
            key = "servers" if example.name.startswith("vscode-") else "mcpServers"
            self.assertEqual(list(config), [key])
            server = config[key]["drawio"]
            if "-stdio" in example.name:
                self.assertEqual(server["args"], ["-y", "@drawio/mcp@1.10.0"])
            else:
                self.assertEqual(server["url"], "http://127.0.0.1:3000/mcp")
        self.assertFalse((ROOT / ".mcp.json").exists(), "Do not auto-register MCP.")

    def test_documentation_relative_links_resolve(self):
        for path in ROOT.rglob("*.md"):
            for target in re.findall(r"\]\((\.\.?/[^)#]+)\)", path.read_text()):
                self.assertTrue((path.parent / target).exists(), f"{path}: {target}")

    def test_standalone_operations_are_wired_and_preserve_sources(self):
        skill = (ROOT / "skills/nor-architecture-diagrams/SKILL.md").read_text()
        self.assertIn("./references/drawio-operations.md", skill)
        operations = (ROOT / "skills/nor-architecture-diagrams/references/"
                      "drawio-operations.md").read_text()
        for required in ("xml-essentials.md", "xml-reference.md", "search_shapes",
                         "shape-search/search-index.json", "wslpath -w",
                         "--embed-diagram", "--layout libavoid", "scratch copy",
                         "never replace\nor delete", "not the upstream"):
            self.assertIn(required, operations)
        agent = (ROOT / "agents/nor-diagram-builder.agent.md").read_text()
        self.assertIn("Keep native source after every export.", agent)
        self.assertIn("official `drawio` skill is not required", agent)


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.config = self.project / ".mcp.json"

    def write_config(self, value):
        self.config.write_text(json.dumps(value))

    def check(self, mode="stdio", **kwargs):
        return ENVIRONMENT.check_environment(
            self.project, mode, config=self.config, **kwargs,
        )

    def ids(self, report, status):
        return {check["id"] for check in report["checks"] if check["status"] == status}

    def test_file_only_never_requires_or_runs_node(self):
        with patch.object(ENVIRONMENT.subprocess, "run") as run:
            report = self.check("files")
        run.assert_not_called()
        self.assertEqual(report["status"], "needs-manual-checks")
        self.assertIn("mcp", self.ids(report, "SKIPPED"))

    def test_missing_project_blocks(self):
        report = ENVIRONMENT.check_environment(self.project / "missing", "files")
        self.assertIn("project", self.ids(report, "BLOCKER"))

    def test_bad_config_shapes_do_not_crash(self):
        cases = [
            [], {"servers": []}, {"servers": {}, "mcpServers": {}},
            {"servers": {"drawio": []}},
            {"servers": {"drawio": {"command": "npx", "args": None}}},
            {"servers": {"drawio": {"command": "npx", "args": ["@drawio/mcp"],
                                     "env": []}}},
        ]
        for data in cases:
            with self.subTest(data=data):
                self.write_config(data)
                self.assertEqual(self.check()["status"], "blocked")

    def test_jsonc_reports_explicit_blocker(self):
        self.config.write_text('{"servers": { // comment\n}}')
        self.assertIn("config", self.ids(self.check(), "BLOCKER"))

    def test_no_or_multiple_configs_require_selection(self):
        report = ENVIRONMENT.check_environment(self.project, "stdio")
        self.assertIn("config-selection", self.ids(report, "BLOCKER"))
        self.write_config({"mcpServers": {}})
        vscode = self.project / ".vscode"
        vscode.mkdir()
        (vscode / "mcp.json").write_text('{"servers": {}}')
        report = ENVIRONMENT.check_environment(self.project, "stdio")
        self.assertIn("config-selection", self.ids(report, "BLOCKER"))

    def test_http_does_not_run_local_commands_or_probe_endpoint(self):
        self.write_config({"servers": {"drawio": {
            "type": "http", "url": "http://127.0.0.1:3000/mcp",
        }}})
        with patch.object(ENVIRONMENT.subprocess, "run") as run:
            report = self.check("http")
        run.assert_not_called()
        self.assertEqual(report["status"], "needs-manual-checks")
        self.assertIn("data-boundary", self.ids(report, "ACKNOWLEDGMENT"))
        self.assertIn("transport", self.ids(self.check("stdio"), "BLOCKER"))

    def test_invalid_http_and_disabled_server(self):
        for server in (
            {"url": "file:///tmp/test"},
            {"type": "stdio", "url": "https://example.invalid/mcp"},
            {"url": "http://localhost", "disabled": True},
        ):
            with self.subTest(server=server):
                self.write_config({"mcpServers": {"drawio": server}})
                self.assertEqual(self.check("http")["status"], "blocked")

    def test_stdio_uses_configured_path_without_installing_package(self):
        self.write_config({"mcpServers": {"drawio": {
            "command": "/runtime/bin/npx", "args": ["-y", "@drawio/mcp@1.10.0"],
            "env": {"PATH": "/runtime/bin:${PATH}"},
        }}})
        calls = []

        def find(command, path=None):
            self.assertTrue(path.startswith("/runtime/bin:"))
            return "/runtime/bin/node" if command == "node" else "/runtime/bin/npx"

        def run(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0,
                                               "v24.10.0\n" if "node" in command[0]
                                               else "11.6.1\n", "")

        with patch.object(ENVIRONMENT.shutil, "which", side_effect=find), \
                patch.object(ENVIRONMENT.subprocess, "run", side_effect=run):
            report = self.check()
        self.assertEqual(report["status"], "needs-manual-checks")
        self.assertEqual(calls, [
            ["/runtime/bin/node", "--version"], ["/runtime/bin/npx", "--version"],
        ])

    def test_missing_node_and_old_or_invalid_versions(self):
        self.write_config({"mcpServers": {"drawio": {
            "command": "npx", "args": ["@drawio/mcp"],
        }}})
        with patch.object(ENVIRONMENT.shutil, "which", return_value=None):
            report = self.check()
        self.assertTrue({"node", "npx"} <= self.ids(report, "BLOCKER"))
        for version in ("v17.9.9", "garbage"):
            with self.subTest(version=version), \
                    patch.object(ENVIRONMENT.shutil, "which", return_value="/bin/node"), \
                    patch.object(ENVIRONMENT.subprocess, "run", return_value=
                                 subprocess.CompletedProcess([], 0, version, "")):
                self.assertIn("node", self.ids(self.check(), "BLOCKER"))

    def test_timeout_and_unresolved_environment_are_explicit(self):
        self.write_config({"mcpServers": {"drawio": {
            "command": "npx", "args": ["@drawio/mcp"],
            "env": {"PATH": "${workspaceFolder}/node"},
        }}})
        self.assertIn("environment", self.ids(self.check(), "BLOCKER"))
        with patch.object(ENVIRONMENT.subprocess, "run", side_effect=
                          subprocess.TimeoutExpired("node", 10)):
            self.assertFalse(ENVIRONMENT.version_check("node", (18, 0, 0), os.environ)[0])

    def test_exact_node_minimum(self):
        for version, expected in (("v17.99.99", False), ("v18.0.0", True),
                                  ("v24.10.0", True)):
            with self.subTest(version=version), \
                    patch.object(ENVIRONMENT.subprocess, "run", return_value=
                                 subprocess.CompletedProcess([], 0, version, "")):
                self.assertEqual(
                    ENVIRONMENT.version_check("node", (18, 0, 0), os.environ)[0], expected,
                )

    def test_cli_json_and_blocker_exit_code(self):
        script = ROOT / "skills/nor-diagram-environment/scripts/check_environment.py"
        for project, expected_exit, expected_status in (
            (self.project, 0, "needs-manual-checks"),
            (self.project / "missing", 1, "blocked"),
        ):
            result = subprocess.run(
                ["python3", str(script), "--project", str(project), "--mode", "files"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, expected_exit)
            report = json.loads(result.stdout)
            self.assertEqual(set(report), {"status", "checks"})
            self.assertEqual(report["status"], expected_status)
            self.assertTrue(all(set(check) == {"status", "id", "message"}
                                for check in report["checks"]))

    def test_duplicates_and_optional_export(self):
        self.write_config({"servers": {
            "drawio": {"type": "http", "url": "http://localhost/mcp"},
            "drawio-local": {"command": "npx", "args": ["@drawio/mcp"]},
        }})
        with patch.object(ENVIRONMENT, "find_desktop", return_value=None):
            report = self.check("http", export=True)
        self.assertIn("duplicate-servers", self.ids(report, "ACKNOWLEDGMENT"))
        self.assertIn("desktop", self.ids(report, "BLOCKER"))

    def test_explicit_desktop_paths_with_spaces_and_no_launch(self):
        executable = self.project / "Program Files/draw.io/draw.io.exe"
        executable.parent.mkdir(parents=True)
        executable.write_text("test fixture, never execute")
        executable.chmod(0o700)
        with patch.object(ENVIRONMENT.subprocess, "run") as run:
            report = self.check("files", export=True, desktop=str(executable))
        run.assert_not_called()
        self.assertIn("desktop", self.ids(report, "PASS"))
        message = next(check["message"] for check in report["checks"]
                       if check["id"] == "desktop")
        self.assertIn(str(executable), message)
        executable.chmod(0o600)
        self.assertIn("desktop", self.ids(
            self.check("files", export=True, desktop=str(executable)), "BLOCKER"))

    def test_bad_explicit_desktop_does_not_fall_back_to_another_install(self):
        with patch.object(ENVIRONMENT.shutil, "which", return_value=None) as which:
            report = self.check("files", export=True, desktop="/missing/custom.exe")
        which.assert_called_once_with("/missing/custom.exe")
        self.assertIn("desktop", self.ids(report, "BLOCKER"))
        self.assertIn("desktop-option", self.ids(
            self.check("files", desktop="/missing/custom.exe"), "BLOCKER"))

    def test_desktop_path_lookup(self):
        with patch.object(ENVIRONMENT.shutil, "which", side_effect=
                          lambda name: "/bin/drawio" if name == "drawio" else None):
            self.assertEqual(ENVIRONMENT.find_desktop(), "/bin/drawio")
        with patch.object(ENVIRONMENT.shutil, "which", side_effect=
                          lambda name: "D:/draw.io.exe" if name == "draw.io.exe" else None):
            self.assertEqual(ENVIRONMENT.find_desktop(), "D:/draw.io.exe")

    def test_platform_desktop_candidates(self):
        cases = [
            ("darwin", {}, "/Applications/draw.io.app/Contents/MacOS/draw.io"),
            ("win32", {"ProgramFiles": "D:/Program Files"},
             "D:/Program Files/draw.io/draw.io.exe"),
            ("win32", {"LOCALAPPDATA": "C:/Users/Test/AppData/Local"},
             "C:/Users/Test/AppData/Local/Programs/draw.io/draw.io.exe"),
            ("linux", {"WSL_DISTRO_NAME": "Ubuntu"},
             "/mnt/c/Program Files/draw.io/draw.io.exe"),
        ]
        for system, env, expected in cases:
            with self.subTest(system=system, env=env), \
                    patch.object(ENVIRONMENT.sys, "platform", system), \
                    patch.dict(ENVIRONMENT.os.environ, env, clear=True), \
                    patch.object(ENVIRONMENT.shutil, "which", return_value=None), \
                    patch.object(ENVIRONMENT.platform, "release", return_value="generic"), \
                    patch.object(Path, "is_file", return_value=True), \
                    patch.object(ENVIRONMENT.os, "access", return_value=True):
                self.assertEqual(ENVIRONMENT.find_desktop(), expected)

    def test_desktop_missing_is_explicit_and_never_launched(self):
        with patch.object(ENVIRONMENT.shutil, "which", return_value=None), \
                patch.object(Path, "is_file", return_value=False), \
                patch.object(ENVIRONMENT.subprocess, "run") as run:
            report = self.check("files", export=True)
        run.assert_not_called()
        self.assertIn("desktop", self.ids(report, "BLOCKER"))

    def test_desktop_override_cli(self):
        executable = self.project / "Desktop with spaces"
        executable.write_text("not executable by the checker")
        executable.chmod(0o700)
        script = ROOT / "skills/nor-diagram-environment/scripts/check_environment.py"
        result = subprocess.run(
            ["python3", str(script), "--project", str(self.project), "--mode",
             "files", "--export", "--desktop", str(executable)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("desktop", self.ids(json.loads(result.stdout), "PASS"))


class DiagramTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.before = Path(self.temp.name) / "before.drawio"
        self.after = Path(self.temp.name) / "after.drawio"
        self.before.write_text(mxfile())
        self.after.write_text(mxfile())

    def check(self, allowed=()):
        return VALIDATION.validate(self.after, self.before, allowed)

    def test_uncompressed_multipage_wrappers_and_unchanged_baseline(self):
        self.assertEqual(self.check(), {"status": "valid", "errors": [], "changes": []})
        self.after.write_text(MODEL)
        self.assertEqual(VALIDATION.validate(self.after)["status"], "valid")

    def test_compressed_page_matches_uncompressed_baseline(self):
        compressor = zlib.compressobj(wbits=-15)
        compressed = compressor.compress(quote(MODEL).encode()) + compressor.flush()
        encoded = base64.b64encode(compressed).decode()
        self.before.write_text(mxfile(second=False))
        self.after.write_text(
            '<mxfile><diagram name="Fabric" id="fabric-page">'
            + encoded + "</diagram></mxfile>"
        )
        self.assertEqual(self.check()["status"], "valid")

    def test_invalid_inputs_and_duplicate_pages(self):
        for invalid in (
            "<broken", "<other/>", "<mxfile/>",
            '<mxfile><diagram id="x">not compressed</diagram></mxfile>',
            '<mxfile><diagram name="Missing ID">' + MODEL + "</diagram></mxfile>",
            '<mxfile><diagram id="x">' + MODEL + '</diagram><diagram id="x">'
            + MODEL + "</diagram></mxfile>",
        ):
            with self.subTest(invalid=invalid):
                self.after.write_text(invalid)
                self.assertEqual(VALIDATION.validate(self.after)["status"], "invalid")

    def test_structural_errors(self):
        cases = [
            (MODEL.replace('id="semantic"', 'id="stream"'), "duplicate cell"),
            (MODEL.replace('target="stream"', 'target="unknown"'), "unknown target"),
            (MODEL.replace('parent="workspace"', 'parent="unknown"', 1), "unknown parent"),
            (MODEL.replace('parent="layer"', 'parent="stream"', 1), "parent cycle"),
            (MODEL.replace('width="140"', 'width="NaN"', 1), "invalid geometry"),
            (MODEL.replace('height="60"', 'height="0"', 1), "invalid geometry"),
            (MODEL.replace('relative="1"', 'relative="0"'), "must be relative"),
            (MODEL.replace('<mxCell id="0"/>', ""), "root cell"),
            ("<mxGraphModel/>", "missing graph root"),
        ]
        for model, error in cases:
            with self.subTest(error=error):
                self.after.write_text(model)
                report = VALIDATION.validate(self.after)
                self.assertTrue(any(error in item for item in report["errors"]), report)

    def test_unrelated_move_rejected_and_exact_allowlist_accepted(self):
        self.after.write_text(mxfile(MODEL.replace('x="400"', 'x="420"')))
        self.assertEqual(self.check()["status"], "invalid")
        self.assertEqual(self.check(["fabric-page:semantic"])["status"], "valid")
        self.assertEqual(self.check(["fabric-page:stream"])["status"], "invalid")
        self.assertEqual(self.check(["fabric-page:unknown"])["status"], "invalid")

    def test_wrapper_metadata_and_other_pages_are_protected(self):
        self.after.write_text(mxfile().replace('archId="fabric.analytics.workspace"',
                                              'archId="changed"', 1))
        self.assertEqual(self.check()["status"], "invalid")
        self.assertEqual(self.check(["fabric-page:workspace"])["status"], "valid")
        self.after.write_text(mxfile().replace('x="400"', 'x="420"'))
        self.assertEqual(self.check(["fabric-page:semantic"])["status"], "invalid")

    def test_governance_change_does_not_require_moving_deployment(self):
        original = MODEL.replace('label="Analytics"', 'label="Analytics" domain="shared"')
        self.before.write_text(mxfile(original))
        changed = original.replace('domain="shared"', 'domain="customer" owner="data-team"')
        self.after.write_text(mxfile(changed))
        report = self.check(["fabric-page:workspace"])
        self.assertEqual(report["status"], "valid", report)
        self.assertEqual(report["changes"],
                         [{"id": "fabric-page:workspace", "kind": "modified"}])
        before_cell = ET.fromstring(original).find("./root/object/mxCell")
        after_cell = ET.fromstring(changed).find("./root/object/mxCell")
        self.assertEqual(VALIDATION.signature(before_cell), VALIDATION.signature(after_cell))

    def test_page_and_model_attributes_are_protected(self):
        for content in (
            mxfile().replace('name="Fabric"', 'name="Renamed"'),
            mxfile().replace("<mxGraphModel>", '<mxGraphModel grid="1">', 1),
            mxfile(second=False),
        ):
            self.after.write_text(content)
            self.assertEqual(self.check()["status"], "invalid")

    def test_indentation_attribute_order_ignored_but_cell_order_protected(self):
        content = mxfile().replace('id="layer" value="Fabric"', 'value="Fabric" id="layer"')
        self.after.write_text(content.replace("><", ">\n  <"))
        self.assertEqual(self.check()["status"], "valid")
        root = ET.fromstring(mxfile())
        graph_root = root.find("./diagram/mxGraphModel/root")
        graph_root.append(graph_root[1])
        del graph_root[1]
        self.after.write_text(ET.tostring(root, encoding="unicode"))
        self.assertEqual(self.check()["status"], "invalid")

    def test_eventhouse_addition_and_explicit_container_resize(self):
        model = ET.fromstring(MODEL)
        graph_root = model.find("root")
        workspace_geometry = graph_root.find("./object/mxCell/mxGeometry")
        workspace_geometry.set("height", "420")
        graph_root.append(ET.fromstring(
            '<mxCell id="eventhouse" value="Eventhouse" vertex="1" parent="workspace">'
            '<mxGeometry x="220" y="200" width="140" height="60" as="geometry"/>'
            "</mxCell>"
        ))
        for cell_id, source, target in (
            ("writes", "stream", "eventhouse"), ("queries", "semantic", "eventhouse"),
        ):
            edge = ET.SubElement(graph_root, "mxCell", {
                "id": cell_id, "edge": "1", "parent": "workspace",
                "source": source, "target": target,
            })
            ET.SubElement(edge, "mxGeometry", {"relative": "1", "as": "geometry"})
        self.after.write_text(mxfile(ET.tostring(model, encoding="unicode")))
        self.assertEqual(self.check()["status"], "invalid")
        report = self.check(["fabric-page:workspace"])
        self.assertEqual(report["status"], "valid", report)
        self.assertEqual(sum(item["kind"] == "added" for item in report["changes"]), 3)
        self.assertEqual(sum(item["kind"] == "modified" for item in report["changes"]), 1)

    def test_removal_requires_allowlist_and_dangling_edges_still_fail(self):
        root = ET.fromstring(MODEL)
        graph_root = root.find("root")
        graph_root.remove(graph_root.find("./mxCell[@id='query']"))
        self.after.write_text(mxfile(ET.tostring(root, encoding="unicode")))
        self.assertEqual(self.check()["status"], "invalid")
        self.assertEqual(self.check(["fabric-page:query"])["status"], "valid")
        graph_root.remove(graph_root.find("./mxCell[@id='stream']"))
        self.after.write_text(mxfile(ET.tostring(root, encoding="unicode")))
        self.assertEqual(self.check(["fabric-page:query", "fabric-page:stream"])["status"],
                         "valid")
        self.after.write_text(mxfile(MODEL.replace('id="stream"', 'id="renamed"')))
        self.assertEqual(self.check(["fabric-page:stream"])["status"], "invalid")

    def test_cli_json_and_exit_codes(self):
        script = ROOT / "skills/nor-diagram-validation/scripts/validate_drawio.py"
        result = subprocess.run(
            ["python3", str(script), str(self.after)], capture_output=True,
            text=True, check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["status"], "valid")
        self.after.write_text("<invalid/>")
        result = subprocess.run(
            ["python3", str(script), str(self.after)], capture_output=True,
            text=True, check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
