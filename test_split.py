"""
test_split.py -- Data split statistics for the report.

Generates three tables:
1. Papers and sentences per split.
2. Papers per annotator per split (stratification check).
3. Label distribution and percentage per split (class balance check).
"""

import json
from collections import Counter, defaultdict
from pathlib import Path

SENT_PATH = Path("sentences.jsonl")
SPLIT_PATH = Path("split.json")


def main():
    #load split mapping
    with SPLIT_PATH.open(encoding="utf-8") as f:
        split = json.load(f)

    split_of_paper = {}
    for name, papers in split.items():
        for p in papers:
            split_of_paper[p] = name

    #initialize counters
    split_papers = defaultdict(set)  # paper count per split
    split_sentences = Counter()  # sentence count per split
    ann_papers = defaultdict(set)  # (annotator, split) -> set of papers
    label_counts = defaultdict(Counter)  # split -> Counter of labels

    #process sentences
    with SENT_PATH.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            p = r["paper"]
            if p not in split_of_paper:
                continue
            s = split_of_paper[p]

            # populate sets and counters
            split_papers[s].add(p)
            split_sentences[s] += 1
            ann_papers[(r["annotator"], s)].add(p)
            label_counts[s][r["label"]] += 1

    order = ["train", "dev", "test"]

    # ---------------------------------------------------------
    # table 1: Papers and sentences
    # ---------------------------------------------------------
    print("\n### Table 1: Papers and Sentences per Split")
    print(f"{'split':<8} | {'papers':>7} | {'sentences':>9}")
    print("-" * 30)
    for s in order:
        print(f"{s:<8} | {len(split_papers[s]):>7} | {split_sentences[s]:>9}")

    # ---------------------------------------------------------
    # table 2: Annotator distribution
    # ---------------------------------------------------------
    print("\n### Table 2: Papers per Annotator per Split")
    annotators = sorted({ann for ann, _ in ann_papers.keys()})
    print(f"{'annotator':<10} | {'train':>5} | {'dev':>5} | {'test':>5}")
    print("-" * 35)
    for ann in annotators:
        counts = [len(ann_papers[(ann, s)]) for s in order]
        print(f"{ann:<10} | {counts[0]:>5} | {counts[1]:>5} | {counts[2]:>5}")

    # ---------------------------------------------------------
    # table 3: Label distribution
    # ---------------------------------------------------------
    print("\n### Table 3: Label Distribution (Count and Percentage)")
    all_labels = sorted({lab for c in label_counts.values() for lab in c})

    #print header
    header = f"{'label':<6} | " + " | ".join([f"{s + ' (%)':<13}" for s in order])
    print(header)
    print("-" * len(header))

    for lab in all_labels:
        row = f"{lab:<6} | "
        for s in order:
            total = split_sentences[s]
            c = label_counts[s][lab]
            pct = (c / total * 100) if total else 0.0

            # Highlight Mod row if it falls outside 5%-15%
            flag = ""
            if lab == "Mod" and not (5.0 <= pct <= 15.0):
                flag = " (!)"

            row += f"{c:>5} ({pct:>4.1f}%){flag:<2} | "
        print(row)

    print("\nNote: (!) indicates a class outside the 5%-15% range for 'Mod'.")


if __name__ == "__main__":
    main()