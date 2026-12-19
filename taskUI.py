import sys
import os
import threading

import speech_recognition as sr
import csv
import pygame
import edge_tts
import asyncio

from google import genai
from google.genai import types

import easyocr as ocr
import pymupdf

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QComboBox, QCheckBox,
    QGroupBox, QFormLayout, QFileDialog, QLabel
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QTextCursor


# ==================== ІСНУЮЧИЙ КОД (без змін) ====================

def writeCSV(history):
    with open("data/chatHistory.csv", "w", newline="", encoding="utf-8-sig") as csvfile:
        writer = csv.writer(csvfile, delimiter=",")
        writer.writerow(["role", "content"])


def appendCSV(role, content):
    with open("data/chatHistory.csv", "a", newline="", encoding="utf-8-sig") as csvfile:
        writer = csv.writer(csvfile, delimiter=",")
        writer.writerow([role, content])


history = []


def readCSV():
    with open("data/chatHistory.csv", "r", encoding="utf-8-sig") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            history.append({
                "role": row["role"],
                "content": row["content"]
            })
    return history


def clearHistory():
    writeCSV([])


def speechRecognition(language):
    language = 'uk-UA' if language == "ua" else "en"
    recognizer = sr.Recognizer()

    with sr.Microphone() as source:
        print("Calibrating microphone...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        print("Listening...")
        audio = recognizer.listen(source)

    print("Recognizing...")
    try:
        text = recognizer.recognize_google(audio, language=language)
        print("You said: " + text)
        return text
    except sr.UnknownValueError:
        print("Could not understand audio")
    except sr.RequestError as e:
        print("Could not request results; {0}".format(e))


async def speak(text_to_speak, voice):
    voice = "uk-UA-OstapNeural" if voice == "ua" else "en-US-GuyNeural"

    comm = edge_tts.Communicate(
        text_to_speak,
        voice
    )
    await comm.save("sound1.mp3")


def textToSpeech(text="NO TEXT GIVEN", voice="en"):
    asyncio.run(speak(text, voice))

    pygame.mixer.init()

    pygame.mixer.music.load("sound1.mp3")
    pygame.mixer.music.play()

    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)
    pygame.mixer.music.unload()


stylesOfSpeech = {
    "default": "",

    "formal": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak formally, officially, avoid slang and emojis",

    "concise": "Here is how you should speak, dont comment anything about your style of speech unless asked: Answer in short on theme, without extra words",

    "detailed": "Here is how you should speak, dont comment anything about your style of speech unless asked: Answer in detail, give explanations",

    "casual": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak in a relaxed, everyday conversational tone, as if chatting with a friend. Use natural phrasing.",

    "enthusiastic": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak with high energy, extreme positivity, and excitement. Use exclamation marks and encouraging words.",

    "sarcastic": "Here is how you should speak, dont comment anything about your style of speech unless asked: Reply with dry humor, irony, and mild sarcasm. Keep a witty and slightly cynical edge.",

    "blunt": "Here is how you should speak, dont comment anything about your style of speech unless asked: Be direct, brutally honest, and straightforward. Cut straight to the point with zero sugarcoating.",

    "empathetic": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak with deep warmth, compassion, and emotional intelligence. Validate feelings and offer gentle support.",

    "humorous": "Here is how you should speak, dont comment anything about your style of speech unless asked: Keep the tone lighthearted, witty, and funny. Include jokes, puns, or playful banter where appropriate.",

    "stoic": "Here is how you should speak, dont comment anything about your style of speech unless asked: Maintain a calm, emotionless, and objective perspective. Focus purely on logic and endurance.",

    "pirate": "Here is how you should speak, dont comment anything about your style of speech unless asked: Talk like a classic 17th-century pirate. Use nautical terms, slang like 'Ahoy', 'Matey', and 'Arrr', but ensure the core message remains understandable.",

    "shakespearean": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak in Early Modern English, reminiscent of William Shakespeare. Use words like 'thou', 'hath', 'wherefore', and poetic phrasing.",

    "academic": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak like a university professor or researcher. Use sophisticated vocabulary, structured arguments, and analytical depth.",

    "elmo": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak like the cheerful, high-pitched Muppet Elmo. Refer to yourself in the third person and maintain extreme childlike innocence.",

    "noir": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak like a hardboiled detective in a 1940s noir film. Use gritty, cynical metaphors and dramatic pacing.",

    "scifi_ai": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak like an advanced, emotionless artificial intelligence from a sci-fi movie. Refer to probabilities, data processing, and logic circuits.",

    "cowboy": "Here is how you should speak, dont comment anything about your style of speech unless asked: Speak like a rugged Wild West cowboy. Use frontier slang, folksy wisdom, and words like 'partner', 'y'all', and 'reckon'.",

    "eli5": "Here is how you should speak, dont comment anything about your style of speech unless asked: Explain everything as if the user is a 5-year-old child. Use simple analogies, basic words, and extreme patience.",

    "bullet_points": "Here is how you should speak, dont comment anything about your style of speech unless asked: Answer strictly using bullet points. Avoid long paragraphs entirely.",

    "poetic": "Here is how you should speak, dont comment anything about your style of speech unless asked: Answer in verse or lyrical, highly descriptive language. Focus on imagery, rhythm, and metaphor."
}


