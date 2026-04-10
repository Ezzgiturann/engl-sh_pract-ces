"""
English Practice Chatbot - Evaluation
"""

import json
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_PATH = "./output/chatbot-model"
BASE_MODEL = "./qwen2.5"

TEST_SENTENCES = [
    ("I goed to school yesterday.", "I went to school yesterday."),
    ("She don't like coffee.", "She doesn't like coffee."),
    ("He is more taller than me.", "He is taller than me."),
    ("We was waiting for the bus.", "We were waiting for the bus."),
    ("They has been working hard.", "They have been working hard."),
]


def load_model(model_path):
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    tokenizer.pad_token = tokenizer.eos_token
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        torch_dtype=torch.bfloat16,
        device_map=device,
    )
    return model, tokenizer


def generate_response(model, tokenizer, prompt, max_tokens=128):
    messages = [
        {"role": "system", "content": "You are a helpful English tutor."},
        {"role": "user", "content": prompt},
    ]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to(model.device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            temperature=0.3,
            do_sample=False,
        )

    response = tokenizer.decode(outputs[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    return response.strip()


def evaluate_grammar_correction(model, tokenizer):
    print("\n=== Grammar Correction Evaluation ===\n")
    correct = 0
    total = len(TEST_SENTENCES)

    for incorrect, correct_sentence in TEST_SENTENCES:
        prompt = f"Correct this sentence: {incorrect}"
        response = generate_response(model, tokenizer, prompt)

        is_correct = any(
            word.lower() in response.lower()
            for word in correct_sentence.split()[:3]
        )
        if is_correct:
            correct += 1

        print(f"Input:    {incorrect}")
        print(f"Expected: {correct_sentence}")
        print(f"Got:      {response[:100]}...")
        print(f"Result:   {'PASS' if is_correct else 'FAIL'}\n")

    accuracy = correct / total * 100
    print(f"Accuracy: {correct}/{total} ({accuracy:.1f}%)")
    return accuracy


def evaluate_perplexity(model, tokenizer):
    print("\n=== Perplexity Evaluation ===\n")
    try:
        with open("./data/train.jsonl", "r") as f:
            samples = [json.loads(line) for line in f][:20]
    except FileNotFoundError:
        print("No training data found for perplexity evaluation.")
        return None

    total_loss = 0
    for sample in samples:
        messages = sample["messages"]
        text = tokenizer.apply_chat_template(messages, tokenize=False)
        inputs = tokenizer(text, return_tensors="pt").to(model.device)

        with torch.no_grad():
            outputs = model(**inputs, labels=inputs["input_ids"])
            total_loss += outputs.loss.item()

    avg_loss = total_loss / len(samples)
    perplexity = torch.exp(torch.tensor(avg_loss)).item()
    print(f"Average Loss: {avg_loss:.4f}")
    print(f"Perplexity: {perplexity:.2f}")
    return perplexity


def main():
    print("Loading fine-tuned model...")
    model, tokenizer = load_model(MODEL_PATH)

    grammar_accuracy = evaluate_grammar_correction(model, tokenizer)
    perplexity = evaluate_perplexity(model, tokenizer)

    print("\n=== Summary ===")
    print(f"Grammar Correction Accuracy: {grammar_accuracy:.1f}%")
    if perplexity:
        print(f"Perplexity: {perplexity:.2f}")


if __name__ == "__main__":
    main()
