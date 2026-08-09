# AI Meeting Assistant (Saar)

A self-hosted meeting intelligence application for recording meetings, producing
live Hindi/Hinglish transcripts, generating summaries and action items, and
turning approved action items into trackable tasks.

The complete application runs on your computer with Docker Desktop. Audio,
transcripts, documents, embeddings, model output, and application data remain in
local Docker volumes. No company server or hosted AI API is required.

> The first startup still needs an internet connection to download Docker images
> and the Ollama models. After those downloads, AI processing happens locally.

## Features

- User registration and JWT-based authentication
- Meeting creation, status tracking, and browser microphone recording
- Live transcript updates over WebSockets
- Local Hindi/Hinglish transcription with the bundled faster-whisper model
- Audio cleanup, voice activity detection, and duplicate transcript filtering
- Local meeting summaries using Ollama
- Automatic action-item extraction and approval workflow
- Task and subtask tracking
- Searchable meeting transcripts
- Local knowledge base with retrieval-augmented generation (RAG)
- Document ingestion for PDF, DOCX, PPTX, TXT, Markdown, and CSV files
- Persistent local storage for application data, recordings, models, and vectors

## How it works

```mermaid
flowchart LR
    Browser["React web application"] -->|"REST and WebSocket"| Nginx["Nginx gateway"]
    Nginx --> API["FastAPI backend"]
    Nginx --> Frontend["Vite frontend"]
    API --> Postgres["PostgreSQL"]
    API --> Redis["Redis job queue"]
    Redis --> Worker["ARQ background worker"]
    Worker --> Whisper["Bundled Whisper model"]
    Worker --> Ollama["Local Ollama models"]
    Worker --> Chroma["ChromaDB vectors"]
```

During a meeting, the browser captures 16 kHz mono audio and streams WAV chunks
to the backend. The backend sends live transcript updates to the browser. When
recording stops, the worker processes the complete recording, stores the final
transcript, and queues summary and action-item generation.

## Local services

| Service | Purpose |
| --- | --- |
| Nginx | Exposes the application on one local port and routes API/WebSocket traffic |
| React + Vite | Browser interface for meetings, transcripts, knowledge, and tasks |
| FastAPI | Authentication, meetings, transcripts, settings, and application APIs |
| ARQ worker | Audio processing, transcription, document ingestion, and AI jobs |
| PostgreSQL | Users, organizations, meetings, transcripts, summaries, and tasks |
| Redis | Background job queue, cache, and meeting state |
| ChromaDB | Local vector storage for knowledge-base retrieval |
| Ollama | Local text generation and embedding inference |

## AI models

| Capability | Default model | Location |
| --- | --- | --- |
| Speech-to-text | Bundled Hinglish faster-whisper model | `backend/models/whisper-hinglish` |
| Summary and extraction | `llama3.2:1b` | Ollama Docker volume |
| Embeddings | `nomic-embed-text` | Ollama Docker volume |

Whisper runs on CPU with `int8` computation by default. This makes the project
portable, although transcription speed depends on the computer and recording
length.

## Prerequisites

- Windows 10 or Windows 11
- Docker Desktop with WSL 2 enabled
- Docker Compose v2 (included with current Docker Desktop releases)
- A modern browser with microphone support; Chrome or Edge is recommended
- An internet connection for the first image and Ollama model downloads
- Enough free disk space for the Docker images, models, recordings, and database

The application code does not require a separately installed Python, Node.js,
PostgreSQL, Redis, or Ollama runtime.

## Quick start

1. Clone the repository and enter the project directory:

   ```powershell
   git clone https://github.com/bhavya324/AI-Meeting-Assistant.git
   cd AI-Meeting-Assistant
   ```

2. Start Docker Desktop and wait until its engine is ready.

3. Start the complete application:

   ```powershell
   .\start-app.ps1
   ```

