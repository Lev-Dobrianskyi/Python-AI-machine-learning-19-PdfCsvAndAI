import speech_recognition as sr # speech recognition

import csv # csv file work

import pygame # used for tts
import edge_tts # tts
import asyncio # sound

from google import genai # generative AI
from google.genai import types # to add an extra system message

import easyocr as ocr # image reading
import pymupdf # pdf file reading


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
                "role" : row["role"],
                "content" : row["content"]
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

def textToSpeech(text = "NO TEXT GIVEN", voice = "en"):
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

# fun fact: the next lines were added by the program itself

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

def useGemini(prompt, voiceAnswer, voicePicked, style):
    if prompt == "": # to potentially not waste tokens
        return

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

    # API KEY HAS BEEN DELETED DUE TO GITHUB REPO RULES

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=stylesOfSpeech[style]
        )
    )

    print(response.text) # cuz I wanted to be able to read it too

    appendCSV("user", prompt)
    appendCSV("assistant", response.text)

    if voiceAnswer: # since im printing the message anyway I simplified this
        textToSpeech(response.text, voicePicked)


def readPDF(pdfFile):
    doc = pymupdf.open(f"data/{pdfFile}")

    renderImage = ocr.Reader(["uk", "en"], gpu=False)

    for page in doc:
        print("\nResult from reading pdf text page:\n\n", page.get_text())
        image = page.get_images()

        for img in image:
            xref = img[0]
            data_image = doc.extract_image(xref)
            final_image = data_image["image"]
            resultText = renderImage.readtext(final_image, detail=0, mag_ratio=2, decoder="beamsearch", beamWidth=5, low_text=0.3)
            print("\nResult from reading pdf image:\n")
            for i in resultText:
                print(i)

def readImage(image):
    renderImage = ocr.Reader(["uk", "en"], gpu=False)
    resultText = renderImage.readtext(f"data/{image}", detail=0, mag_ratio=2, decoder="beamsearch", beamWidth=5, low_text=0.3)

    print("\nResult from reading image:\n")
    for i in resultText:
        print(i)

def readTxt(file):
    with open(f"data/{file}", "r", encoding="utf-8-sig") as f:
        print(f"\nResult from reading txt file:\n\n{f.read()}")

while True:
    print("What do you want to do?")
    choice = input("1 - text gemini/ 2 - clear history / 3 - analyze pdf files / 4 - analyze images / 5 - analyze txt files / anything else - exit\n")
    if choice == "1":
        language = input("Which language do you want to use? (EN / UA)\n").lower()
        voicePrompt = True if input("Would you like to voice your prompt? (y / anything else)\n").lower() == "y" else False
        if voicePrompt == True:
            retry = "y"
            while retry == "y":
                prompt = speechRecognition(language)
                retry = input("Answer y to retry voicing your prompt, c to cancel prompting, anything else to continue. (y / c / anything else)\n").lower()
            if retry == "c":
                continue
        else:
            prompt = input("Enter your prompt: ")
        voiceAnswer = True if input("Do you want the answer voiced? (y / anything else)\n").lower() == "y" else False
        style = input("Which style do you want to use? (default / formal / concise / detailed)\n").lower()
        useGemini(prompt, voiceAnswer, language, style)
    elif choice == "2":
        clearHistory()
    elif choice == "3":
        fileToRead = input("Write the file's name to read\n")
        readPDF(fileToRead)
    elif choice == "4":
        imageToRead = input("Write the image's name to read\n")
        readImage(imageToRead)
    elif choice == "5":
        fileToRead = input("Write the file's name to read\n")
        readTxt(fileToRead)
    else:
        break