"""Read the public corpus only. Owner notes must never reach a provider."""
import hashlib
import re
import uuid
from pathlib import Path

from pydantic import Field

from .schema import Source

FILES = frozenset(name + ".md" for name in (
    "about_me achievements career_goals education experience hobbies interests "
    "learning personal_projects public_contacts technical_skills work_projects"
).split())


class Chunk(Source):
    title: str
    text: str = Field(min_length=1, max_length=900)
    part: int
    model: str

    @property
    def passage(self) -> str:
        return f"{self.title}\n{self.heading}\n{self.text}"

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()

    @property
    def point_id(self) -> str:
        # Content addressing lets us upload replacements before pruning old data.
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "askabhi:v1:" + self.digest))


def split_section(body: str, limit: int = 900) -> list[str]:
    """Keep short sections whole, preferring line and sentence boundaries."""
    parts = []
    while len(body) > limit:
        cut = max(body.rfind("\n", 0, limit), body.rfind(". ", 0, limit) + 1)
        if cut < limit // 3:
            cut = body.rfind(" ", 0, limit)
        cut = cut if cut > 0 else limit
        parts.append(body[:cut].strip())
        body = body[cut:].strip()
    if body:
        parts.append(body)
    return parts


def read_corpus(root: Path, model: str) -> list[Chunk]:
    """Parse the supplied H1/H2/H3 format and abort on incomplete documents."""
    chunks = []
    for name in sorted(FILES):
        path = root / name
        if path.is_symlink():
            raise ValueError("Symlinked source")
        if not path.exists():
            continue
        title, _, content = path.read_text("utf-8-sig").partition("\n")
        if not re.fullmatch(r"# [^\n]+", title.strip()) or not re.search(r"^##[ \t]+", content, re.M):
            raise ValueError(f"Expected H1 followed by H2 sections in {name}")
        # Preserve an optional document introduction and qualify repeated subsection
        # headings with their parent so each passage identifies the correct project.
        sections = re.split(r"^(#{2,3})[ \t]+([^\n]+)$", content, flags=re.M)
        blocks = []
        if sections[0].strip():
            blocks.append((title[2:].strip(), sections[0]))
        parent = ""
        for pos in range(1, len(sections), 3):
            level, heading, body = sections[pos:pos + 3]
            heading = heading.strip()
            if not heading or (level == "###" and not parent):
                raise ValueError(f"Invalid heading in {name}")
            if level == "##":
                parent = heading
            else:
                heading = f"{parent} / {heading}"
            # A parent can consist entirely of nested sections.
            if not body.strip():
                if level == "##" and sections[pos + 3:pos + 4] == ["###"]:
                    continue
                raise ValueError(f"Empty section in {name}")
            blocks.append((heading, body))
        for heading, body in blocks:
            for i, text in enumerate(split_section(body.strip())):
                chunks.append(Chunk(file=name, title=title[2:].strip(), heading=heading,
                                    part=i, text=text, model=model))
    if not chunks:
        raise ValueError("Refusing to sync an empty corpus")
    return chunks
