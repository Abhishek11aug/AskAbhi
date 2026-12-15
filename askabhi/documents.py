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
    """Parse the supplied H1/H2 format and abort on incomplete documents."""
    chunks = []
    for name in sorted(FILES):
        path = root / name
        if path.is_symlink():
            raise ValueError("Symlinked source")
        if not path.exists():
            continue
        title, *sections = re.split(r"^##[ \t]+", path.read_text("utf-8-sig"), flags=re.M)
        if not re.fullmatch(r"# [^\n]+", title.strip()) or not sections:
            raise ValueError(f"Expected H1 followed by H2 sections in {name}")
        for section in sections:
            heading, _, body = section.partition("\n")
            if not heading.strip() or not body.strip():
                raise ValueError(f"Empty section in {name}")
            for i, text in enumerate(split_section(body.strip())):
                chunks.append(Chunk(file=name, title=title[2:].strip(), heading=heading.strip(),
                                    part=i, text=text, model=model))
    if not chunks:
        raise ValueError("Refusing to sync an empty corpus")
    return chunks
