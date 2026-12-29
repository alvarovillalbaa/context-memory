# Temporal memory

## Questions and order

1. Which updates does each strategy recover correctly?
2. Does that difference persist at a matched read budget?

## Hypotheses

Working interpretation of the [study scope](../../../docs/provenance/AI-05-context-memory.md). Explicit temporal selection may retain updates that compression loses.

## Reasoning

A summary and a structured store can spend different amounts of context on the same history.

## Method

Pair strategies on the same synthetic stories and report correctness and budget together. Use the [recorded method or acceptance criteria](../../../protocols/study.json). This outline leaves the original protocols and thresholds unchanged.

## Evidence and status

See the [study record](../../../README.md) and [supporting references](../../../REFERENCES.md) for existing results. The synthetic comparison cannot establish performance on private production histories. The next review should check the first question against the recorded assumptions before extending the comparison.
