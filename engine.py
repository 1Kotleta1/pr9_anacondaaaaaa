"""Покемоны из csv, подбор по запросу как в лекции."""
from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "Pokemon.csv"
REVIEWS_PATH = BASE_DIR / "reviews.json"

STAT_ALIASES = {
    "атака": "attack",
    "attack": "attack",
    "защита": "defense",
    "defense": "defense",
    "спецатака": "sp_attack",
    "спец.атака": "sp_attack",
    "sp_attack": "sp_attack",
    "спецзащита": "sp_defense",
    "sp_defense": "sp_defense",
    "скорость": "speed",
    "speed": "speed",
    "hp": "hp",
    "жизни": "hp",
    "здоровье": "hp",
}

NUM_STATS = ("hp", "attack", "defense", "sp_attack", "sp_defense", "speed")

# Слова из score_row_for_query: если в запросе ни одного нет (и не «общий» короткий режим) —
# у всех почти одинаковая база + random, топ почти случайный.
_QUERY_TYPE_WORDS = (
    "огонь",
    "fire",
    "огненный",
    "вода",
    "water",
    "водный",
    "трава",
    "grass",
    "травяной",
    "электричество",
    "electric",
    "электрический",
    "псих",
    "psychic",
    "психический",
    "дракон",
    "dragon",
)
_QUERY_STAT_WORDS = (
    "сильный",
    "strong",
    "мощный",
    "быстрый",
    "fast",
    "скоростной",
    "живучий",
    "tank",
    "выносливый",
    "умный",
    "smart",
    "интеллектуальный",
)
_GENERIC_QUERIES = frozenset({"покемон", "pokemon", "кого", "выбери"})

RECOMMENDATION_INPUT_HELP = (
    "Типы в CSV на английском (см. колонки type1/type2). "
    "Бонусы за слова: огонь/fire, вода/water, трава/grass, электричество/electric, псих/psychic, дракон/dragon; "
    "для статов — сильный/быстрый/живучий/умный и англ. аналоги. "
    "Запрос короче 3 символов, одно слово вроде «покемон»/«кого», или длинный текст без этих слов — топ почти случайный."
)

_df: pd.DataFrame | None = None


def is_vague_recommendation_query(query: str) -> bool:
    """Если true то в топе в основном рандом."""
    q = query.strip().lower()
    if len(q) < 3 or q in _GENERIC_QUERIES:
        return True
    if any(w in q for w in _QUERY_TYPE_WORDS):
        return False
    if any(w in q for w in _QUERY_STAT_WORDS):
        return False
    return True


def get_df() -> pd.DataFrame:
    global _df
    if _df is None:
        _df = pd.read_csv(CSV_PATH)
    return _df


def _type2_str(row) -> str:
    t2 = row.get("type2")
    if pd.isna(t2) or t2 == "":
        return ""
    return str(t2)


def score_row_for_query(row: pd.Series, query: str) -> float:
    q = query.lower()
    score = 0.0

    if len(q) < 3 or q in _GENERIC_QUERIES:
        score = (
            row["attack"] * 0.2
            + row["speed"] * 0.2
            + row["hp"] * 0.1
            + random.uniform(0, 10)
        )
        return score

    if any(w in q for w in ("огонь", "fire", "огненный")):
        if row["type1"] == "fire" or row.get("type2") == "fire":
            score += 40
    if any(w in q for w in ("вода", "water", "водный")):
        if row["type1"] == "water" or row.get("type2") == "water":
            score += 40
    if any(w in q for w in ("трава", "grass", "травяной")):
        if row["type1"] == "grass" or row.get("type2") == "grass":
            score += 40
    if any(w in q for w in ("электричество", "electric", "электрический")):
        if row["type1"] == "electric" or row.get("type2") == "electric":
            score += 40
    if any(w in q for w in ("псих", "psychic", "психический")):
        if row["type1"] == "psychic" or row.get("type2") == "psychic":
            score += 40
    if any(w in q for w in ("дракон", "dragon")):
        if row["type1"] == "dragon" or row.get("type2") == "dragon":
            score += 50

    if any(w in q for w in ("сильный", "strong", "мощный")):
        score += row["attack"] * 0.4 + row["sp_attack"] * 0.2
    if any(w in q for w in ("быстрый", "fast", "скоростной")):
        score += row["speed"] * 0.6
    if any(w in q for w in ("живучий", "tank", "выносливый")):
        score += row["hp"] * 0.4 + row["defense"] * 0.2 + row["sp_defense"] * 0.1
    if any(w in q for w in ("умный", "smart", "интеллектуальный")):
        score += row["sp_attack"] * 0.5

    if score == 0:
        score = row["attack"] * 0.1 + row["speed"] * 0.1 + row["hp"] * 0.05

    score += random.uniform(0, 5)
    return score


