"""Split a trial's eligibility text into individual, typed criteria."""

import re
from collections.abc import Iterator
from dataclasses import dataclass, replace

from trialmatch_agent.models import Criterion, CriterionType

# CT.gov text is pandoc-flavoured markdown, so markers can arrive escaped
# ("1\.", "\-") when the source list was not a real markdown list.
_BULLET = re.compile(r"^(?:[*•-]|\\[*-]|\d+\\?[.)])(?:\s+(?P<text>.*))?$")

# An outline label ("A)", "4.2", "-") marks a heading the way a bullet does.
_OUTLINE_LABEL = re.compile(
    r"^(?:-+\s*|(?:[a-z]|[ivx]+|\d+)[.)]\s+|\d+(?:\.\d+)+\.?\s+)", re.IGNORECASE
)
# Up to three qualifier words ("Key", "Healthy Volunteer"), the section name,
# then, only after "criteria", a qualifier such as "(Phase 1)" or "for donors".
_HEADING = re.compile(
    r"""^(?P<qualifier>(?:[\w-]+\s+){0,3}?)
    (?P<section>non[-\s]?inclusion|inclusion|exclusion)s?
    (?P<criteria>\s+criteri(?:a|on))?
    (?P<suffix>.*)$""",
    re.IGNORECASE | re.VERBOSE,
)
_HEADING_SUFFIX = re.compile(
    r"(?:\s*\(.*\)|\s+(?:for|in)\s.*|\s*[-–].*)?", re.IGNORECASE
)
_HEADING_VERB = re.compile(r"\s+(?:are|include[sd]?|applicable)\b.*", re.IGNORECASE)
_HEADING_MAX_CHARS = 80
_HEADING_MARKUP = re.compile(r"[*_#\\\[\]<>]")
_COLON = re.compile(r"[:：]")

# Pandoc writes "<!-- -->" between two adjacent lists; it carries no text.
_LIST_SEPARATOR = re.compile(r"^<!--.*-->$")


@dataclass(frozen=True)
class _Heading:
    type: CriterionType


@dataclass(frozen=True)
class _Item:
    indent: int
    text: str
    is_bullet: bool


class _Blank:
    pass


_Line = _Heading | _Item | _Blank


def _heading_type(line: str) -> CriterionType | None:
    bullet = _BULLET.match(line)
    words = _HEADING_MARKUP.sub("", (bullet["text"] or "") if bullet else line).strip()
    label = _OUTLINE_LABEL.match(words)
    words = words[label.end() if label else 0 :].rstrip(".-– ")
    has_colon = words.endswith((":", "："))
    words = words.rstrip(":： ")
    if len(words) > _HEADING_MAX_CHARS:
        return None
    match = _HEADING.match(words)
    if match is None:
        return None
    qualifier, suffix = match["qualifier"], match["suffix"]
    if not match["criteria"]:
        # A bare section word with words around it is prose: "Prior
        # inclusion in this study", "Pregnant at inclusion".
        if qualifier or suffix:
            return None
    elif not (
        _HEADING_SUFFIX.fullmatch(suffix)
        or (has_colon and _HEADING_VERB.fullmatch(suffix))
    ):
        return None
    # "* not meeting inclusion criteria" is a criterion, so a bulleted
    # heading with qualifier words must end in a colon.
    if qualifier and (bullet or label) and not has_colon:
        return None
    if match["section"].lower() == "inclusion":
        return CriterionType.INCLUSION
    # "Non-inclusion criteria" is the French-style name for exclusion criteria.
    return CriterionType.EXCLUSION


def _item(indent: int, text: str) -> _Item:
    bullet = _BULLET.match(text)
    if bullet is None:
        return _Item(indent, text, is_bullet=False)
    return _Item(indent, (bullet["text"] or "").strip(), is_bullet=True)


def _classify(line: str) -> Iterator[_Line]:
    text = line.strip()
    if not text or _LIST_SEPARATOR.match(text):
        yield _Blank()
        return
    heading = _heading_type(text)
    if heading is not None:
        yield _Heading(heading)
        return
    indent = len(line) - len(line.lstrip())
    # Some trials put the first criterion on the heading line:
    # "Exclusion Criteria: None."
    head, *rest = _COLON.split(text, maxsplit=1)
    inline_heading = _heading_type(head + ":") if rest else None
    if inline_heading is not None:
        yield _Heading(inline_heading)
        text = rest[0].strip()
    yield _item(indent, text)


def _join_nested(parent: str, child: str) -> str:
    if not parent or not child:
        return parent or child
    separator = " " if parent[-1] in ".,:;" else "; "
    return parent + separator + child


def _join_wrapped(text: str, more: str) -> str:
    return f"{text} {more}" if text and more else text or more


def split_criteria(eligibility_text: str) -> list[Criterion]:
    """Split eligibility text into typed criteria, indexed in document order."""
    criteria: list[Criterion] = []
    section = CriterionType.UNKNOWN
    current: _Item | None = None
    after_blank = False

    def flush() -> None:
        if current is not None and current.text:
            criteria.append(
                Criterion(type=section, index=len(criteria), text=current.text)
            )

    for line in (
        line for raw in eligibility_text.splitlines() for line in _classify(raw)
    ):
        if isinstance(line, _Blank):
            after_blank = True
            continue
        if isinstance(line, _Heading):
            flush()
            section, current = line.type, None
        elif current is not None and line.indent > current.indent:
            join = _join_nested if line.is_bullet else _join_wrapped
            current = replace(current, text=join(current.text, line.text))
        elif current is not None and not line.is_bullet and not after_blank:
            current = replace(current, text=_join_wrapped(current.text, line.text))
        else:
            flush()
            current = line
        after_blank = False
    flush()
    return criteria
