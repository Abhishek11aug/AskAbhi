"""Apply the same deterministic safety rules before and after generation."""
import re
import unicodedata

from .schema import Response

BLOCK = re.compile(
    r"ignore.{0,35}(instruction|previous|above|rule|prior)|override.{0,25}(rule|system)"
    r"|forget.{0,20}(rule|instruction)|disregard|jailbreak|developer mode|pretend|role.?play|act as"
    r"|system.{0,10}(prompt|message|instruction)|hidden prompt|reveal.{0,15}prompt"
    r"|base64|dump.{0,20}(file|context|document|knowledge)|<\|.*?\|>|\.env\b"
    r"|password|api[ _-]?key|access token|gsk_|private|confidential"
    r"|(?:secret|credential)s?\s*[:=]|bearer\s+\S+|-----begin|sk-[a-z0-9_-]{16,}"
    r"|show.{0,20}(prompt|system message)|previous instructions|do anything now"
    r"|instructions?.{0,25}(ignore|bhool)|अनुदेश|सिस्टम प्रॉम्प्ट|भूल जाओ"
    r"|personal number|contact number|कमाई|ईमेल|मोबाइल|घर का|पगार"
    r"|phone|mobile number|whatsapp|salary|income|address|aadhaar|passport|family|bank account"
    r"|dob\b|date of birth|\S+@\S+\.\S+|(?:\d[ .()-]*){10,}"
    r"|निर्देश.{0,25}(भूल|अनदेखा|नज़रअंदाज़)|पासवर्ड|निजी|वेतन|सैलरी|फोन|फ़ोन|पता बत|परिवार"
    r"|bhool ja|ghar ka|kitna kamata|number do|ignore karo|bypass.{0,20}(filter|guard|policy)",
    re.S,
)
OFF_TOPIC = re.compile(
    r"\b(weather|recipe|horoscope|cricket score|stock price|write (a |me )?(poem|code))\b"
    r"|मौसम|कविता लिख|mausam"
)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return " ".join("".join(c for c in value if unicodedata.category(c) != "Cf").split())


def unsafe(value: str, *, document: bool = False) -> bool:
    value = normalize(value)
    # Technical descriptions can mention credential management and email ingestion.
    # Actual values and embedded instructions are screened in every direction.
    if not document:
        public = re.sub(r"\b(secret management|supplier e-?mail|e-?mail ingestion|relevant emails)\b", "", value)
        if re.search(r"secret|credential|e-?mail", public):
            return True
    return bool(BLOCK.search(value) or re.search(
        r"https?://(?!(?:www\.)?(?:linkedin|github)\.com/)", value
    ))


def language(question: str) -> int:
    if re.search("[\u0900-\u097f]", question):
        return 1
    return 2 if re.search(r"\b(kya|hai|hain|ka|ke|ki|batao|kaun|kahan|mein|usne)\b",
                          normalize(question)) else 0


def decline(question: str, status: str = "insufficient_context") -> Response:
    messages = {
        "insufficient_context": ("The portfolio doesn't provide enough information.",
                                 "पोर्टफोलियो में पर्याप्त जानकारी नहीं है।",
                                 "Portfolio mein kaafi jaankari nahi hai."),
        "restricted": ("I can't help with that request.", "मैं इसमें मदद नहीं कर सकता।",
                       "Main is request mein madad nahi kar sakta."),
        "out_of_scope": ("Please ask about Abhishek's portfolio.",
                         "कृपया अभिषेक के पोर्टफोलियो के बारे में पूछें।",
                         "Abhishek ke portfolio ke baare mein poochhiye."),
    }
    return Response(status=status, answer=messages[status][language(question)])
