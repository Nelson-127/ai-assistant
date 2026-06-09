import re

_WIKI_PATTERN = re.compile(r"\[\[([^\]]+)\]\]")


def parse_wiki_targets(body: str) -> list[str]:
    """Extract [[targets]] from note body (title or numeric id)."""
    if not body:
        return []
    seen: set[str] = set()
    out: list[str] = []
    for match in _WIKI_PATTERN.finditer(body):
        raw = match.group(1).strip()
        if raw and raw not in seen:
            seen.add(raw)
            out.append(raw)
    return out