4. Open [http://localhost:3000](http://localhost:3000).

The launcher starts every service, runs the database migrations, downloads the
configured Ollama models when necessary, creates development JWT keys on a fresh
installation, and waits for the API health check to pass.

The initial startup takes longer because Docker must build the application
images and Ollama must download its models. Later starts reuse the stored images,
models, and application data.

## Using the application

1. Register a local account and organization.
2. Create a meeting from the Meetings page.
3. Open the meeting and select **Record**.
4. Allow microphone access when the browser asks.
5. Start recording and watch transcript updates appear.
6. Stop recording and wait while the worker finalizes the transcript.
7. Review the meeting summary and extracted action items.
8. Approve useful action items to create tasks.
9. Upload reference documents from the Knowledge Base page when you want
   summaries and answers to use local organizational context.

The default local installation labels transcript content as one speaker. It does
not require a Hugging Face token or an externally downloaded diarization model.

## Configuration

The built-in defaults work without an `.env` file. To override them, copy the
example file:

```powershell
Copy-Item .env.example .env
```

Available Compose overrides:

| Variable | Default | Description |
| --- | --- | --- |
| `APP_PORT` | `3000` | Port used to open the application in the browser |
| `POSTGRES_DB` | `saar` | Local PostgreSQL database name |
| `POSTGRES_USER` | `saar_admin` | Local PostgreSQL user |
| `POSTGRES_PASSWORD` | `local_saar_password` | Local development database password |
| `LLM_MODEL` | `llama3.2:1b` | Ollama model used for summaries and extraction |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Ollama embedding model used by RAG |
| `WHISPER_DEVICE` | `cpu` | faster-whisper inference device |
| `WHISPER_COMPUTE_TYPE` | `int8` | faster-whisper compute mode |
| `WHISPER_LANGUAGE` | `hi` | Default transcription language |

If you change a model name, the next startup runs the Ollama initializer and
downloads that model into the persistent model volume.

## Useful commands

Run these commands from the repository root:

```powershell
# Start the application and reuse existing images
.\start-app.ps1

# Rebuild after changing a Dockerfile or dependency file
.\start-app.ps1 -Build

# Check container status
docker compose ps

# Follow logs from every service
docker compose logs -f

# Follow only backend and worker logs
docker compose logs -f backend worker

# Stop the application while retaining all data and models
docker compose down

# Start the optional Adminer database browser on port 8080
docker compose --profile tools up -d adminer
```

Adminer connection values:

- System: `PostgreSQL`
- Server: `postgres`
- Username: the value of `POSTGRES_USER`
- Password: the value of `POSTGRES_PASSWORD`
- Database: the value of `POSTGRES_DB`

## Local data and reset behavior

Docker volumes persist data between restarts:

| Volume | Contents |
| --- | --- |
| `saar-postgres-local-data` | Accounts, meetings, transcripts, summaries, and tasks |
| `saar-redis-data` | Queue and cached state |
| `saar-chroma-data` | Knowledge-base vectors |
| `saar-ollama-data` | Downloaded Ollama models |
| `saar-uploads` | Uploaded knowledge documents |
| `saar-audio` | Meeting recordings |
| `saar-temp` | Temporary processing files |
| `saar-keys` | Locally generated JWT key pair |

`docker compose down` stops the application without deleting these volumes.

To completely reset the local installation, use:

```powershell
docker compose down -v
```

> **Warning:** `docker compose down -v` permanently deletes the local database,
> recordings, uploaded documents, vector index, JWT keys, and downloaded Ollama
> models. The next startup begins from an empty installation.

## Project structure

```text
.
|-- backend/
|   |-- alembic/                 Database migrations
|   |-- models/                  Bundled faster-whisper model
|   |-- src/
|   |   |-- api/                 FastAPI route modules
|   |   |-- audio/               Audio processing and VAD
|   |   |-- core/                Configuration, database, Redis, and security
|   |   |-- llm/                 Ollama client and structured extraction
|   |   |-- rag/                 Chunking, embeddings, retrieval, and vectors
|   |   |-- stt/                 Transcription, alignment, and speaker handling
|   |   `-- workers/             Background processing jobs
|   `-- Dockerfile
|-- frontend/
|   |-- nginx/                   Reverse-proxy configuration
|   |-- src/                     React application
|   `-- Dockerfile
|-- docker-compose.yml           Complete local service stack
|-- start-app.ps1                Windows startup and readiness script
`-- .env.example                 Optional local configuration overrides
```

## Troubleshooting

### Docker Desktop is not running

Start Docker Desktop, wait until it reports that the engine is running, and then
run `.\start-app.ps1` again.

### Port 3000 is already in use

Create a `.env` file and set another port:

```dotenv
APP_PORT=3001
```

Then open `http://localhost:3001`.

### The microphone does not work

- Use `localhost` rather than accessing the app through an insecure remote URL.
- Allow microphone permission for the site in the browser.
- Check that the correct microphone is selected in Windows and the browser.
- Chrome or Edge generally provides the most reliable Web Audio support.

### The backend is unhealthy

Inspect the backend, database, and queue logs:

```powershell
docker compose logs --tail 200 backend postgres redis
```

### Ollama models are missing

Run the model initializer again and inspect the installed models:

```powershell
docker compose up ollama-init
docker exec saar-ollama ollama list
```

### Code or dependencies changed but containers still use old files

Rebuild the application images:

```powershell
.\start-app.ps1 -Build
```

### Inspect the health endpoint

Open [http://localhost:3000/health](http://localhost:3000/health), or run:

```powershell
Invoke-RestMethod http://localhost:3000/health
```

## Development notes

- The frontend source and backend application source are mounted into their
  containers for convenient local iteration.
- Database migrations run automatically before the FastAPI server starts.
- Background work is handled by ARQ through Redis.
- Nginx is the only required host-facing entry point for the normal stack.
- ChromaDB telemetry is disabled in the Compose configuration.

## Security scope

This configuration is intended for local development and demonstration. It uses
a known default database password, enables API documentation in development,
and generates an unencrypted local JWT private key. Do not expose this stack to
the public internet without replacing the credentials, using managed secrets,
adding TLS, and reviewing the deployment configuration.
