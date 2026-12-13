import json
from functools import lru_cache
from pathlib import Path

SUPPORTED_LANGUAGES = ("fr", "en", "ar")
TRANSLATIONS_DIR = Path(__file__).resolve().parent.parent / "translations"


def normalize_lang(lang: str | None, default: str = "fr") -> str:
    if not lang:
        return default
    code = lang.strip().lower()[:2]
    return code if code in SUPPORTED_LANGUAGES else default


@lru_cache(maxsize=8)
def load_translations(lang: str) -> dict:
    code = normalize_lang(lang)
    path = TRANSLATIONS_DIR / f"{code}.json"
    if not path.exists():
        path = TRANSLATIONS_DIR / "fr.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def clear_translation_cache() -> None:
    load_translations.cache_clear()
