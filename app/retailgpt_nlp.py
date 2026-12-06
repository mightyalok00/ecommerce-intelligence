"""Local text preprocessing and conservative extractive response decoding."""

import json
import re
import unicodedata

SECRET = re.compile(
    r"sk-or-v1-[A-Za-z0-9]+|(?:api[_ -]?key|password|bearer|secret)"
    r"\s*[:=]\s*\S+|bearer\s+[A-Za-z0-9._~-]{12,}", re.I
)
TOKEN = re.compile(r"\b[\w]+(?:[.-][\w]+)*\b", re.UNICODE)
MAX_QUESTION = 1000


def normalize_text(text):
    value = unicodedata.normalize("NFKC", text)
    value = "".join(
        char for char in value
        if unicodedata.category(char) not in {"Cf", "Cc"} or char.isspace()
    )
    return " ".join(value.split())


def tokenize(text):
    return TOKEN.findall(normalize_text(text).casefold())


def prepare_question(question):
    if not isinstance(question, str) or len(question) > MAX_QUESTION:
        raise ValueError("Enter a question of 1–1,000 characters.")
    normalized = normalize_text(question)
    if SECRET.search(normalized):
        raise ValueError("Do not submit credentials or secrets in chat.")
    if not normalized or len(normalized) > MAX_QUESTION:
        raise ValueError("Enter a question of 1–1,000 characters.")
    return normalized


def safe_history_question(question):
    try:
        return prepare_question(question)
    except ValueError:
        return "[Invalid or credential-like input removed]"


def evidence_units(answer, rows, source):
    """Build stable citation IDs and keep values in server-generated evidence."""
    units = [{"id": "E1", "text": answer, "source": source}]
    for row in rows[:24]:
        units.append({
            "id": f"E{len(units) + 1}",
            "text": json.dumps(row, ensure_ascii=False, allow_nan=False),
            "source": source,
        })
    return units


def decode_selection(text, units):
    """The LLM selects evidence IDs; only server-owned evidence becomes the answer."""
    if not isinstance(text, str) or len(text) > 4000 or SECRET.search(normalize_text(text)):
        raise ValueError("Invalid provider output.")
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key.")
            result[key] = value
        return result
    data = json.loads(text, object_pairs_hook=unique_pairs)
    if not isinstance(data, dict) or set(data) != {"evidence_ids"}:
        raise ValueError("Invalid evidence selection schema.")
    ids = data["evidence_ids"]
    if not isinstance(ids, list) or not 1 <= len(ids) <= 5:
        raise ValueError("Invalid evidence selection count.")
    if not all(isinstance(item, str) for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("Invalid evidence IDs.")
    allowed = {unit["id"]: unit for unit in units}
    if any(item not in allowed for item in ids):
        raise ValueError("Unknown evidence citation.")
    return "\n".join(f"{allowed[item]['text']} [{item}]" for item in ids)
