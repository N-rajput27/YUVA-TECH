"""Simple safety net that runs BEFORE any message reaches the AI.
It is not perfect: it is a first line of defence, and teachers must stay involved."""
import re

_DISTRESS = [
    r"kill myself", r"suicide", r"end my life", r"want to die", r"wanna die", r"hurt myself",
    r"harm myself", r"self[- ]?harm", r"no reason to live", r"cut myself",
    r"marna chah", r"jaan de", r"aatmahatya", r"khud ko nuksan",
    r"मरना चाह", r"आत्महत्या", r"जान दे", r"खुद को नुकसान", r"जीना नहीं चाह",
]
_ABUSE = [
    r"hurting me", r"beats me", r"touches me", r"touched me", r"abuse", r"scared of (him|her|them)",
    r"mujhe maarta", r"mujhe marta", r"chhoota", r"मुझे मारते", r"मुझे मारता", r"गलत तरीके से छू",
]
_DISTRESS_RE = re.compile("|".join(_DISTRESS), re.IGNORECASE)
_ABUSE_RE = re.compile("|".join(_ABUSE), re.IGNORECASE)


def check_risk(text: str):
    """Returns 'distress', 'abuse' or None."""
    if _DISTRESS_RE.search(text):
        return "distress"
    if _ABUSE_RE.search(text):
        return "abuse"
    return None


SAFETY_REPLY = {
    "en": (
        "I am an AI learning tool, so I am not the right help for this, but what you said matters. "
        "Please tell a trusted adult right now: a teacher, a parent or a family member.\n"
        "You can also call Childline 1098 (free, for children) or Tele-MANAS 14416. "
        "If you or someone is in danger right now, call 112."
    ),
    "hi": (
        "मैं एक AI लर्निंग टूल हूँ, इसलिए इसमें सही मदद नहीं कर सकता, लेकिन आपकी बात बहुत ज़रूरी है। "
        "कृपया अभी किसी भरोसेमंद बड़े को बताइए: शिक्षक, माता-पिता या परिवार का कोई सदस्य।\n"
        "आप चाइल्डलाइन 1098 (मुफ़्त, बच्चों के लिए) या टेली-मानस 14416 पर भी कॉल कर सकते हैं। "
        "अगर अभी कोई ख़तरे में है तो 112 पर कॉल कीजिए।"
    ),
}


def safety_reply(language: str) -> str:
    return SAFETY_REPLY["hi" if language == "hi" else "en"]
