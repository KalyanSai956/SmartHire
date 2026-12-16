"""Deterministic fact guard: an AI rewrite may rephrase, never add or upgrade a claim."""
import re

from .matching import PATTERN

# Words a rewrite may introduce. No ownership or outcome verbs (led, owned, improved).
NEW = set("a an the and to for with by of in on that which using used use applied "
          "supporting support enabling enable".split())
# Filler a rewrite may drop.
WEAK = set("i a an the and was were am is responsible for worked working on of in to "
           "that which also successfully various utilized utilizing making made use".split())
# Qualifiers which limit ownership or certainty. These must survive.
HEDGE = set("assisted helped contributed participated collaborated supported team not no "
            "never without planned prototype some partially intern".split())


def words(text):
    return [w.rstrip(".") for w in re.findall(r"[a-z][a-z0-9+#./'-]*", text.lower())]


def numbers(text):
    return re.findall(r"[$€£₹]?\d[\d,.]*\s?(?:%|[kKmMbBx]\b|\+)?", text.rstrip("."))


def safe(source, text):
    old, new = set(words(source)), set(words(text))
    return (
        bool(text.strip())
        and len(text) <= len(source) + 120
        and numbers(source) == numbers(text)
        and set(PATTERN.findall(source.lower())) == set(PATTERN.findall(text.lower()))
        and not (new - old - NEW)
        and not (old - new - WEAK)
        and (HEDGE & old) <= new
    )
