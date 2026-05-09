# STARTUP GUIDE

Quick start guide for setting up and running the AI Code Generation Platform.

## Prerequisites

- Python 3.10+
- pip or poetry
- Anthropic API key (get from https://console.anthropic.com)
- Docker (optional, for containerized deployment)

## Quick Start (5 minutes)

### 1. Set Environment Variables

```bash
# Windows (PowerShell)
$env:ANTHROPIC_API_KEY = "your-api-key-here"

# Linux/Mac
export ANTHROPIC_API_KEY="your-api-key-here"
```

### 2. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3. Start Backend Server

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 4. Open Frontend

Open `frontend/index.html` in your browser:

```bash
# Option A: Direct
open frontend/index.html

# Option B: Via Python HTTP server
cd frontend
python -m http.server 8001
# Then visit http://localhost:8001
```

### 5. Generate Your First Config

1. Paste a prompt: "Build a CRM with login and contacts dashboard"
2. Click "Generate Configuration"
3. View the generated JSON in tabs

## Detailed Setup

### Backend Setup

#### Option 1: Pip (Simple)

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set API key
export ANTHROPIC_API_KEY="sk-ant-..."

# Run tests (optional)
pytest tests/ -v

# Start server
python -m uvicorn app.main:app --reload
```

#### Option 2: Poetry (Dependency Management)

```bash
cd backend

# Install poetry if not already installed
pip install poetry

# Install dependencies
poetry install

# Activate virtual environment
poetry shell

# Run server
poetry run uvicorn app.main:app --reload
```

### Frontend Setup

#### Option 1: Direct HTML (Simplest)

```bash
# Just open the file
open frontend/index.html
```

#### Option 2: Local Web Server

```bash
cd frontend
python -m http.server 8001
# Visit http://localhost:8001
```

#### Option 3: Live Server (VS Code)

1. Install "Live Server" extension
2. Right-click `index.html` → "Open with Live Server"

## API Endpoints

Once backend is running, access these endpoints:

```
POST   /api/generate         - Generate config from prompt
POST   /api/validate         - Validate existing config
GET    /api/schema           - Get JSON schema for config
GET    /api/examples         - Get example prompts
GET    /api/docs             - Get API documentation
GET    /health               - Health check
```

### Example API Call

```bash
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Build a CRM with login, contacts, and dashboard",
    "max_retries": 2
  }'
```

## Running Evaluations

### Run Full Evaluation Suite

```bash
cd backend
python -m evaluation.run_evaluation --output results.json
```

Options:
```bash
# Real product prompts only
python -m evaluation.run_evaluation --real-only

# Edge cases only
python -m evaluation.run_evaluation --edge-only

# Limit number of tests
python -m evaluation.run_evaluation --limit 5

# Custom output file
python -m evaluation.run_evaluation --output my_results.json
```

### Run Unit Tests

```bash
cd backend
pytest tests/ -v

# Run specific test
pytest tests/test_pipeline.py::TestIntentExtraction::test_extract_basic_crm -v

# Run with coverage
pytest tests/ --cov=app
```

## Docker Setup

### Build Image

```bash
docker build -t ai-code-gen .
```

### Run Container

```bash
docker run -e ANTHROPIC_API_KEY="your-key" \
           -p 8000:8000 \
           ai-code-gen
```

### Using Docker Compose

```bash
# Start services
docker-compose up

# Stop services
docker-compose down
```

Access:
- Backend API: http://localhost:8000
- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/docs

## File Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI server
│   │   ├── schemas/
│   │   │   ├── models.py          # Pydantic models (strict schema)
│   │   │   └── __init__.py
│   │   ├── stages/
│   │   │   ├── pipeline.py        # 4-stage pipeline
│   │   │   └── __init__.py
│   │   └── validation/
│   │       ├── validator.py       # Validation & repair engine
│   │       └── __init__.py
│   ├── tests/
│   │   ├── test_pipeline.py       # Unit tests
│   │   └── __init__.py
│   ├── requirements.txt            # Python dependencies
│   └── __init__.py
├── evaluation/
│   ├── evaluator.py               # Evaluation framework
│   ├── run_evaluation.py          # Evaluation runner
│   └── __init__.py
├── frontend/
│   └── index.html                 # Interactive UI
├── Dockerfile                      # Container configuration
├── docker-compose.yml             # Multi-container setup
├── README.md                      # Project overview
├── ARCHITECTURE.md                # System design documentation
└── STARTUP_GUIDE.md               # This file
```

