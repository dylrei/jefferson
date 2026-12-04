"""Tests for the Jefferson Design project's requirements (`requirements/jefferson-design.md`)."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
PROFILE = ROOT / "PROFILE.md"
TOOL_DIRECTORIES = (".claude", ".vibe", ".agents")
NAMED_SKILL = re.compile(r"`([a-z0-9-]+)`\s+skill")
FRAMEWORK_SKILL = re.compile(r"framework's\s+`([a-z0-9-]+)`\s+skill")


def frontmatter(path: Path) -> dict[str, str]:
    """The `key: value` lines between a file's opening `---` lines."""
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines and lines[0] == "---", f"{path} has no frontmatter"
    end = lines.index("---", 1)
    fields = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def skill_directories() -> list[Path]:
    return sorted(p for p in SKILLS.iterdir() if p.is_dir())


@pytest.mark.requirement("JEF-REQ-0001")
def test_every_skill_has_a_skill_file_with_name_and_description():
    assert skill_directories(), "skills/ holds no skills"
    for directory in skill_directories():
        fields = frontmatter(directory / "SKILL.md")
        assert fields.get("name") == directory.name
        assert fields.get("description")


@pytest.mark.requirement("JEF-REQ-0001")
def test_every_skill_the_profile_names_exists():
    """Every skill PROFILE.md names is in skills/, except those it names as the framework's."""
    text = PROFILE.read_text(encoding="utf-8")
    named = set(NAMED_SKILL.findall(text)) - set(FRAMEWORK_SKILL.findall(text))
    assert named, "PROFILE.md names no skills of its own"
    for name in named:
        assert (SKILLS / name / "SKILL.md").is_file(), (
            f"PROFILE.md names missing skill {name}"
        )


@pytest.mark.requirement("JEF-REQ-0002")
def test_skills_need_no_tool_specific_directory_or_link():
    for name in TOOL_DIRECTORIES:
        assert not (ROOT / name / "skills").exists(), f"{name}/skills exists"
    for path in SKILLS.rglob("*"):
        assert not path.is_symlink(), f"{path.relative_to(ROOT)} is a link"


@pytest.mark.requirement("JEF-REQ-0002")
def test_profile_finds_skills_by_path():
    assert "skills/<name>/SKILL.md" in PROFILE.read_text(encoding="utf-8")
