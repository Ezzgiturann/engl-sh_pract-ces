"""
English Practice Chatbot - Inference
Loads the fine-tuned model (base + LoRA adapter) and generates responses.
"""

import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

ADAPTER_PATH = "./output/chatbot-model"
BASE_MODEL = "./qwen2.5"

SYSTEM_PROMPT = (
    "You are a friendly English practice tutor for Turkish students. "
    "Correct their grammar mistakes, explain rules in Turkish when helpful, "
    "encourage conversation, and teach new vocabulary. "
    "Always be supportive and patient."
)


class EnglishTutorChatbot:
    def __init__(self, adapter_path=None, use_base=False):
        self.use_base = use_base

        if use_base:
            self.model_name = BASE_MODEL
            print(f"Loading base model: {self.model_name}")
        else:
            self.adapter_path = adapter_path or ADAPTER_PATH
            self.model_name = BASE_MODEL
            print(f"Loading base model + LoRA adapter from: {self.adapter_path}")

        print("Loading tokenizer...")
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name, local_files_only=True
        )
        self.tokenizer.pad_token = self.tokenizer.eos_token

        device = "mps" if torch.backends.mps.is_available() else "cpu"
        print(f"Using device: {device}")

        print("Loading base model...")
        self.base_model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            torch_dtype=torch.bfloat16,
            device_map=device,
            local_files_only=True,
        )

        if not use_base:
            print("Loading LoRA adapter...")
            self.model = PeftModel.from_pretrained(
                self.base_model,
                self.adapter_path,
                local_files_only=True,
            )
            self.model.eval()
        else:
            self.model = self.base_model
            self.model.eval()

        self.conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    def respond(self, user_input):
        self.conversation_history.append(
            {"role": "user", "content": user_input}
        )

        prompt = self.tokenizer.apply_chat_template(
            self.conversation_history, tokenize=False, add_generation_prompt=True
        )

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=256,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        full_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        assistant_reply = full_text[len(prompt):].strip()

        self.conversation_history.append(
            {"role": "assistant", "content": assistant_reply}
        )

        return assistant_reply

    def reset(self):
        self.conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]


if __name__ == "__main__":
    print("=== English Practice Chatbot ===")
    print("Type 'quit' to exit, 'reset' to clear conversation\n")

    bot = EnglishTutorChatbot()

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye! Keep practicing!")
            break
        if user_input.lower() == "reset":
            bot.reset()
            print("Conversation reset.")
            continue

        response = bot.respond(user_input)
        print(f"\nTutor: {response}\n")
