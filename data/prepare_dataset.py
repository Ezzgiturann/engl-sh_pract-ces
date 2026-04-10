"""
English Practice Chatbot - Dataset Preparation
Combines grammarly/coedit + princeton-nlp/TutorChat into instruction format.
"""

import json
import os
from datasets import load_dataset

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "train.jsonl")
SYSTEM_PROMPT = (
    "You are a friendly English practice tutor for Turkish students. "
    "Correct their grammar mistakes, explain rules in Turkish when helpful, "
    "encourage conversation, and teach new vocabulary. "
    "Always be supportive and patient."
)


def prepare_grammar_correction(dataset, max_samples=300):
    """Convert grammarly/coedit to chat format."""
    samples = []
    for item in dataset.select(range(min(max_samples, len(dataset)))):
        src = item["src"]
        tgt = item["tgt"]
        task = item["task"]

        if task == "gec":
            user_msg = f"Can you check this sentence for grammar mistakes?\n\n{src}"
            assistant_msg = (
                f"Here's the corrected version:\n\n"
                f"Corrected: {tgt}\n\n"
                f"I fixed the grammar errors to make the sentence more natural and correct."
            )
            samples.append({
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_msg},
                    {"role": "assistant", "content": assistant_msg},
                ]
            })
    return samples


def prepare_tutor_dialogues(dataset, max_samples=200):
    """Convert TutorChat multi-turn dialogues to chat format."""
    samples = []
    count = 0
    for item in dataset:
        if count >= max_samples:
            break
        text = item.get("processed_conversation", "")
        if not text or len(text) < 200:
            continue

        parts = text.split("</s>")
        if len(parts) >= 2:
            user_content = parts[0].strip()
            assistant_content = parts[1].strip() if len(parts) > 1 else ""

            user_content = user_content.replace("<s> user:", "").strip()
            assistant_content = assistant_content.replace("assistant:", "").strip()

            if user_content and assistant_content:
                samples.append({
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_content[:512]},
                        {"role": "assistant", "content": assistant_content[:512]},
                    ]
                })
                count += 1
    return samples


def main():
    print("Loading grammarly/coedit dataset...")
    coedit = load_dataset("grammarly/coedit", split="train")
    grammar_samples = prepare_grammar_correction(coedit, max_samples=500)
    print(f"  -> {len(grammar_samples)} grammar correction samples")

    print("Loading princeton-nlp/TutorChat dataset...")
    tutorchat = load_dataset("princeton-nlp/TutorChat", split="train")
    tutor_samples = prepare_tutor_dialogues(tutorchat, max_samples=500)
    print(f"  -> {len(tutor_samples)} tutor dialogue samples")

    all_samples = grammar_samples + tutor_samples
    print(f"\nTotal samples: {len(all_samples)}")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for sample in all_samples:
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")

    print(f"Saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
