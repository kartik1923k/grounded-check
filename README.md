# Grounded or not

Checks which claims in an AI answer a reference document supports. No dependencies, no API.

    python check.py examples/policy.txt examples/partial.txt            # one command
    python check.py examples/policy.txt examples/supported.txt --missing --json
    python -m pytest                                                    # tests

## How it works
1. Split the answer into sentences (one claim each) and the reference into sentences.
2. Find the reference sentence sharing the most content words (stopwords removed, light stemming).
3. Verdict by overlap: >=75% **supported**, 35-75% **partial**, 10-35% **unsupported**, <10% **off_topic**.
4. On the same topic, a different number or flipped negation makes it **contradicted**.
5. `--missing` lists reference sentences with numbers or rules (must/only/not) the answer never covers.

Examples in `examples/` (one supported, one unsupported, one partial, plus contradicts and off-topic).

## Where it gets things wrong
- Paraphrases: "money back" vs "refund" shares no words, so a true claim is called unsupported.
- Claims are whole sentences: a sentence mixing a true and a false fact is only "partial".
- Negation is a polarity flip, so "no refunds after 30 days" vs "refunds within 30 days" is not caught.
- Wrong-but-related words ("Tuesday" vs "Friday") are not caught unless they are numbers.
- Thresholds were tuned on five examples, so they are probably overfit.

## What I'd change
Replace word overlap with an entailment model (or an LLM judge) for the match step, and keep these deterministic checks only for numbers and negation.
