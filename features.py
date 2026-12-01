"""
features.py -- sentence-level feature extraction.

Public API
----------
featurize(rec, prev=None, next_=None, opts=None) -> dict[str, float]
"""
import json
import re
from pathlib import Path

SENT_PATH = Path("sentences.jsonl")

# \w matches Unicode letters (e.g., Greek letters) and digits.
_TOKEN_RE = re.compile(r"\w+(?:['\u2019\.]\w+)*|[^\s]")

def tokenize(text: str, lowercase: bool = True):
    """Return a token list for `text`."""
    tokens = _TOKEN_RE.findall(text)
    if lowercase:
        return [t.lower() for t in tokens]
    return tokens

# ---------------------------------------------------------------- group: w
def feat_w(rec, prev, next_):
    """Unigram presence."""
    feats = {}
    for tok in tokenize(rec["text"], lowercase=True):
        feats[f"w={tok}"] = 1.0
    return feats

# ---------------------------------------------------------------- group: chem
def feat_chem(rec, prev, next_):
    """Word shape for tokens containing digits, preserving case and collapsing repeats."""
    feats = {}
    for tok in tokenize(rec["text"], lowercase=False):
        if any(c.isdigit() for c in tok):
            shape = "".join("d" if c.isdigit() else "X" if c.isupper() else "x" if c.islower() else c for c in tok)
            collapsed_shape = re.sub(r'(.)\1+', r'\1', shape)
            feats[f"chem={collapsed_shape}"] = 1.0
    return feats

# ---------------------------------------------------------------- group: reg
def feat_reg(rec, prev, next_):
    """Region feature (title / abstract / body)."""
    feats = {}
    region = rec.get("region")
    if region:
        feats[f"reg={region}"] = 1.0
    return feats

# ---------------------------------------------------------------- group: sec
def feat_sec(rec, prev, next_):
    """Section header classification."""
    feats = {}
    header = rec.get("header", "").lower()

    if not header:
        section = "none"
    elif re.search(r"introduction", header):
        section = "intro"
    elif re.search(r"experimental|materials|method|synthesis|preparation", header):
        section = "exp"
    elif re.search(r"computational|theory|calculation|model", header):
        section = "theory"
    elif re.search(r"result|discussion", header):
        section = "results"
    elif re.search(r"conclusion|summary|concluding", header):
        section = "concl"
    else:
        section = "other"

    feats[f"sec={section}"] = 1.0
    return feats

# ---------------------------------------------------------------- group: pos
def feat_pos(rec, prev, next_):
    """Relative position in the paper, bucket 0-9 (max 9)."""
    feats = {}
    idx = rec.get("idx", 0)
    total = rec.get("n_in_paper", 1)
    if total > 0:
        pos = int((idx / total) * 10)
        pos = min(9, max(0, pos))
        feats[f"pos={pos}"] = 1.0
    return feats

# ---------------------------------------------------------------- group: bi
def feat_bi(rec, prev, next_):
    """Bigram features using make_bigrams (Standard zip implementation)."""
    feats = {}
    tokens = tokenize(rec["text"], lowercase=True)
    # bigrams logic reproduced
    bigrams = zip(tokens, tokens[1:])
    for w1, w2 in bigrams:
        feats[f"bi={w1}_{w2}"] = 1.0
    return feats

# ---------------------------------------------------------------- registry
FEATURE_GROUPS = {
    "w": feat_w,
    "chem": feat_chem,
    "reg": feat_reg,
    "sec": feat_sec,
    "pos": feat_pos,
    "bi": feat_bi,
}

DEFAULT_OPTS = frozenset({"w"})

# ---------------------------------------------------------------- entry point
def featurize(rec, prev=None, next_=None, opts=None):
    """Turn one sentence record into a feature dict."""
    if opts is None:
        opts = DEFAULT_OPTS

    feats = {}
    for group in opts:
        fn = FEATURE_GROUPS.get(group)
        if fn is None:
            raise ValueError(f"unknown feature group: {group!r}")
        feats.update(fn(rec, prev, next_))
    return feats

if __name__ == "__main__":
    import itertools
    with SENT_PATH.open(encoding="utf-8") as f:
        for line in itertools.islice(f, 3):
            rec = json.loads(line)
            feats = featurize(rec, opts={"w", "reg", "sec", "pos", "bi"})
            print(f"\n--- {rec['paper']} #{rec['idx']} ---")
            #just print the structural features and take a look
            struct_feats = {k: v for k, v in feats.items() if k.startswith(("reg=", "sec=", "pos=", "bi="))}
            print(struct_feats)