"""
Base vs Fine-tuned Model Comparison
Runs the same prompts through both models and compares responses.
"""

import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

BASE_MODEL = "./qwen2.5"
ADAPTER_PATH = "./output/chatbot-model"

SYSTEM_PROMPT = (
    "You are a friendly English practice tutor for Turkish students. "
    "Correct their grammar mistakes, explain rules in Turkish when helpful, "
    "encourage conversation, and teach new vocabulary. "
    "Always be supportive and patient."
)

TEST_PROMPTS = [
    "I goed to school yesterday. Is this correct?",
    "She don't like coffee.",
    "What does ubiquitous mean?",
    "He is more taller than me.",
    "Let's practice English together!",
]


def load_base_model():
    print("Loading base model...")
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, local_files_only=True)
    tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.bfloat16,
        device_map=device,
        local_files_only=True,
    )
    model.eval()
    return model, tokenizer, device


def load_finetuned_model(base_model, device):
    print("Loading fine-tuned model (LoRA adapter)...")
    model = PeftModel.from_pretrained(
        base_model,
        ADAPTER_PATH,
        local_files_only=True,
    )
    model.eval()
    return model


def generate_response(model, tokenizer, prompt, device):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt").to(device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=128,
            temperature=0.3,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )

    full_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    response = full_text[len(text):].strip()
    return response


def main():
    base_model, tokenizer, device = load_base_model()
    ft_model = load_finetuned_model(base_model, device)

    print("\n" + "=" * 70)
    print("BASE vs FINE-TUNED MODEL COMPARISON")
    print("=" * 70)

    for i, prompt in enumerate(TEST_PROMPTS, 1):
        print(f"\n{'=' * 70}")
        print(f"Prompt {i}: {prompt}")
        print(f"{'=' * 70}")

        print("\n[BASE MODEL]")
        base_response = generate_response(base_model, tokenizer, prompt, device)
        print(base_response[:200])

        print("\n[FINE-TUNED MODEL]")
        ft_response = generate_response(ft_model, tokenizer, prompt, device)
        print(ft_response[:200])

        print()
        print("-" * 70)


if __name__ == "__main__":
    main()