def recommend(query: str, top_k: int = 5) -> list[dict]:
    df = get_df()
    raw: list[tuple[str, float, pd.Series]] = []
    for _, row in df.iterrows():
        s = score_row_for_query(row, query)
        raw.append((row["name"], s, row))

    if not raw:
        return []

    max_score = max(x[1] for x in raw) or 1.0
    raw.sort(key=lambda x: x[1], reverse=True)

    out = []
    for name, sc, row in raw[:top_k]:
        pct = 100.0 * sc / max_score
        out.append(
            {
                "name": name,
                "score": sc,
                "percent": pct,
                "type1": row["type1"],
                "type2": _type2_str(row),
                "hp": int(row["hp"]),
                "attack": int(row["attack"]),
                "defense": int(row["defense"]),
                "sp_attack": int(row["sp_attack"]),
                "sp_defense": int(row["sp_defense"]),
                "speed": int(row["speed"]),
            }
        )
    return out


def total_battle_stats(row: pd.Series) -> int:
    return sum(int(row[c]) for c in NUM_STATS)


def top_weak(top_k: int = 5) -> list[dict]:
    df = get_df()
    rows = []
    for _, row in df.iterrows():
        rows.append((total_battle_stats(row), row))
    rows.sort(key=lambda x: x[0])
    out = []
    for total, row in rows[:top_k]:
        out.append(
            {
                "name": row["name"],
                "total": total,
                "type1": row["type1"],
                "type2": _type2_str(row),
                "hp": int(row["hp"]),
                "attack": int(row["attack"]),
                "speed": int(row["speed"]),
            }
        )
    return out


def search_by_name(fragment: str) -> pd.DataFrame:
    df = get_df()
    frag = fragment.strip().lower()
    if not frag:
        return df.iloc[0:0]
    mask = df["name"].str.lower().str.contains(frag, na=False, regex=False)
    return df.loc[mask]


def resolve_stat_key(user_input: str) -> str | None:
    k = user_input.strip().lower()
    return STAT_ALIASES.get(k)


def filter_by_stat_range(stat: str, min_v: float, max_v: float) -> pd.DataFrame:
    df = get_df()
    if stat not in NUM_STATS:
        return df.iloc[0:0]
    m = (df[stat] >= min_v) & (df[stat] <= max_v)
    return df.loc[m]


def _load_reviews() -> dict:
    if not REVIEWS_PATH.exists():
        return {}
    try:
        with open(REVIEWS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}


def _save_reviews(data: dict) -> None:
    with open(REVIEWS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_review(pokemon_name: str, text: str) -> bool:
    df = get_df()
    key = pokemon_name.strip().lower()
    exact = df[df["name"].str.lower() == key]
    if exact.empty:
        return False
    canonical = str(exact.iloc[0]["name"])
    data = _load_reviews()
    lst = data.get(canonical, [])
    lst.append(text.strip())
    data[canonical] = lst
    _save_reviews(data)
    return True


def export_stats_csv(out_path: Path | None = None) -> Path:
    df = get_df()
    data = _load_reviews()
    out_path = out_path or (BASE_DIR / "pokemon_stats_export.csv")
    lines = ["name,type1,type2,total_stats,review_count\n"]
    for _, row in df.iterrows():
        name = row["name"]
        t2 = _type2_str(row)
        total = total_battle_stats(row)
        rc = len(data.get(name, []))
        lines.append(f"{name},{row['type1']},{t2},{total},{rc}\n")
    with open(out_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    return out_path
