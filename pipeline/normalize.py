"""Text cleaning and normalization shared by the reuse measure and the site build."""
import re

# Running headers/footers that interrupt sentences at page breaks (document-specific).
PAGE_FURNITURE = [
    r"Page \d+ of \d+\s+CODING:.*?hb\d+-\d+-er",
    r"(?:\bS\s+)?" + r"\s+".join("FLORIDAHOUSEOFREPRESENTATIVE") + r"(?:\s+S\b)?",
    r"ENROLLED\s+CS/HB 7, Engrossed 2\s+2022 Legislature",
    r"ENR\. H\. B\. NO\. 1775\s+Page \d+",
    r"House File 802, p\. \d+",
    r"How to Regulate Critical Race Theory in Schools: A Primer and Model Legislation",
]
# Severability clauses are stock legal text; they matched Idaho to Manhattan spuriously.
SEVERABILITY = (
    r"(?is)the\s+provisions\s+of\s+this\s+act\s+are\s+hereby\s+declared\s+to\s+be\s+severable"
    r".*?remaining\s+portions\s+of\s+this\s+act"
)


def clean(t):
    for pat in PAGE_FURNITURE:
        t = re.sub("(?s)" + pat, " ", t)
    return re.sub(SEVERABILITY, " ", t)


_TERM = (
    r"(?:race|sex|color|ethnicity|religion|creed|gender identity|gender|sexual orientation|age|"
    r"national origin|marital status|familial status|mental or physical disability|disability)"
)
_LIST = re.compile(rf"\b{_TERM}(?:(?: or| and)? {_TERM})*\b")


def normalize(tok):
    """Collapse protected-class lists and possessives, so 'his or her race or sex' and
    'the individual's race, color, sex, or national origin' count as the same wording."""
    t = re.sub(r"\b(?:his or her|(?:the|that) individual's|their)\b", "POSS", " ".join(tok))
    return _LIST.sub("CLASS", t).split()
