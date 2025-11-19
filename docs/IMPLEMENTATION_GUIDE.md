# Implementation Guide - PostPerfect Hybrid System

## Quick Start

### 1. Environment Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` file in the project root:

```bash
# Flask Configuration
FLASK_ENV=development
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production

# Azure OpenAI
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-azure-api-key
AZURE_MODEL_NAME=your-deployment-name
AZURE_API_VERSION=2024-02-01
AZURE_TEMPERATURE=0.7
AZURE_MAX_TOKENS=3000

# File Upload
UPLOAD_FOLDER=uploads
MAX_FILE_SIZE=16777216

# Logging
LOG_LEVEL=INFO
LOG_FILE=app.log

# Cache
CACHE_TYPE=simple
CACHE_DEFAULT_TIMEOUT=300
```

### 3. Run Application

```bash
python app.py
```

Visit: `http://localhost:5000`

## Installation Steps

### Step 1: Clone/Setup Project

```bash
cd C:\Users\Adem Mcharek\coding\PostPerfect\archive
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

**Key Dependencies:**
- Flask 3.0.0 - Web framework
- chromadb - Vector database
- azure-identity, openai - Azure OpenAI
- sentence-transformers - Embeddings
- pandas - Data processing

### Step 3: Create Directories

```bash
mkdir -p uploads
mkdir -p logs
mkdir -p data
```

### Step 4: Initialize Vector Database

The vector database (ChromaDB) initializes automatically on first run.

To pre-populate with documents:

```python
from services.vector_db import VectorDBService

vdb = VectorDBService()
vdb.add_document(
    content="Your document content",
    metadata={"source": "document.pdf", "type": "manual"}
)
```

### Step 5: Start Application

```bash
python app.py
```

## Key Configuration Points

### 1. Vector Database

**File:** `config.py`

```python
VECTOR_DB_COLLECTION='linkedin_content'
EMBEDDING_MODEL='sentence-transformers/all-MiniLM-L6-v2'
```

**Changing Vector DB Backend:**

Default: ChromaDB (local, in-memory or persistent)

To use other backends:
- Pinecone
- Weaviate
- Milvus

### 2. Azure OpenAI Configuration

**File:** `integrations/azure_client.py`

Verify your deployment supports:
- GPT-4 or GPT-3.5-turbo
- Chat completion endpoint
- At least 3000 token context window

### 3. Few-Shot Examples

**File:** `services/few_shot_learner.py`

Add custom examples:

```python
learner = FewShotLearner()
learner.add_example(
    post_content="Your example post text...",
    metadata={
        "style": "professional",
        "length": "medium",
        "tone": "leadership"
    }
)
```

Load from file:

```python
learner = FewShotLearner("data/examples.json")
```

**Example Format (JSON):**

```json
[
  {
    "id": "example_1",
    "content": "Post content here...",
    "style": "professional",
    "length": "medium",
    "tone": "professional"
  }
]
```

### 4. Research Service

**File:** `services/research_service.py`

Currently uses cached responses. To integrate real web search:

```python
# In research.py, modify _web_search method
def _web_search(self, search_term: str):
    # Implement actual search API here
    # Options: Bing Search API, Google Custom Search, SerpAPI
    pass
```

## Integration with Existing Archive Features

### Document Upload Pipeline

```
File Upload (POST /api/upload)
    ↓
File Validation (FileValidator)
    ↓
File Storage (ContentManager)
    ↓
Content Processing (FileProcessor)
    ↓
Vector Embedding (VectorDBService)
    ↓
Store in ChromaDB
    ↓
Ready for RAG Queries
```

### Removed Features

- ❌ LinkedIn scraping (was in original)
- ❌ LinkedIn credentials
- ❌ Scheduled scraping
- ❌ Database of scraped posts

These can be re-added if needed, but are not required for prompt-based generation.

### Kept Features

- ✅ File upload and management
- ✅ Vector database
- ✅ Azure OpenAI integration
- ✅ Post history and editing
- ✅ Web interface
- ✅ Health checks and monitoring

## Project Structure

```
archive/
├── app.py                          # Main Flask app
├── config.py                       # Configuration
├── api_routes.py                   # API endpoints (UPDATED)
│
├── services/
│   ├── post_generator.py           # Core generation (ENHANCED)
│   ├── content_manager.py          # File management
│   ├── vector_db.py                # Vector database
│   ├── few_shot_learner.py         # NEW: Few-shot examples
│   ├── research_service.py         # NEW: Research context
│   ├── scheduler_manager.py        # Scheduling (optional)
│   └── health_service.py           # Health checks
│
├── integrations/
│   ├── azure_client.py             # Azure OpenAI
│   ├── prompt_utils.py             # Prompt formatting
│   └── web_search.py               # Web search (optional)
│
├── models/
│   └── data_models.py              # Data models
│
├── utils/
│   ├── error_handler.py            # Error handling
│   ├── file_processor.py           # File processing
│   ├── file_validation.py          # File validation
│   └── logging_config.py           # Logging setup
│
├── templates/
│   ├── base.html                   # Base template
│   ├── generate.html               # UPDATED: Minimalistic
│   ├── upload.html                 # File upload
│   ├── documents.html              # Document list
│   ├── history.html                # Post history
│   └── index.html                  # Dashboard
│
├── static/
│   ├── css/
│   │   └── style.css               # Styling
│   ├── js/
│   │   ├── main.js                 # Core JS
│   │   └── generate.js             # Generation page JS
│   └── img/                        # Images/logos
│
├── requirements.txt                # Python dependencies (UPDATED)
├── README.md                       # Main readme (existing)
├── HYBRID_ARCHITECTURE.md          # NEW: Architecture guide
└── IMPLEMENTATION_GUIDE.md         # NEW: This file
```

## Testing the System

### 1. Health Check

```bash
curl http://localhost:5000/health
```

Expected: `{"status": "healthy", ...}`

### 2. Test File Upload

```bash
curl -X POST \
  -F "file=@test_document.pdf" \
  -F "file_type=document" \
  http://localhost:5000/api/upload
