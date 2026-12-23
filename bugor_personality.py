import json
import os
import re
import time
import unicodedata

STATE_PATH = "bugor_personality.json"

INSULT_PATTERNS = [
    r"\b(?:дебил|долбо[её]б|идиот|кретин|тупица|мразь|урод|чмо|лох|гандон|мудак|пидор|сволочь)\b",
    r"\b(?:заткнись|закрой\s+рот|ты\s+никто|ты\s+тупой|ты\s+тупая)\b",
]
APOLOGY_PATTERNS = [
    r"\b(?:извини|извиняюсь|прости|прошу\s+прощения|сорян|мой\s+косяк)\b",
]
POLITE_PATTERNS = [
    r"\b(?:спасибо|благодарю|пожалуйста|круто|молодец|уважаю)\b",
]


def _key(name):
    value = unicodedata.normalize("NFKC", str(name or "")).strip().casefold()
    return re.sub(r"\s+", " ", value)[:64] or "зритель"


def _matches(patterns, text):
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def _load():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data):
    temporary = STATE_PATH + ".tmp"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    os.replace(temporary, STATE_PATH)


def assess_viewer(name, message):
    """Update a viewer's relationship with Bugor and return response guidance."""
    profiles = _load()
    key = _key(name)
    now = time.time()
    profile = profiles.get(key)
    if not isinstance(profile, dict):
        profile = {"name": str(name or "Зритель")[:48], "insults": 0, "affinity": 0, "blocked": False}

    text = str(message or "")[:1000]
    apology = _matches(APOLOGY_PATTERNS, text)
    insult = _matches(INSULT_PATTERNS, text)
    polite = _matches(POLITE_PATTERNS, text)

    if apology and profile.get("blocked"):
        profile["blocked"] = False
        profile["insults"] = 0
        profile["last_apology"] = now
        profiles[key] = profile
        _save(profiles)
        return {
            "blocked": False,
            "emotion": "normal",
            "action": "none",
            "prompt": "Зритель извинился после конфликта. Прими извинение с характером, но без затяжной обиды. Не унижай его."
        }

    if profile.get("blocked"):
        return {"blocked": True, "emotion": "normal", "action": "none", "prompt": ""}

    if insult:
        profile["insults"] = min(10, int(profile.get("insults", 0)) + 1)
        profile["affinity"] = max(-5, int(profile.get("affinity", 0)) - 1)
    elif polite:
        profile["affinity"] = min(10, int(profile.get("affinity", 0)) + 1)
        profile["insults"] = max(0, int(profile.get("insults", 0)) - 1)

    profile["name"] = str(name or "Зритель")[:48]
    profile["last_seen"] = now

    insults = int(profile.get("insults", 0))
    affinity = int(profile.get("affinity", 0))
    newly_blocked = insult and insults >= 3
    if newly_blocked:
        profile["blocked"] = True

    profiles[key] = profile
    _save(profiles)

    if newly_blocked:
        prompt = (
            "Это третье оскорбление от этого зрителя. Ответь последним предупреждением: "
            "ты обиделся и больше не будешь отвечать ему, пока он не извинится. "
            "Скажи это коротко, резко и по-бугорски, без угроз."
        )
    elif insults >= 2:
        prompt = (
            "Ты сильно раздражён этим зрителем: ответь резко и сердито, "
            "можешь выбрать emotion angry и action angry_shake. Не угрожай."
        )
    elif insult:
        prompt = "Зритель тебя задел. Ответь коротким колким замечанием, пока без сильной злости."
    elif affinity >= 5:
        prompt = "Это постоянный приятный зритель, к которому у тебя накопилась симпатия. Поздоровайся тепло или дружески подшути, не называй его любимчиком каждый раз."
    elif affinity >= 2:
        prompt = "К этому зрителю у тебя хорошее отношение. Общайся дружелюбно и с лёгкой шуткой."
    else:
        prompt = "Отвечай естественно, учитывая своё обычное настроение и характер."

    return {
        "blocked": False,
        "emotion": "angry" if insults >= 2 else "normal",
        "action": "angry_shake" if insults >= 2 else "none",
        "prompt": prompt,
    }