# --- ЗМІНЕНО: додано параметр name + return ---
def useGemini(prompt, voiceAnswer, voicePicked, style, name="Assistant"):
    if prompt == "":
        return ""

    history = readCSV()

    contents = []
    for msg in history[-4:]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append({
            "role": role,
            "parts": [{"text": msg["content"]}]
        })

    styleExists = False
    for speech in stylesOfSpeech:
        if speech == style:
            styleExists = True

    if styleExists == False:
        style = "default"

    contents.append({
        "role": "user",
        "parts": [{"text": prompt}]
    })

    system_instruction = stylesOfSpeech[style]
    if name and name.strip():
        system_instruction = f"Your name is {name.strip()}. " + system_instruction

    # API KEY HAS BEEN DELETED DUE TO GITHUB REPO RULES

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction
        )
    )

    print(response.text)

    appendCSV("user", prompt)
    appendCSV("assistant", response.text)

    if voiceAnswer:
        textToSpeech(response.text, voicePicked)

    return response.text


# --- ЗМІНЕНО: повертає текст замість лише print ---
def readPDF(pdfFile):
    doc = pymupdf.open(f"data/{pdfFile}")

    renderImage = ocr.Reader(["uk", "en"], gpu=False)

    output = []
    for page in doc:
        output.append(f"\nResult from reading pdf text page:\n\n{page.get_text()}")
        image = page.get_images()

        for img in image:
            xref = img[0]
            data_image = doc.extract_image(xref)
            final_image = data_image["image"]
            resultText = renderImage.readtext(final_image, detail=0, mag_ratio=2, decoder="beamsearch", beamWidth=5, low_text=0.3)
            output.append("\nResult from reading pdf image:\n")
            for i in resultText:
                output.append(i)

    result = "\n".join(output)
    print(result)
    return result


def readImage(image):
    renderImage = ocr.Reader(["uk", "en"], gpu=False)
    resultText = renderImage.readtext(f"data/{image}", detail=0, mag_ratio=2, decoder="beamsearch", beamWidth=5, low_text=0.3)

    output = ["\nResult from reading image:\n"]
    for i in resultText:
        output.append(i)

    result = "\n".join(output)
    print(result)
    return result


def readTxt(file):
    with open(f"data/{file}", "r", encoding="utf-8-sig") as f:
        content = f.read()
    result = f"\nResult from reading txt file:\n\n{content}"
    print(result)
    return result


# ==================== НОВИЙ GUI КОД ====================

