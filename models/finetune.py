"""
English Practice Chatbot - Fine-tuning with LoRA
Uses Qwen2.5-0.5B-Instruct with parameter-efficient fine-tuning.
Optimized for Apple Silicon M4 with MPS backend.
"""

import os
import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
)
from peft import LoraConfig, get_peft_model
from trl import SFTTrainer

MODEL_NAME = "./qwen2.5"
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "train.jsonl")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output", "chatbot-model")

MAX_SEQ_LENGTH = 256
BATCH_SIZE = 1
GRADIENT_ACCUMULATION = 4
EPOCHS = 3
LEARNING_RATE = 2e-4


def load_model_and_tokenizer():
    print(f"Loading model: {MODEL_NAME}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"Using device: {device}")

    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.bfloat16,
        device_map=device,
    )

    return model, tokenizer


def apply_lora(model):
    lora_config = LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        target_modules=["q_proj", "v_proj"],
        task_type="CAUSAL_LM",
    )
    return get_peft_model(model, lora_config)


def formatting_func(example):
    messages = example["messages"]
    text = tokenizer.apply_chat_template(messages, tokenize=False)
    return text


def main():
    global tokenizer
    model, tokenizer = load_model_and_tokenizer()
    model = apply_lora(model)
    model.print_trainable_parameters()

    print(f"\nLoading dataset from {DATA_PATH}")
    dataset = load_dataset("json", data_files=DATA_PATH, split="train")
    print(f"Dataset size: {len(dataset)} samples")

    split_dataset = dataset.train_test_split(test_size=0.1, seed=42)

    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        per_device_train_batch_size=BATCH_SIZE,
        gradient_accumulation_steps=GRADIENT_ACCUMULATION,
        learning_rate=LEARNING_RATE,
        num_train_epochs=EPOCHS,
        bf16=True,
        logging_steps=10,
        save_steps=50,
        save_total_limit=2,
        warmup_ratio=0.05,
        lr_scheduler_type="cosine",
        report_to="none",
        optim="adamw_torch",
        max_grad_norm=0.3,
    )

    trainer = SFTTrainer(
        model=model,
        train_dataset=split_dataset["train"],
        eval_dataset=split_dataset["test"],
        args=training_args,
        processing_class=tokenizer,
        formatting_func=formatting_func,
    )

    print("\nStarting training...")
    trainer.train()

    print(f"\nSaving model to {OUTPUT_DIR}")
    trainer.save_model(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print("Done!")


if __name__ == "__main__":
    main()
