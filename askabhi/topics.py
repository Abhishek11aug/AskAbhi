"""Match broad portfolio questions against the local Markdown catalogue."""
import re
from collections.abc import Iterable

from .documents import Chunk
from .guards import language, normalize, unsafe
from .schema import Response, Source


def overview(question: str, chunks: Iterable[Chunk], limit: int) -> list[Chunk]:
    """Use exact topic matches for overviews. Leave specific questions to vector search."""
    text = normalize(question).strip(" .!?।")
    if text in {"what are abhishek's technical skills", "what are abhisheks technical skills"}:
        text = "skills"
    if text == "what projects has abhishek built":
        text = "projects"
    text = re.sub(r"^(please |can you |please can you )", "", text)
    text = re.sub(r"^(tell me (about )?|what (are|is) |show me |list |who is )", "", text)
    text = re.sub(r"^(abhishek( goyal)?|abhi|his|your|uske|अभिषेक)('s| ke| ki| ka| के| की)?( |$)", "", text)
    text = re.sub(r"(?:^| )(?:(?:ke |के )?(?:ba+re (?:me|mein|mai)|बारे में) ?)?"
                  r"(?:b|batao|btao|bataye|bataiye|बताओ|बताइए|kya hai[n]?)$", "", text)
    if text in {"", "about", "intro", "introduction", "kaun hai", "कौन है"}:
        if not re.search(r"abhishek|\babhi\b|अभिषेक|yourself", normalize(question)):
            return []
        file = "about_me.md"
    elif re.fullmatch(r"(personal |side )?projects?|पर्सनल प्रोजेक्ट्स|प्रोजेक्ट्स", text):
        file = "personal_projects.md"
    elif text in {"work experience", "experience", "professional experience"}:
        file = "experience.md"
    elif text in {"skills", "technical skills", "tech stack"}:
        file = "technical_skills.md"
    elif text in {"education", "education background"}:
        file = "education.md"
    else:
        return []
    return [c for c in chunks if c.file == file and not unsafe(c.passage, document=True)][:limit]


def excerpts(question: str, chunks: list[Chunk]) -> Response | None:
    """Fallback for a known overview only. Preserve complete source sentences and dates."""
    lines, sources = [], []
    for c in chunks:
        sentence = re.split(r"(?<=\.)\s+(?=[A-Z])", c.text, maxsplit=1)[0]
        if c.part or not sentence.endswith(".") or unsafe(sentence):
            continue
        if sum(map(len, lines)) + len(sentence) > 2600:
            break
        lines.append(sentence)
        sources.append(Source(file=c.file, heading=c.heading))
    if not lines:
        return None
    lead = ("", "पोर्टफोलियो से कुछ अंश (अंग्रेज़ी में)\n\n",
            "Portfolio ke kuch details English mein\n\n")[language(question)]
    return Response(status="answered", answer=lead + "\n\n".join(lines), sources=sources)
