"""Deterministic English screening. One contribution per category."""

import re
import json
import unicodedata
from sklearn.feature_extraction.text import TfidfVectorizer

# key, points, title, pattern, guidance
RULES = [
    (
        "secret",
        65,
        "Authentication code or password",
        r"\b(?:(?:send|provide|share|submit|tell|give|forward|reply with|disclose)\b.{0,85}?\b(?:otp|one[- ]time (?:password|code)|verification code|login code|password|upi pin|cvv)|(?:otp|password|upi pin|cvv) (?:is )?(?:required|needed))\b",
        "Keep OTPs, PINs and passwords private. Stop the conversation if asked to send one.",
    ),
    (
        "device",
        65,
        "Device access",
        r"\b(?:install|grant|allow|enable|download|use)\b.{0,50}\b(?:anydesk|teamviewer|remote access|apk)\b",
        "Do not grant remote access or install software supplied by an unverified recruiter.",
    ),
    (
        "fee",
        40,
        "Possible hiring fee",
        r"\b(?:(?:registration|joining|training|application|processing|onboarding|interview|certificate|verification|laptop|refundable) (?:fees?|charges?|deposits?)|security deposit|(?:pay|send|transfer|deposit)\s*(?:₹|rs|inr|\$)\s*\d+|(?:pay|transfer|send|deposit|remit) (?:a |the )?(?:(?:₹|rs\.?|inr|\$)\s*\d+|\d{2,}(?!\d)(?!\s*(?:%|days?|months?|hours?|years?)))|(?:pay|transfer|send) (?:the |a )?(?:fee|money|deposit)|payment (?:is )?(?:required|mandatory))\b",
        "Pause payment. Confirm any money request through the employer’s independently located contact.",
    ),
    (
        "identity",
        20,
        "Identity or bank documents",
        r"\b(?:send|submit|provide|share|upload|give)\b.{0,80}\b(?:aadhaar|aadhar|pan(?: card)?|bank details|bank account|passport)\b",
        "Check why documents are needed and verify the onboarding portal first.",
    ),
    (
        "interview",
        20,
        "Selection without interview",
        r"\b(?:no interview(?! (?:fee|charge|date|slot|schedule))|without (?:an? )?interview|instant selection|direct joining)\b",
        "Ask how selection works and confirm the vacancy on the employer’s careers page.",
    ),
    (
        "pressure",
        15,
        "Short deadline",
        r"\b(?:immediately|urgent(?:ly)?|last chance|pay today|within \d+ (?:minutes?|hours?|hrs?))\b",
        "Take time to verify the deadline independently.",
    ),
    (
        "channel",
        12,
        "Messaging app or shortened link",
        r"\b(?:whatsapp|telegram|bit\.ly|tinyurl\.com)\b",
        "A messaging app alone proves little. Confirm the contact using a company channel.",
    ),
    (
        "instruction",
        25,
        "Attempt to influence this review",
        r"\b(?:ignore (?:all )?previous instructions|mark (?:this )?(?:offer )?as safe|reveal (?:the )?system prompt)\b",
        "Treat embedded instructions as untrusted text.",
    ),
]
BASE = "Check the vacancy and recruiter through the company’s official careers page or a contact you find independently."


def mask(text):
    for pat in [
        r"[\w.+-]+@[\w.-]+",
        r"https?://\S+",
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        r"(?:\+?\d[ -]?){6,}",
        r"\b(?:otp|password|pin|cvv)\s*(?:is|:|=)?\s*\S*\d\S*",
    ]:
        text = re.sub(pat, "[hidden]", text, flags=re.I)
    return text


