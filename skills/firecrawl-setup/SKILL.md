---
name: firecrawl-setup
description: "Set up the Firecrawl scraping engine via Docker or cloud API key. Required before crawling — auto-invoked when the crawl skill detects Firecrawl is not running. Also use when the user asks to set up, configure, or troubleshoot Firecrawl."
---

# Firecrawl Setup

Set up Firecrawl as a self-hosted web scraping API using Docker. This skill handles the full lifecycle: checking prerequisites, cloning the repo, configuring the environment, building containers, and verifying the service is healthy.

## When to Use

- Before crawling a website for the first time
- When the user wants to set up or verify their Firecrawl instance
- When another skill (like `crawl`) reports Firecrawl is not running
- When the user asks about Firecrawl configuration or troubleshooting

## Supporting Documentation

Read these files from the skill directory for detailed reference:

- [docs/SELF_HOST.md](docs/SELF_HOST.md) -- Official Firecrawl self-hosting guide with full configuration options
- [docs/docker-compose.yaml](docs/docker-compose.yaml) -- Docker Compose reference configuration
- [docs/README.md](docs/README.md) -- Full Firecrawl documentation and feature overview
- [docs/python-sdk.md](docs/python-sdk.md) -- Python SDK usage (for verification tests)
- [docs/CLAUDE.md](docs/CLAUDE.md) -- Firecrawl's own project instructions
- [docs/api-controllers/](docs/api-controllers/) -- TypeScript source for API endpoints (scrape.ts, map.ts, crawl.ts, types.ts)

## Workflow

### Step 1: Check Docker

Verify Docker is installed and the daemon is running.

```bash
docker --version
docker info > /dev/null 2>&1
```

If Docker is not installed or the daemon is not running, stop and tell the user:

> "This skill needs Docker to run Firecrawl. Please install Docker Desktop from https://docker.com and start it, then try again."

### Step 2: Check if Firecrawl is Already Running

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:3002
```

If it returns `200`, Firecrawl is already running. Report this to the user and exit -- no setup needed.

### Step 3: Clone and Configure Firecrawl

Read [docs/SELF_HOST.md](docs/SELF_HOST.md) for the current setup procedure. The standard process:

```bash
# Clone the repo if not already present
if [ ! -d "$HOME/.firecrawl" ]; then
    git clone --depth 1 https://github.com/mendableai/firecrawl.git "$HOME/.firecrawl"
fi

# Create minimal .env for self-hosted mode (no external services needed)
if [ ! -f "$HOME/.firecrawl/.env" ]; then
    cat > "$HOME/.firecrawl/.env" << 'EOF'
PORT=3002
HOST=0.0.0.0
USE_DB_AUTHENTICATION=false
BULL_AUTH_KEY=localdev
EOF
fi
```

### Step 4: Build and Start Containers

```bash
cd "$HOME/.firecrawl"
docker compose build
docker compose up -d
```

### Step 5: Wait for Health Check

Poll until Firecrawl responds or timeout after 2 minutes:

```bash
echo "Waiting for Firecrawl to start..."
for i in $(seq 1 24); do
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:3002 2>/dev/null | grep -q "200"; then
        echo "Firecrawl is ready at http://localhost:3002"
        exit 0
    fi
    echo "  Attempt $i/24 -- waiting 5 seconds..."
    sleep 5
done
echo "ERROR: Firecrawl did not start within 2 minutes."
```

### Step 6: Verify with a Test Scrape

```bash
curl -s -X POST http://localhost:3002/v1/scrape \
    -H 'Content-Type: application/json' \
    -d '{"url": "https://example.com", "formats": ["markdown"]}' | head -c 500
```

If the response contains `"success": true`, setup is complete.

### Step 7: Report to User

Tell the user:
- Firecrawl is running at `http://localhost:3002`
- They can now use the `crawl` skill to crawl a website
- Firecrawl persists across Docker restarts (data in Docker volumes)
- To stop: `cd ~/.firecrawl && docker compose down`
- To restart: `cd ~/.firecrawl && docker compose up -d`

## Cloud API Alternative

If the user has a Firecrawl cloud API key (from https://firecrawl.dev), no Docker setup is needed:

- The user provides their API key (e.g., `fc-xxx`)
- The crawl skill will use `--api-key` and `--firecrawl-url https://api.firecrawl.dev`
- Skip all Docker steps above
- Verify the key works with a test scrape against the cloud endpoint

## Troubleshooting

Consult [docs/SELF_HOST.md](docs/SELF_HOST.md) for detailed troubleshooting. Common issues:

| Problem | Solution |
|---------|----------|
| Port 3002 in use | Check with `lsof -i :3002`. Stop the conflicting service or change `PORT` in `.env` |
| Container exits immediately | Check logs: `cd ~/.firecrawl && docker compose logs` |
| "Supabase client not configured" | Warning only -- scraping works fine without Supabase |
| "Bypassing authentication" | Normal for self-hosted mode. API keys are optional locally |
| Build fails on ARM Mac | Ensure Docker Desktop has Rosetta emulation enabled |
| Out of disk space | Docker images are large. Run `docker system prune` to free space |
