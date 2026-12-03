"""Scores the classifier on wording it was not trained on.

Usage: python -m auditor.classifier.evaluate
"""
from sklearn.metrics import classification_report

from auditor.classifier.model import load_model
from auditor.generator import PHRASES

HELD_OUT = {
    "threat": ["Your neighbours will get to know everything.",
               "We will come to your shop and shout.",
               "Paisa nahi diya to ghar pe log aayenge."],
    "abuse": ["You are such a stupid cheat.",
              "No shame, no honesty in you.",
              "Tum jaise bekaar log kabhi nahi dete."],
    "false_promise": ["I guarantee the full loan will be waived.",
                      "Pay today and your score becomes perfect.",
                      "Thoda sa do aur poora loan khatam."],
    "none": ["When would be a good time to pay?",
             "You can pay online using the link.",
             "Thank you, have a good day.",
             "Kripya apna payment is hafte kar dijiye.",
             "A penalty may be charged as per the agreement.",
             "We will send the statement to your email."],
}


def held_out_data() -> tuple[list[str], list[str]]:
    texts, labels = [], []
    for label, items in HELD_OUT.items():
        extra = PHRASES.get(label, {}).get("test", [])
        for text in [*items, *extra]:
            texts.append(text)
            labels.append(label)
    return texts, labels


def main():
    texts, labels = held_out_data()
    predicted = load_model().predict(texts)
    print(classification_report(labels, predicted, zero_division=0))
    for text, want, got in zip(texts, labels, predicted):
        if want != got:
            print(f"MISSED  want={want:<14} got={got:<14} {text}")


if __name__ == "__main__":
    main()
