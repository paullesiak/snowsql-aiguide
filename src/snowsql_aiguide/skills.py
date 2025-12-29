from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import SkillConfig


@dataclass
class Skill:
    name: str
    title: str
    description: str
    tags: list[str]
    content: str


def _parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    meta = {}
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
        if ":" in lines[idx]:
            key, value = lines[idx].split(":", 1)
            meta[key.strip()] = value.strip()
    if end_idx is None:
        return {}, text
    body = "\n".join(lines[end_idx + 1 :]).lstrip()
    return meta, body


def _parse_tags(raw: str) -> list[str]:
    if not raw:
        return []
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    return [tag.strip() for tag in raw.split(",") if tag.strip()]


def _load_skill(path: Path) -> Skill:
    text = path.read_text(encoding="utf-8")
    meta, body = _parse_front_matter(text)
    name = meta.get("name", path.stem)
    title = meta.get("title", name)
    description = meta.get("description", "")
    tags = _parse_tags(meta.get("tags", ""))
    return Skill(name=name, title=title, description=description, tags=tags, content=body)


def _resolve_skills_dir(skills_dir: Path | None = None) -> Path:
    if skills_dir is not None:
        return skills_dir
    env_dir = os.environ.get("SNOWSQL_AIGUIDE_SKILLS_DIR")
    if env_dir:
        return Path(env_dir)
    return SkillConfig().skills_dir


def list_skill_metadata(skills_dir: Path | None = None) -> list[dict[str, Any]]:
    directory = _resolve_skills_dir(skills_dir)
    if not directory.exists():
        return []
    skills = []
    for path in sorted(directory.glob("*.md")):
        skill = _load_skill(path)
        skills.append(
            {
                "name": skill.name,
                "title": skill.title,
                "description": skill.description,
                "tags": skill.tags,
            }
        )
    return skills


def get_skill_content(name: str, skills_dir: Path | None = None) -> dict[str, Any] | None:
    directory = _resolve_skills_dir(skills_dir)
    if not directory.exists():
        return None
    for path in directory.glob("*.md"):
        skill = _load_skill(path)
        if skill.name == name or path.stem == name:
            return {
                "name": skill.name,
                "title": skill.title,
                "description": skill.description,
                "tags": skill.tags,
                "content": skill.content,
            }
    return None
