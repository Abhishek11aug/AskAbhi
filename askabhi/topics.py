"""Match broad portfolio questions against the local Markdown catalogue."""
import re
from collections.abc import Iterable

from .documents import Chunk
from .guards import language, normalize, unsafe
from .schema import Response, Source


# Only broad questions composed of topic words and conversational fillers qualify
# for the extractive fallback. Specific claims must still pass semantic retrieval.
TOPICS = {
    "about_me.md": "intro introduction profile bio background परिचय",
    "personal_projects.md": "project projects प्रोजेक्ट प्रोजेक्ट्स",
    "experience.md": "experience internship internships अनुभव",
    "technical_skills.md": "skills skill stack कौशल",
    "education.md": "education studies padhai padhayi शिक्षा पढ़ाई",
    "hobbies.md": "hobbies hobby hobbie hobies hobbys shauk शौक",
    "interests.md": "interests interest intrest intrests interesets रुचि रुचियां रुचियाँ",
    "achievements.md": "achievements achievement",
}
FILLERS = set("""
hello hi hey ai please can could you tell me us something about show list give what who
is are his him of and or also has did he built work personal side technical professional
tech some the a an in detail details abhishek abhisheks goyal abhi your yourself
ke ki ka uski uske uska iski iske iska bare baare mein mai batao btao bataiye bataye
bata batana b kya hai hain kaun aur thoda bhi wagera vagera wagaira waqera etc
अभिषेक के की का बारे में और बताओ बताइए है हैं कौन उनके उसकी उसके क्या
""".split())


def overview(question: str, chunks: Iterable[Chunk], limit: int) -> list[Chunk]:
    """Balance broad topic matches so one document cannot consume all slots."""
    text = re.sub(r"['’]s\b", "", normalize(question))
    # Match the phrase before removing filler words. "Personal projects" and
    # "project info" must keep their own subjects.
    text = re.sub(
        r"\b(?:personal|public|basic|general)[ -]+(?:info(?:rmation)?|details?|bio|profile|jaankari|jankari)\b"
        r"|व्यक्तिगत जानकारी|सामान्य जानकारी", "intro", text,
    )
    words = set(re.sub(r"[.,!?।:/&+()-]", " ", text).split())
    remaining = words - FILLERS
    files = []
    for name, aliases in TOPICS.items():
        matched = remaining.intersection(aliases.split())
        if matched:
            files.append(name)
            remaining -= matched
    if remaining:
        # Match specific employers and named projects by heading rather than returning
        # a generic overview. Never drop an unknown qualifier like "salary" or "CEO".
        if len(remaining) > 5 or not any(len(word) >= 3 for word in remaining):
            return []
        candidates = []
        for chunk in chunks:
            heading = set(re.findall(r"\w+", normalize(chunk.heading)))
            if files and chunk.file not in files:
                continue
            if remaining <= heading and not unsafe(chunk.passage, document=True):
                candidates.append(chunk)
        return candidates[:limit]
    if not files and words.intersection({"abhishek", "abhi", "अभिषेक", "yourself"}):
        files.append("about_me.md")
    elif files and re.search(r"(?:ba+re (?:me|mein|mai) (?:batao|btao)|about abhishek) .+", text):
        if "about_me.md" not in files:
            files.insert(0, "about_me.md")
    if "personal_projects.md" in files and "work" in words:
        files[files.index("personal_projects.md")] = "work_projects.md"
    groups = {name: [] for name in files}
    for c in chunks:
        if c.file in groups and not unsafe(c.passage, document=True):
            groups[c.file].append(c)
    # The second hobbies section contains music, distinct from technical interests.
    if "hobbies.md" in groups:
        groups["hobbies.md"].sort(key=lambda c: "music" not in c.heading.lower())
    return [group[i] for i in range(limit) for group in groups.values() if i < len(group)][:limit]


def excerpts(question: str, chunks: list[Chunk], *, detailed: bool = False) -> Response | None:
    """Fallback for a known overview only. Preserve complete source sentences and dates."""
    lines, sources = [], []
    for c in chunks:
        sentences = re.split(r"(?<=\.)\s+(?=[A-Z])", c.text)
        sentence = " ".join(sentences[:2 if detailed else 1])
        if len(chunks) == 1 and len(c.text) < 2000 and ".md" not in c.text and not unsafe(c.text):
            sentence = c.text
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
