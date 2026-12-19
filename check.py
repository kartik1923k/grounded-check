#!/usr/bin/env python3
"""Grounded-or-not: check which claims in an AI answer a reference text supports.

Usage:  python check.py REFERENCE.txt ANSWER.txt [--json] [--missing]

Deterministic, no dependencies. Each sentence of the answer is one claim.
Verdicts: supported | partial | unsupported | contradicted | off_topic
"""
import argparse, json, re, sys

STOPWORDS = set("""a an the and or but if of to in on at by for with from as is are was were be been being
am do does did have has had will would can could may might shall should you your we our us i it its this that
these those there their they them he she his her so than then also just any all each per about into over under
up out who whom what which when where how why please thank thanks""".split())
NEGATIONS = {"not", "no", "never", "none", "cannot", "without", "unable", "nonrefundable", "unavailable"}
NUMBER_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
NUMBER_WORDS.update({"thirty": "30", "sixty": "60", "ninety": "90", "fourteen": "14", "twenty": "20", "fifteen": "15"})
KEY_WORDS = {"must", "only", "required", "within", "cannot", "never", "not", "no"}

SUPPORTED_AT, PARTIAL_AT, TOPIC_AT = 0.75, 0.35, 0.10


def split_sentences(text):
    text = re.sub(r"\s+", " ", text.replace("\n", " ")).strip()
    parts = re.split(r"(?<=[.!?])\s+|;\s+", text)
    return [p.strip() for p in parts if len(p.strip()) > 2]


def normalize(s):
    s = s.lower().replace("can't", "can not").replace("cannot", "can not").replace("won't", "will not")
    return re.sub(r"n't\b", " not", s)


def stem(w):
    for suf in ("ies", "ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def analyze(sentence):
    s = normalize(sentence)
    words = re.findall(r"[a-z]+|\d+(?:\.\d+)?", s)
    numbers = {w for w in words if w[0].isdigit()} | {NUMBER_WORDS[w] for w in words if w in NUMBER_WORDS}
    negated = sum(w in NEGATIONS for w in words) % 2 == 1
    stems = {stem(w) for w in words
             if w not in STOPWORDS and w not in NEGATIONS and not w[0].isdigit() and w not in NUMBER_WORDS}
    return {"stems": stems, "numbers": numbers, "negated": negated}


def best_match(claim, ref_info):
    best, best_cov = None, -1.0
    for sent, info in ref_info:
        cov = len(claim["stems"] & info["stems"]) / max(len(claim["stems"]), 1)
        if cov > best_cov:
            best, best_cov = (sent, info), cov
    return best, best_cov


def judge(claim_text, ref_info):
    claim = analyze(claim_text)
    (sent, info), cov = best_match(claim, ref_info)
    out = {"claim": claim_text, "evidence": sent, "overlap": round(cov, 2)}
    if cov < TOPIC_AT:
        return {**out, "verdict": "off_topic", "evidence": None, "reason": "Nothing in the reference is about this."}
    if cov >= PARTIAL_AT:
        if claim["negated"] != info["negated"]:
            return {**out, "verdict": "contradicted", "reason": "Same topic, opposite polarity (negation differs)."}
        if claim["numbers"] and info["numbers"] and not claim["numbers"] <= info["numbers"]:
            return {**out, "verdict": "contradicted",
                    "reason": f"Numbers differ: answer {sorted(claim['numbers'])} vs reference {sorted(info['numbers'])}."}
    extra_nums = claim["numbers"] - info["numbers"]
    new_terms = sorted(claim["stems"] - info["stems"])
    if cov >= SUPPORTED_AT and not extra_nums:
        return {**out, "verdict": "supported", "reason": "Matches a reference sentence."}
    if cov >= PARTIAL_AT:
        why = "Partly matches the reference; not in it: " + ", ".join(new_terms + sorted(extra_nums))
        return {**out, "verdict": "partial", "reason": why}
    return {**out, "verdict": "unsupported", "reason": "Related words appear, but the claim itself is not in the reference."}


def missing_facts(ref_info, claims):
    """Reference sentences with numbers/rules that no claim in the answer covers."""
    claim_stems = [analyze(c)["stems"] for c in claims]
    missing = []
    for sent, info in ref_info:
        key = info["numbers"] or (set(re.findall(r"[a-z]+", normalize(sent))) & KEY_WORDS)
        if not key or not info["stems"]:
            continue
        covered = max((len(info["stems"] & cs) / len(info["stems"]) for cs in claim_stems), default=0)
        if covered < 0.5:
            missing.append(sent)
    return missing


def check(reference, answer, find_missing=False):
    ref_info = [(s, analyze(s)) for s in split_sentences(reference)]
    claims = split_sentences(answer)
    result = {"claims": [judge(c, ref_info) for c in claims]}
    if find_missing:
        result["missing"] = missing_facts(ref_info, claims)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reference"); ap.add_argument("answer")
    ap.add_argument("--json", action="store_true"); ap.add_argument("--missing", action="store_true")
    a = ap.parse_args()
    res = check(open(a.reference).read(), open(a.answer).read(), a.missing)
    if a.json:
        print(json.dumps(res, indent=2)); return
    for c in res["claims"]:
        print(f"[{c['verdict'].upper()}] {c['claim']}\n    {c['reason']}")
        if c["evidence"]:
            print(f"    evidence: {c['evidence']}")
    for m in res.get("missing", []):
        print(f"[MISSING] answer never mentions: {m}")


if __name__ == "__main__":
    main()
