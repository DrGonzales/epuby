"""Framework-freie Autor:innen-Logik: Parsen, Varianten, Umwandlung, Listenpflege."""

from __future__ import annotations

import unicodedata

AUTHOR_SEPARATOR = "; "


def parse_authors(value: str) -> list[str]:
    """Trennt Autor:innen an Semikolons; Kommas bleiben Teil des Namens.

    So bleibt „Fanu, Sheridan le“ ein Name. Der Import liefert die Namen
    bereits einzeln aus den ``dc:creator``-Einträgen.
    """
    return [a.strip() for a in value.split(";") if a.strip()]


def format_authors(authors: list[str]) -> str:
    """Mehrere Autor:innen als Text; Kommas bleiben Teil eines Namens."""
    return AUTHOR_SEPARATOR.join(authors)


def _tokens(value: str) -> tuple[str, ...]:
    """Vergleichstokens: Akzente weg, casefold, Nicht-Alphanumerisches trennt."""
    normalized = unicodedata.normalize("NFKD", value)
    without_marks = "".join(c for c in normalized if not unicodedata.combining(c))
    folded = without_marks.casefold()
    spaced = "".join(c if c.isalnum() else " " for c in folded)
    return tuple(part for part in spaced.split() if part)


def author_signature(name: str) -> tuple[str, ...]:
    """Vergleichsschlüssel für Schreibweisen desselben Namens.

    „Vorname Nachname“ und „Nachname, Vorname“ ergeben dieselbe Signatur;
    Reihenfolge ohne Komma bleibt bewusst erhalten.
    """
    text = " ".join(name.split())
    if not text:
        return ()
    parts = text.split(",")
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        return _tokens(parts[1]) + _tokens(parts[0])
    return _tokens(text)


def convert_author_name(name: str) -> str:
    """Wandelt zwischen „Vorname Nachname“ und „Nachname, Vorname“ um.

    Ein einzelnes Wort oder Namen mit mehreren Kommas haben keine eindeutige
    Umwandlung und liefern einen leeren Text.
    """
    text = " ".join(name.split())
    if not text:
        return ""
    parts = [p.strip() for p in text.split(",")]
    if len(parts) == 2:
        if not parts[0] or not parts[1]:
            return ""
        return f"{' '.join(parts[1].split())} {' '.join(parts[0].split())}"
    if len(parts) > 2:
        return ""
    words = text.split()
    if len(words) < 2:
        return ""
    surname = words[-1]
    given = " ".join(words[:-1])
    return f"{surname}, {given}"


def author_name_options(name: str, known_names: list[str]) -> list[str]:
    """Zielvorschläge: erkannte Bestandsvarianten plus Formumwandlung.

    Der bisherige Name selbst und Dubletten entfallen; sortiert wird
    case-insensitiv alphabetisch.
    """
    if not name.strip():
        return []
    signature = author_signature(name)
    options = {
        known
        for known in known_names
        if known.strip() and known != name and author_signature(known) == signature
    }
    converted = convert_author_name(name)
    if converted and converted != name:
        options.add(converted)
    return sorted(options, key=lambda s: (s.casefold(), s))


def replace_author(authors: list[str], old: str, new: str) -> list[str]:
    """Ersetzt exakt ``old`` durch ``new``; Ziel kommt höchstens einmal vor."""
    if not old or not new or old == new or old not in authors:
        return list(authors)
    result: list[str] = []
    new_seen = False
    for author in authors:
        if author == old or author == new:
            if not new_seen:
                result.append(new)
                new_seen = True
        else:
            result.append(author)
    return result


def append_authors(authors: list[str], new_authors: list[str]) -> list[str]:
    """Hängt fehlende Namen in Reihenfolge an, ohne Dubletten zu erzeugen."""
    result = list(authors)
    for raw in new_authors:
        name = raw.strip()
        if name and name not in result:
            result.append(name)
    return result


def dedupe_authors(authors: list[str]) -> list[str]:
    """Bereinigte, duplicate-freie Autorenliste in Eingabereihenfolge."""
    result: list[str] = []
    for raw in authors:
        name = raw.strip()
        if name and name not in result:
            result.append(name)
    return result


def updated_author_sort(old_authors: list[str], old_sort: str, new_authors: list[str]) -> str:
    """Sortiername: folgt neuem ersten Namen, sonst bestehenden Wert behalten."""
    old_first = old_authors[0] if old_authors else ""
    new_first = new_authors[0] if new_authors else ""
    if old_first != new_first:
        return new_first
    return old_sort
