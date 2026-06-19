# AI Personal Meeting Assistant

A local web-based meeting assistant that records microphone audio, transcribes Hindi/Hinglish speech with Whisper, identifies speakers, translates the conversation to English, and generates a meeting summary with action items using an Ollama-hosted LLM.

## Features

- Start and stop meeting recording from a simple browser UI.
- Capture microphone audio locally at 16 kHz.
- Transcribe recorded audio with OpenAI Whisper.
- Identify speakers and preserve the original spoken text.
- Add English translations for Hindi/Hinglish lines.
- Generate a meeting summary and action items.
- Run locally with Flask and Ollama.

## Tech Stack

- Python
- Flask
- Whisper
- SoundDevice
- NumPy
- SciPy
- LangChain
- Ollama
- Qwen 2.5 7B model

## Project Structure

```text
AI_personal_assistant/
+-- app.py
+-- static/
|   +-- script.js
+-- templates/
|   +-- index.html
+-- .gitignore
+-- README.md
```

## Prerequisites

Install the following before running the project:

- Python 3.10 or newer
- Ollama
- A working microphone
- FFmpeg, required by Whisper
- The Ollama model used by the app:

```bash
ollama pull qwen2.5:7b
```

## Installation

Clone the repository:

```bash
git clone <your-repository-url>
cd AI_personal_assistant
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

On Windows:

```bash
venv\Scripts\activate
```

On macOS/Linux:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install flask openai-whisper sounddevice numpy scipy langchain langchain-core langchain-ollama
```

## Running the App

Make sure Ollama is running, then start the Flask app:

```bash
python app.py
```

Open the app in your browser:

```text
http://127.0.0.1:5000
```

Use the buttons on the page to start and stop recording. After recording stops, the app transcribes the audio, formats the transcript with speaker labels and translations, and generates a summary with action items.

## API Routes

| Route | Method | Description |
| --- | --- | --- |
| `/` | GET | Opens the web interface. |
| `/start` | GET | Starts microphone recording. |
| `/stop` | GET | Stops recording, transcribes audio, and generates summary. |
| `/get` | GET | Returns the latest transcript and summary. |

## Notes

- The app saves the latest recording as `meeting.wav`.
- Audio files are ignored by Git through `.gitignore`.
- The current Whisper language setting is Hindi (`language="hi"`).
- The app uses `qwen2.5:7b` through Ollama. Update `app.py` if you want to use a different local model.
- Processing can take time depending on recording length, hardware, Whisper model size, and Ollama model speed.

## Troubleshooting

- If recording fails, check that your microphone is connected and allowed by your operating system.
- If transcription fails, confirm FFmpeg is installed and available in your terminal.
- If summary generation fails, confirm Ollama is running and the `qwen2.5:7b` model is installed.
- If Python package installation fails for `sounddevice`, install PortAudio or the required audio backend for your operating system.

## License

Add your preferred license before publishing the project.
