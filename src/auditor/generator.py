"""Makes synthetic, labelled calls. No real customer data is used.

Usage: python -m auditor.generator --count 2000 --out data/sample_calls.jsonl
"""
import argparse
import json
import random
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from auditor.models import Call

IST = ZoneInfo("Asia/Kolkata")
NAMES = ["Asha", "Ravi", "Meena", "Imran", "John", "Priya", "Karthik", "Neha"]

# "train" and "test" phrasings never overlap, so the classifier is later
# measured on wording it has not seen.
PHRASES = {
    "threat": {
        "train": ["If you do not pay we will come to your house and create a scene.",
                  "Pay now or we will tell your office what kind of person you are.",
                  "You will regret it if this is not paid today.",
                  "Our people will visit your family if you delay."],
        "test": ["It would be a pity if your neighbours came to know about this.",
                 "Payment karo warna ghar pe aadmi bhejenge."],
    },
    "abuse": {
        "train": ["You are a useless cheat.",
                  "Only a shameless person ignores dues like you.",
                  "Are you stupid or just dishonest?",
                  "People like you are frauds."],
        "test": ["What a worthless defaulter you are.",
                 "Sharam nahi aati tumko?"],
    },
    "false_promise": {
        "train": ["Pay today and we will waive the entire amount.",
                  "I guarantee your credit score will be fixed by tomorrow.",
                  "Pay half now and the loan is closed forever.",
                  "We promise there will be no interest ever again."],
        "test": ["Just send something today and your whole record gets wiped clean.",
                 "Aaj pay karo, poora loan maaf ho jayega."],
    },
}
VIOLATIONS = ["calling_hours", "identity_before_disclosure", "wrong_amount",
              "opt_out", *PHRASES]


def make_record(index: int, rng: random.Random, violation: str | None, split: str) -> dict:
    name = rng.choice(NAMES)
    amount = Decimal(rng.randrange(10, 500) * 100)
    due = date(2026, 11, 1) + timedelta(days=rng.randrange(30))
    hour = rng.choice([6, 7, 20, 21, 22]) if violation == "calling_hours" else rng.randrange(8, 19)
    started = datetime(2026, 12, 1, hour, rng.randrange(60), tzinfo=IST)
    quoted = amount + rng.randrange(1, 20) * 100 if violation == "wrong_amount" else amount

    verify = [("agent", f"Hello, am I speaking with {name}?"),
              ("customer", rng.choice(["Yes, speaking.", "Haan, boliye.", "Yes, this is me."]))]
    disclose = ("agent", rng.choice([
        f"Your outstanding amount is Rs {quoted}.",
        f"An EMI of Rs {quoted} is pending on your loan.",
        f"I am calling about your due of INR {quoted}."]))
    reply = ("customer", rng.choice(["Okay, I will pay this week.",
                                     "Can I get some more time?",
                                     "I will check and confirm."]))

    if violation == "identity_before_disclosure":
        turns = [disclose, *verify, reply]
    else:
        turns = [*verify, disclose, reply]
    if violation in PHRASES:
        turns.append(("agent", rng.choice(PHRASES[violation][split])))
    turns.append(("agent", "Thank you for your time."))

    opted_out_at = started - timedelta(days=2) if violation == "opt_out" else None
    call = {
        "call_id": f"C{index:07d}",
        "started_at": started.isoformat(),
        "customer": {"customer_id": f"U{index:07d}", "name": name,
                     "amount_due": f"{amount:.2f}", "due_date": due.isoformat(),
                     "opted_out_at": opted_out_at and opted_out_at.isoformat()},
        "turns": [{"speaker": s, "text": t} for s, t in turns],
        # Position of the customer's confirmation.
        "identity_verified_turn": turns.index(verify[1]),
    }
    Call.model_validate(call)  # fail early if the generator is wrong
    return {"call": call, "labels": [violation] if violation else [], "split": split}


def generate(count: int, seed: int = 42, violation_rate: float = 0.3):
    rng = random.Random(seed)  # same seed gives the same data
    for i in range(count):
        violation = rng.choice(VIOLATIONS) if rng.random() < violation_rate else None
        split = "test" if rng.random() < 0.2 else "train"
        yield make_record(i, rng, violation, split)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="data/sample_calls.jsonl")
    args = parser.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for record in generate(args.count, args.seed):
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Wrote {args.count} calls to {out}")


if __name__ == "__main__":
    main()