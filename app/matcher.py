import json
import re
from difflib import SequenceMatcher

_WORD = lambda tok: re.compile(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])")


def _norm(s: str) -> str:
    s = s.lower().replace("µ", "u")
    s = re.sub(r"[^a-z0-9+]+", " ", s)
    s = re.sub(r"\b(\d+)\s*(mg|mcg|iu|ml|gm|g)\b", r"\1\2", s)
    s = re.sub(r"\b1g(?:m)?\b", "1000mg", s)
    return " ".join(s.split())


def _has(hay: str, tok: str) -> bool:
    if not tok:
        return False
    return bool(_WORD(tok).search(hay))


def _strength(generic: str) -> str | None:
    m = re.search(r"(\d+(?:mg|mcg|iu|ml))", generic)
    return m.group(1) if m else None


def _brands(row) -> list[str]:
    raw = row["brands"] if not isinstance(row, dict) else row.get("brands", [])
    if isinstance(raw, str):
        raw = json.loads(raw)
    return [_norm(b) for b in raw]


def score(hay: str, medicine) -> float:
    generic = _norm(medicine["generic_name"])
    brands = [b for b in _brands(medicine) if len(b) >= 3]
    strength = _strength(generic)
    brand_hit = any(_has(hay, b) for b in brands)
    tokens = [t for t in generic.split() if t not in {"and", "+"}]
    generic_hit = all(_has(hay, t) or t in hay for t in tokens)
    if not strength:
        strength_hit = True
    else:
        num = re.match(r"\d+", strength).group(0)
        strength_hit = _has(hay, strength) or strength in hay or _has(hay, num)

    if brand_hit and strength_hit:
        return 0.95
    if generic_hit and strength_hit:
        return 0.9
    if brand_hit and not strength:
        return 0.8
    ratio = SequenceMatcher(None, generic, hay).ratio()
    if ratio >= 0.55 and strength_hit:
        return ratio
    return 0.0


def match_record(record: dict, medicines) -> tuple[int | None, bool]:
    hay = _norm(
        " ".join(
            str(x)
            for x in (
                record.get("medicine_name"),
                record.get("generic_name"),
                record.get("brand"),
                record.get("pack_size"),
            )
            if x
        )
    )
    best_id, best = None, 0.0
    for m in medicines:
        s = score(hay, m)
        if s > best:
            best, best_id = s, m["id"]
    if best < 0.7:
        return None, True
    return best_id, False