## Configuration

### API Key Management

#### Option 1: Environment Variable (Recommended for Dev)

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

#### Option 2: .env File

```bash
# Create .env file
cp .env.example .env
# Edit .env with your API key
```

Backend will automatically load from `.env`.

#### Option 3: .env.local (Git-ignored)

```bash
# Create .env.local (won't be committed)
echo "ANTHROPIC_API_KEY=your-key" > .env.local
```

### Server Configuration

Edit `app/main.py` to adjust:
- Port (default: 8000)
- CORS allowed origins
- Logging level
- Request timeouts

## Troubleshooting

### "ANTHROPIC_API_KEY not set"

```bash
# Verify key is set
echo $ANTHROPIC_API_KEY  # Mac/Linux
echo %ANTHROPIC_API_KEY% # Windows

# Set if not set
export ANTHROPIC_API_KEY="your-key"
```

### "Cannot connect to backend"

1. Check server is running: `http://localhost:8000/health`
2. Verify backend started on port 8000
3. Check no firewall blocking port 8000
4. Try different port: `uvicorn app.main:app --port 8001`

### "Frontend not loading"

1. Check you're serving from correct directory
2. Ensure JavaScript is enabled in browser
3. Check browser console for errors (F12)
4. Try hard refresh (Ctrl+Shift+R or Cmd+Shift+R)

### Generation Timeouts

If generation takes >30s:
1. Check API key is valid
2. Verify internet connection
3. Anthropic API might be slow - try again
4. Reduce max_retries in frontend

### Port Already in Use

```bash
# Find what's using port 8000
# Windows
netstat -ano | findstr :8000

# Mac/Linux
lsof -i :8000

# Kill process or use different port
uvicorn app.main:app --port 8001
```

## Performance Tips

### Speed Up Generation

- Reduce `max_retries` (default: 2)
- Simpler prompts = faster generation
- Avoid over-specifying requirements

### Production Deployment

1. Use gunicorn for multiple workers:
```bash
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app
```

2. Enable caching for repeated prompts
3. Add API rate limiting
4. Use CDN for frontend assets
5. Configure database connection pooling

## Development Workflow

### Making Changes to Pipeline

1. Edit stage file (e.g., `stages/pipeline.py`)
2. Run tests: `pytest tests/test_pipeline.py -v`
3. Test manually via frontend
4. Commit and push

### Adding New Validation Rules

1. Add to `SchemaValidator` in `validation/validator.py`
2. Add corresponding repair logic to `SchemaRepair`
3. Test with `pytest tests/test_validator.py`

### Testing Evaluation

```bash
# Quick test with 1 prompt
python -m evaluation.run_evaluation --limit 1

# Test edge cases
python -m evaluation.run_evaluation --edge-only --limit 3
```

## API Documentation

Once server is running, visit:
- Interactive docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Monitoring & Logging

### View Logs

Logs are printed to console. To save to file:

```bash
python -m uvicorn app.main:app --log-config log_config.yaml
```

### Check Server Health

```bash
curl http://localhost:8000/health
# Returns: {"status": "ok"}
```

## Next Steps

1. ✅ Get the system running
2. 📝 Generate a few configurations
3. 🧪 Run evaluation suite
4. 🚀 Deploy to production
5. 🔧 Customize prompts and schemas

## Support & Questions

- Check ARCHITECTURE.md for system design details
- Review README.md for high-level overview
- Run tests: `pytest tests/ -v`
- Check API docs: http://localhost:8000/docs

---

**Happy generating!** 🚀
