Submission Header: Problem 4 - AI Voice Agent Safety \& Invariant Verification
Candidate Name: DEVENDHIRAN G
Institution \& Roll Identifier: MADRAS INSTITUTE OF TECHNOLOGY, ANNA UNIVERSITY \& 2023503705
GitHub Repository Link: https://github.com/devendhiran0508/yubi-challenge
Target Commit Hash: 84ced10ca3095570ab16fbbfa226184361edae07

## 1\. Problem Definition

An automated voice agent makes 100,000 calls a day. Each needs auditing for policy and safety breaches, with evidence a person can check. I assumed loan-collection calls, already transcribed to text.

## 2\. Solution Approach and Use Case

1. A compliance reviewer runs one command on a file of calls.
2. Rules check calling hours, identity before disclosure, amounts and opt-out.
3. A classifier checks agent speech for threats, abuse and false promises.
4. Confident findings are flagged; uncertain ones go to review.
5. The reviewer confirms or rejects each case with the exact sentence in view.

Trade-offs: rules where answers are exact, because they are explainable; a small classifier instead of a large model, for speed and offline use. A call that fails to parse is reported as unaudited, never treated as clean.

## 3\. User Interface

A Streamlit dashboard shows counts per rule, unaudited calls, and pending cases ordered by severity, with Confirm and Reject buttons. A FastAPI service offers the same operations.

## 4\. Architecture and Technical Approach

Each call is a validated object C. Each rule is a function f(C, policy) returning violations. The classifier gives a probability per violation class: 0.80 or more is flagged, 0.50 to 0.80 goes to review.

* Pydantic: strict schemas, timezone-aware times, Decimal money.
* TF-IDF character n-grams with logistic regression: tolerates spelling variants and Hinglish; trains at start-up.
* multiprocessing: calls are independent; results keep input order.
* SQLite: no server; a unique key prevents duplicates and preserves decisions.

## 5\. Invariants, Concurrency and Edge Conditions

* A call is flagged for timing exactly when it starts outside 08:00-19:00 IST (property-tested).
* Parallel and single-process runs give identical results (tested).
* Re-auditing never duplicates a violation or erases a decision.
* The optional LLM can annotate a case but cannot remove it.

Adversarial tests cover boundary times, UTC input, amount formats, instructions inside a transcript, very long turns and malformed lines. Four known gaps are recorded as expected failures: amounts in English words, amounts in Hindi words, disclosure without an amount, and opt-out spoken during a call.

## 6\. Empirical Benchmarks

Machine: Windows 11, 12 logical CPUs, 8.2 GB RAM, Python 3.12; 100,000 short synthetic calls.

|Workers|Seconds|Calls/s|Peak memory (summed)|
|-|-|-|-|
|1|88.4|1131|180 MB|
|4|41.5|2411|872 MB|
|12|71.7|1395|1855 MB|

Per-call latency: \[P50 0.58 ms / P95 0.85 ms / P99 1.53 ms from benchmarks/latency.py].

First Docker build and run: 2 min 52 s, after splitting dependencies (previously 5 min 11 s).

Hard rules: precision and recall 1.00 on generated data. This only shows they match the generator, which was written alongside them.

Classifier on 21 hand-written sentences absent from training:

* 15 violations: 6 flagged, 8 sent to review, 1 missed.
* 6 normal: none flagged, 2 sent to review.

On the generator's unseen phrasings, none were auto-flagged. The classifier is a triage aid, not a reliable detector.

LLM (qwen2.5:1.5b): 19/33 checks correct, catching 3 of 15 violations; always answering "no" scores 18/33. It is disabled by default.

## 7\. Trade-offs and Scalability Limits

* Memory for speed: each worker loads its own model.
* Simplicity over durability: files and SQLite, no queue.

At 10x (1 million calls a day), I expect these limits (not load-tested): the input is queued in memory faster than it is processed; SQLite allows one writer; the review queue grows with volume; speech-to-text would cost far more than auditing. Remedies: a message queue with bounded consumers, partitioned workers, PostgreSQL, and more labelled data to shrink the review queue.

## 8\. AI Assistance Audit Log

Tools: Claude (Anthropic) generated most of the code, tests and this draft; I ran, checked and integrated it. Ollama with qwen2.5:1.5b was evaluated as a judge.

Flaw found: the AI-written amount regex missed "inr12000" and read "Rs 12k" as 12. Earlier tests passed. Adversarial tests exposed both; the pattern was changed to allow no space after the currency and to handle k, thousand, lakh and crore.

A second one: the first Docker image installed dashboard packages for the audit run and took 5 min 11 s. Timing a clean build exposed it; dependencies were split by stage.