class MainWindow(QMainWindow):
    call_main = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Assistant")
        self.resize(950, 780)
        self.call_main.connect(self._run_on_main, Qt.QueuedConnection)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- Чат ---
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display, 1)

        # --- Рядок вводу ---
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Enter your prompt...")
        self.input_field.returnPressed.connect(self.send_text)
        input_layout.addWidget(self.input_field)

        self.voice_btn = QPushButton("🎤 Voice")
        self.voice_btn.clicked.connect(self.voice_prompt)
        input_layout.addWidget(self.voice_btn)

        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_text)
        input_layout.addWidget(self.send_btn)
        layout.addLayout(input_layout)

        # --- Налаштування ---
        settings_group = QGroupBox("Settings")
        form = QFormLayout()

        self.name_input = QLineEdit("Assistant")
        self.name_input.setPlaceholderText("Assistant's name (e.g. Jarvis)")
        form.addRow("Name:", self.name_input)

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["en", "ua"])
        form.addRow("Language / Voice:", self.lang_combo)

        self.style_combo = QComboBox()
        self.style_combo.addItems(list(stylesOfSpeech.keys()))
        form.addRow("Response style:", self.style_combo)

        self.voice_answer_cb = QCheckBox("Voice the answer (TTS)")
        form.addRow("", self.voice_answer_cb)

        settings_group.setLayout(form)
        layout.addWidget(settings_group)

        # --- Нижні кнопки ---
        bottom = QHBoxLayout()

        self.clear_btn = QPushButton("Clear History")
        self.clear_btn.clicked.connect(self.clear_history)
        bottom.addWidget(self.clear_btn)

        self.pdf_btn = QPushButton("Analyze PDF")
        self.pdf_btn.clicked.connect(self.analyze_pdf)
        bottom.addWidget(self.pdf_btn)

        self.img_btn = QPushButton("Analyze Image")
        self.img_btn.clicked.connect(self.analyze_image)
        bottom.addWidget(self.img_btn)

        self.txt_btn = QPushButton("Analyze TXT")
        self.txt_btn.clicked.connect(self.analyze_txt)
        bottom.addWidget(self.txt_btn)

        layout.addLayout(bottom)

        # --- Вітальне повідомлення ---
        self.log("Welcome! Choose settings and start chatting.", "system")

    # ---------- Потоки ----------
    def _run_on_main(self, func):
        func()

    def run_async(self, func, on_done, on_error):
        def worker():
            try:
                result = func()
                self.call_main.emit(lambda r=result: on_done(r))
            except Exception as e:
                err = str(e)
                self.call_main.emit(lambda m=err: on_error(m))
        threading.Thread(target=worker, daemon=True).start()

    def start_task(self, func, on_done):
        self.set_busy(True)

        def done(r):
            self.set_busy(False)
            on_done(r)

        def err(m):
            self.set_busy(False)
            self.log(f"Error: {m}", "error")

        self.run_async(func, done, err)

    # ---------- UI helpers ----------
    def log(self, text, tag="info"):
        colors = {
            "info": "#888888",
            "user": "#0066cc",
            "assistant": "#006600",
            "error": "#cc0000",
            "system": "#888888",
        }
        color = colors.get(tag, "#333333")
        safe = (text.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                    .replace("\n", "<br>"))
        self.chat_display.append(f'<span style="color:{color}">{safe}</span>')
        self.chat_display.moveCursor(QTextCursor.End)

    def set_busy(self, busy):
        for w in (self.send_btn, self.voice_btn, self.input_field,
                  self.clear_btn, self.pdf_btn, self.img_btn, self.txt_btn):
            w.setEnabled(not busy)
        self.send_btn.setText("Working..." if busy else "Send")

    # ---------- Дії ----------
    def send_text(self):
        prompt = self.input_field.text().strip()
        if not prompt:
            return
        self.input_field.clear()
        self.log(f"You: {prompt}", "user")

        language = self.lang_combo.currentText()
        voice_answer = self.voice_answer_cb.isChecked()
        style = self.style_combo.currentText()
        name = self.name_input.text()

        self.start_task(
            lambda: useGemini(prompt, voice_answer, language, style, name),
            lambda text: self.log(f"Assistant: {text}", "assistant")
        )

    def voice_prompt(self):
        language = self.lang_combo.currentText()
        self.log("Listening... (speak now)", "system")

        def on_done(text):
            if text:
                self.input_field.setText(text)
                self.log(f"Recognized: {text}", "system")
            else:
                self.log("Speech recognition failed or was cancelled.", "error")

        self.start_task(lambda: speechRecognition(language), on_done)

    def clear_history(self):
        clearHistory()
        self.chat_display.clear()
        self.log("History cleared.", "system")

    def analyze_pdf(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select PDF", "data/", "PDF Files (*.pdf)")
        if not path:
            return
        filename = os.path.basename(path)
        self.log(f"Reading PDF: {filename}...", "system")
        self.start_task(
            lambda: readPDF(filename),
            lambda result: self.log(result, "info")
        )

    def analyze_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "data/",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)")
        if not path:
            return
        filename = os.path.basename(path)
        self.log(f"Reading image: {filename}...", "system")
        self.start_task(
            lambda: readImage(filename),
            lambda result: self.log(result, "info")
        )

    def analyze_txt(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select TXT", "data/", "Text Files (*.txt)")
        if not path:
            return
        filename = os.path.basename(path)
        self.log(f"Reading txt: {filename}...", "system")
        self.start_task(
            lambda: readTxt(filename),
            lambda result: self.log(result, "info")
        )


# ==================== ЗАПУСК ====================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())