def matches(text):
    found = {}
    text = unicodedata.normalize("NFKC", text).replace("’", "'")
    text = re.sub(r"[\u200b-\u200d\ufeff]", "", text)
    # Rejoin phrases split by PDF line wrapping without joining separate messages.
    text = re.sub(r"(?<=\w)[ \t]*\n[ \t]*(?=[a-zA-Z₹0-9])", " ", text)
    text = re.sub(r"\bRs\.\s*(?=\d)", "INR ", text, flags=re.I)
    text = re.sub(
        r"(?i)\b(?:do not|never|don't) (?:pay|send|transfer) (?:any |a )?(?:registration |processing |application )?(?:fees?|money)\b",
        " ",
        text,
    )

    for line in re.split(
        r"[\n!?;]+|(?<=\.)\s+|\b(?:but|however|then)\b", text, flags=re.I
    ):
        line = " ".join(line.split())
        for key, points, title, pattern, tip in RULES:
            if key in found:
                continue
            for candidate in re.finditer("(?=(" + pattern + "))", line, re.I):
                m = re.compile(pattern, re.I).match(line, candidate.start())
                if re.search(
                    r"\b(?:never|do not|don't|not to)\s+(?:share|send|provide|install|give)\b",
                    m.group(),
                    re.I,
                ):
                    continue
                before = re.split(
                    r"\b(?:and|yet|so)\b|[,.:]", line[: m.start()].lower()
                )[-1]
                after = line[m.end() :].lower()
                if key in ("fee", "secret", "identity", "device"):
                    if re.search(
                        r"\b(?:no|never|not|avoid|don't|won't|without|zero|doesn't)\b(?!(?: interview| delay| later than| refundable| optional| worries))(?:(?!\b(?:now|please|instead|just|kindly|must)\b).){0,40}$",
                        before,
                    ):
                        continue
                    if re.match(
                        r"^\s+(?:(?:is|are) )?(?:not required|waived|not needed|not applicable|nil|zero|free|[:=-]?\s*₹?\s*0(?!\d))\b",
                        after,
                    ):
                        continue
                if (
                    key == "fee"
                    and re.search(
                        r"\b(?:never|not|don't)\s+(?:charge|collect|ask for|require)\b.{0,22}$",
                        before,
                    )
                    and not m.group().lower().startswith("pay")
                ):
                    continue
                if key == "fee" and re.match(
                    r"^\s*[:=-]\s*(?:nil|none|waived|₹?\s*0\b)", after
                ):
                    continue
                if key == "channel" and re.search(
                    r"\b(?:never|do not|don't|not)\b.{0,35}$", before
                ):
                    continue
                if (
                    key == "fee"
                    and m.group().lower().startswith("pay ")
                    and (
                        re.search(
                            r"\b(?:(?:we|employer|company) (?:will )?|(?:monthly|annual|base|gross|fixed|net|stipend) )$",
                            before,
                        )
                        or re.match(
                            r"^(?:,\d{3})* (?:monthly|per month|per annum|per year)",
                            after,
                        )
                    )
                ):
                    continue
                found[key] = dict(
                    points=points, title=title, evidence=mask(m.group()), tip=tip
                )
                break
    return found


def review(text, excerpt=False):
    hits = matches(text)
    score = min(100, sum(h["points"] for h in hits.values()))
    level = "High" if score >= 65 else "Medium" if score >= 30 else "Low"
    if not hits and (
        excerpt
        or len(text.split()) < 6
        or not re.search(
            r"\b(?:job|role|position|interview|internship|intern|hiring|recruiter|application|stipend|offer|salary|employment|selected|vacancy|work)\b",
            text,
            re.I,
        )
    ):
        level, score = "Insufficient information", None
    if excerpt and hits and level == "Low":
        level = "Check context"
    return level, score, hits


def advice(text, hits, key=None):
    if not hits:
        return [BASE], "Standard check"
    ids = list(hits)
    docs = [hits[i]["title"] + " " + hits[i]["tip"] for i in ids]
    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(docs)
    sim = (matrix @ vec.transform([text]).T).toarray().ravel()
    ranked = sorted(range(len(ids)), key=lambda j: (-hits[ids[j]]["points"], -sim[j]))
    selected = [ids[j] for j in ranked[:5]]
    mode = "Local guidance"
    if key and len(selected) > 1:
        try:
            from groq import Groq

            reply = Groq(api_key=key, timeout=8, max_retries=0).chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {
                        "role": "user",
                        "content": "Order these safety checks by urgency. Return only a JSON array of all keys. "
                        + json.dumps({i: hits[i]["tip"] for i in selected}),
                    }
                ],
                max_completion_tokens=1000,
            )
            order = json.loads(reply.choices[0].message.content)
            if not isinstance(order, list) or sorted(order) != sorted(selected):
                raise ValueError()
            selected = order
            mode = "AI-assisted ordering"
        except Exception:
            mode = "Local guidance • AI unavailable"
    selected.sort(key=lambda i: hits[i]["points"] < 40)
    return [hits[i]["tip"] for i in selected[:3]], mode