```

### 3. Test Post Generation

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Write about leadership in tech",
    "tone": "professional",
    "length": "medium",
    "include_hashtags": true,
    "include_research": true
  }' \
  http://localhost:5000/api/generate
```

### 4. Test Research

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Digital Transformation",
    "context": "In healthcare sector"
  }' \
  http://localhost:5000/api/research
```

## Performance Tuning

### 1. Vector Database Performance

```python
# Reduce chunk size for faster retrieval
VECTOR_SEARCH_K = 3  # Default: 5

# Use faster embedding model
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
# vs
EMBEDDING_MODEL = "sentence-transformers/paraphrase-MiniLM-L6-v2"
```

### 2. Azure OpenAI Performance

```python
# Reduce context window if not needed
AZURE_MAX_TOKENS = 1000  # Default: 3000

# Adjust temperature for faster responses
AZURE_TEMPERATURE = 0.5  # Default: 0.7 (lower = faster)
```

### 3. Caching Strategy

```python
# Cache research results
CACHE_RESEARCH = True
CACHE_TTL = 86400  # 24 hours

# Cache embeddings
CACHE_EMBEDDINGS = True
```

## Debugging

### Enable Debug Mode

In `.env`:
```bash
DEBUG=True
LOG_LEVEL=DEBUG
```

### Check Logs

```bash
tail -f app.log
```

### Common Issues

**Issue: "No context available"**
- Solution: Upload documents to /upload first

**Issue: "Azure authentication failed"**
- Solution: Verify AZURE_* environment variables
- Check: `curl https://your-endpoint/health`

**Issue: "Vector DB initialization failed"**
- Solution: Verify ChromaDB installation
- Check: `python -c "import chromadb; print(chromadb.__version__)"`

**Issue: Slow generation**
- Solution: Check Azure OpenAI quota
- Solution: Reduce AZURE_MAX_TOKENS
- Solution: Check network connectivity

## Maintenance

### Regular Tasks

1. **Monitor Logs**
   ```bash
   tail -100 app.log | grep ERROR
   ```

2. **Clear Cache**
   ```python
   from services.research_service import ResearchService
   researcher = ResearchService()
   researcher.clear_cache()
   ```

3. **Backup Data**
   ```bash
   cp -r uploads/ backups/uploads_$(date +%s)
   cp -r data/ backups/data_$(date +%s)
   ```

4. **Check Health**
   ```bash
   curl http://localhost:5000/health
   curl http://localhost:5000/metrics
   ```

### Database Maintenance

ChromaDB automatically optimizes, but you can:

```python
from services.vector_db import VectorDBService

vdb = VectorDBService()
# Rebuild index if corrupted
vdb.rebuild_collection()
```

## Deployment

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

ENV FLASK_APP=app.py
ENV FLASK_ENV=production

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

### Environment Variables for Production

```bash
FLASK_ENV=production
DEBUG=False
SECRET_KEY=<strong-random-key>

# Scale settings
WORKERS=4
THREADS=2

# Database
VECTOR_DB_PERSISTENCE=True
VECTOR_DB_PATH=/data/chromadb

# Logging
LOG_LEVEL=WARNING
```

## API Documentation

### Generate Endpoint

**Endpoint:** `POST /api/generate`

**Request:**
```json
{
  "prompt": "string (required, min 10 chars)",
  "tone": "professional|casual|enthusiastic|informative (default: professional)",
  "length": "short|medium|long (default: medium)",
  "include_hashtags": "boolean (default: true)",
  "include_research": "boolean (default: true)",
  "include_cta": "boolean (default: false)"
}
```

**Response (200):**
```json
{
  "id": "post_123_...",
  "prompt": "...",
  "generated_content": "...",
  "rag_sources": ["doc1.pdf"],
  "research_context": {...},
  "creation_date": "2024-11-13T...",
  "status": "draft"
}
```

**Response (400/500):**
```json
{
  "error": "Error message"
}
```

## Next Steps

1. **Deploy to production**
   - Set up SSL/TLS
   - Configure reverse proxy (nginx)
   - Set up monitoring

2. **Add real web search**
   - Integrate Bing Search API or SerpAPI
   - Implement rate limiting

3. **Advanced features**
   - Multi-language support
   - Direct LinkedIn posting
   - Analytics dashboard
   - Team collaboration

4. **Optimization**
   - Implement response streaming
   - Add caching layer (Redis)
   - Optimize embeddings

For more information, see `HYBRID_ARCHITECTURE.md`

