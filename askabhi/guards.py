"""Local data-leak checks. Groq interprets the meaning of a request."""
import re
import unicodedata

from .schema import Response


def unsafe(value: str) -> bool:
    """Screen concrete contact values and credential formats without matching topics."""
    text = unicodedata.normalize("NFKC", value)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return bool(re.search(
        r"\S+@\S+\.\S+|(?:\d[ .()-]*){10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
        r"|\bBearer\s+[\w.\-+/=]{16,}|\b[A-Za-z0-9_-]{32,}\b",
        text,
    ))


def decline(language: str, status: str = "insufficient_context") -> Response:
    """Render a fixed, safe message using the planner's language selection."""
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
    return Response(status=status, answer=messages[status][("English", "Hindi", "Hinglish").index(language)])
