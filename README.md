# Saar Meeting Assistant

The complete application runs locally with Docker Desktop. It has no required
external infrastructure or hosted AI API.

## Start locally

1. Install and start Docker Desktop.
2. From this directory, run:

   ```powershell
   .\start-app.ps1
   ```

3. Open <http://localhost:3000>.

The first start builds the application images and downloads the local Ollama
language and embedding models. Later starts reuse the downloaded models and all
database data from Docker volumes.

Whisper transcription uses the model in `backend/models/whisper-hinglish` on the
local CPU. Ollama, PostgreSQL, Redis, ChromaDB, the API, worker, and frontend all
run as local containers.

## Useful commands

```powershell
# View service status
docker compose ps

# Follow logs
docker compose logs -f

# Rebuild after changing dependencies or Dockerfiles
.\start-app.ps1 -Build

# Stop the app but retain all local data and models
docker compose down

# Start the optional database browser at http://localhost:8080
docker compose --profile tools up -d adminer
```

## Optional configuration

Copy `.env.example` to `.env` to override the local defaults. The default local
installation labels audio as a single speaker and needs no model-provider token.
