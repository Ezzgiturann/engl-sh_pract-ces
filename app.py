"""
English Practice Chatbot - Gradio Web Interface
"""

import gradio as gr
from chatbot import EnglishTutorChatbot

bot = None


def initialize_bot():
    global bot
    if bot is None:
        bot = EnglishTutorChatbot()
    return bot


def respond(message, history):
    chatbot = initialize_bot()

    chatbot.reset()

    for user_msg, assistant_msg in history:
        chatbot.respond(user_msg)

    response = chatbot.respond(message)
    return response


def reset_conversation():
    global bot
    if bot is not None:
        bot.reset()
    return [], ""


with gr.Blocks(title="English Practice Chatbot", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# English Practice Chatbot")
    gr.Markdown(
        "Practice your English with an AI tutor! "
        "I can correct your grammar, teach vocabulary, and have conversations. "
        "I will explain things in Turkish when it helps."
    )

    chatbot = gr.Chatbot(height=450)
    msg = gr.Textbox(
        placeholder="Type your message in English...",
        label="Your message",
    )

    with gr.Row():
        send_btn = gr.Button("Send", variant="primary")
        clear_btn = gr.Button("Reset Conversation")

    def user_message(message, history):
        if not message.strip():
            return history, ""
        response = respond(message, history)
        history = history + [(message, response)]
        return history, ""

    msg.submit(user_message, [msg, chatbot], [chatbot, msg])
    send_btn.click(user_message, [msg, chatbot], [chatbot, msg])
    clear_btn.click(reset_conversation, outputs=[chatbot, msg])

    gr.Markdown(
        "---\n"
        "**Tips:**\n"
        "- Write sentences and I will correct your grammar\n"
        "- Ask me about English vocabulary\n"
        "- Practice free conversation\n"
        "- I will explain grammar rules in Turkish when needed"
    )

if __name__ == "__main__":
    demo.launch(share=True)
