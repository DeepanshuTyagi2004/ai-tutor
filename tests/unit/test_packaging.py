import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills" / "tutor" / "scripts" / "tutor.py"


def load_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def front_matter(text):
    """Parse the flat `key: value` front matter that our SKILL.md files use."""
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "missing front matter"
    fields = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        assert separator, "not a key: value line: %r" % line
        value = value.strip()
        assert value[:1] not in ("|", ">"), "block scalars are not supported"
        if value.startswith('"'):
            value = json.loads(value)
        else:
            # YAML would misread these in an unquoted value.
            assert ": " not in value and " #" not in value, "quote: %r" % value
        fields[key.strip()] = value
    return fields


def test_manifests_agree():
    for relative in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json"):
        manifest = load_json(relative)
        assert manifest["name"] == "ai-tutor", relative
        assert manifest["version"] == "0.5.0", relative


def test_client_check_expects_the_current_version():
    version = load_json(".claude-plugin/plugin.json")["version"]
    text = (ROOT / "docs" / "client-check.md").read_text(encoding="utf-8")
    codex = text.split("## Codex: steps")[1].split("\n## ")[0]
    assert '`{"version": "%s"}`' % version in codex


def test_marketplaces_offer_the_plugin():
    claude = load_json(".claude-plugin/marketplace.json")["plugins"]
    assert [(p["name"], p["source"]) for p in claude] == [("ai-tutor", "./")]

    codex = load_json(".agents/plugins/marketplace.json")["plugins"]
    assert [p["name"] for p in codex] == ["ai-tutor"]
    assert codex[0]["source"] == {"source": "url", "url": "./"}
    assert codex[0]["policy"] == {
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL",
    }
    assert codex[0]["category"] == "Education"


def test_every_skill_has_matching_name_and_description():
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    assert {"tutor", "progress", "animation-audit"} <= {p.name for p in skills}
    for skill in skills:
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        fields = front_matter(text)
        assert fields["name"] == skill.name
        assert 1 <= len(fields["description"]) <= 1024, skill.name
        assert len(text.splitlines()) < 500, skill.name


def test_progress_stub_reaches_the_shared_script():
    skill = ROOT / "skills" / "progress"
    assert "../tutor/scripts/tutor.py" in (skill / "SKILL.md").read_text(encoding="utf-8")
    assert (skill / ".." / "tutor" / "scripts" / "tutor.py").resolve() == SCRIPT


def test_version_command(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "version"],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"version": "0.5.0"}


def test_no_command_fails_on_standard_error(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr
