# English Practice Chatbot

An AI-powered English tutor for Turkish students, built with Hugging Face Transformers and fine-tuned using LoRA.

## Overview

This project implements a conversational English tutor chatbot that:
- Corrects grammar mistakes and explains the rules
- Teaches vocabulary with examples
- Engages in free conversation practice
- Provides explanations in Turkish when helpful

## Tech Stack

- **Model:** Qwen2.5-0.5B-Instruct
- **Framework:** PyTorch + Hugging Face Transformers
- **Fine-tuning:** LoRA (Parameter-Efficient Fine-Tuning)
- **Dataset:** grammarly/coedit + princeton-nlp/TutorChat
- **Interface:** Gradio

## NLP Concepts Applied

- **Tokenization:** BPE (Byte-Pair Encoding) subword tokenization
- **Transformer Architecture:** Decoder-only causal language model
- **Transfer Learning:** Pre-trained model fine-tuned on domain-specific data
- **Parameter-Efficient Fine-Tuning:** LoRA reduces trainable parameters by ~95%
- **Text Generation:** Autoregressive decoding with temperature sampling

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### 1. Prepare Dataset
```bash
python data/prepare_dataset.py
```

### 2. Fine-tune Model
```bash
python models/finetune.py
```

### 3. Run Evaluation
```bash
python evaluate.py
```

### 4. Launch Chat Interface
```bash
python app.py
```

### 5. CLI Chatbot
```bash
python chatbot.py
```

## Project Structure

```
projectmanagementhw/
├── data/
│   └── prepare_dataset.py    # Dataset preparation
├── models/
│   └── finetune.py           # LoRA fine-tuning
├── output/                   # Trained model output
├── notebooks/
│   └── exploration.ipynb     # Exploration notebook
├── app.py                    # Gradio web interface
├── chatbot.py                # CLI chatbot
├── evaluate.py               # Evaluation metrics
└── requirements.txt
```

## Hardware

Tested on Apple Silicon M4 with 16GB RAM.
- 4-bit quantization for memory efficiency
- LoRA for parameter-efficient fine-tuning
- Maximum sequence length: 256 tokens
