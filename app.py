import os
import whisper
import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
from flask import Flask, render_template, jsonify

from langchain_community.chat_models import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

app = Flask(__name__)

whisper_model = whisper.load_model("tiny")
llm = ChatOllama(model="llama3")

is_recording = False
audio_data = []
stream = None
fs = 16000

full_transcript = ""
final_summary = ""

def audio_callback(indata, frames, time, status):
    global audio_data
    if is_recording:
        audio_data.append(indata.copy())

@app.route("/start")
def start():
    global is_recording, audio_data, stream

    audio_data = []
    is_recording = True

    stream = sd.InputStream(
        samplerate=fs,
        channels=1,
        callback=audio_callback
    )
    stream.start()

    print("🎤 Recording started")

    return jsonify({"status": "Recording started"})

@app.route("/stop")
def stop():
    global is_recording, stream, full_transcript, final_summary

    try:
        is_recording = False

        if stream:
            stream.stop()
            stream.close()

        print("🛑 Recording stopped")

        # Check if audio exists
        if len(audio_data) == 0:
            print("❌ No audio recorded")
            return jsonify({"error": "No audio recorded"})

        # Combine audio safely
        audio_np = np.concatenate(audio_data, axis=0).astype("float32")

        file_path = "meeting.wav"
        write(file_path, fs, audio_np)

        print("📝 Transcribing full audio...")

        result = whisper_model.transcribe(file_path)
        full_transcript = result["text"]

        print("📄 Transcript:", full_transcript)

        speaker_prompt = PromptTemplate.from_template(
            """
            Identify speakers and format the conversation clearly.

            Text:
            {text}
            """
        )

        chain = speaker_prompt | llm | StrOutputParser()
        full_transcript = chain.invoke({"text": full_transcript})

        summary_prompt = PromptTemplate.from_template(
            """
            You are a meeting assistant.

            From the text below, generate:
            1. Summary
            2. Action items (task, person, deadline)

            Text:
            {text}
            """
        )

        chain2 = summary_prompt | llm | StrOutputParser()
        final_summary = chain2.invoke({"text": full_transcript})

        print("✅ Processing complete")

        return jsonify({
            "transcript": full_transcript,
            "summary": final_summary
        })

    except Exception as e:
        print("❌ ERROR:", e)
        return jsonify({"error": str(e)})

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/get")
def get_data():
    return jsonify({
        "transcript": full_transcript,
        "summary": final_summary
    })

if __name__ == "__main__":
    app.run(debug=False)