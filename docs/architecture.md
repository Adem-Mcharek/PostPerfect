# PostPerfect Architecture Documentation

## System Overview

PostPerfect is a hybrid AI-powered LinkedIn post generator that combines multiple advanced techniques to create professional, contextually-rich content:

- **RAG (Retrieval-Augmented Generation)**: Uses uploaded documents as knowledge base
- **Few-Shot Learning**: Learns from professional post examples
- **Research Enrichment**: Adds current research context
- **Azure OpenAI**: GPT-4 powered generation

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Web Interface (Flask)                     │
│  • Generate Posts  • Upload Documents  • View History        │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                    API Layer (api_routes.py)                 │
│  POST /api/generate  • POST /api/upload  • GET /api/health   │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                   Core Services Layer                        │
├─────────────────────────────────────────────────────────────┤
│  PostGenerator      │ Orchestrates post generation           │
│  VectorDB           │ ChromaDB for document embeddings       │
│  FewShotLearner     │ Manages example posts                  │
│  ResearchService    │ Enriches with research context         │
│  ContentManager     │ Handles file uploads & processing      │
│  HealthService      │ System health monitoring               │
│  CacheService       │ Response caching                       │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                   Integration Layer                          │
├─────────────────────────────────────────────────────────────┤
│  AzureClient        │ Azure OpenAI API integration           │
│  LinkedInScraper    │ LinkedIn profile scraping (optional)   │
│  PromptUtils        │ Prompt engineering utilities           │
└─────────────────────────────────────────────────────────────┘
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                     Data Layer                               │
├─────────────────────────────────────────────────────────────┤
│  SQLite Database    │ Post history, metadata                 │
│  ChromaDB           │ Vector embeddings for RAG              │
│  File System        │ Uploaded documents                     │
└─────────────────────────────────────────────────────────────┘
```

---

## Core Components

### 1. **Post Generation Pipeline**

```
User Prompt
    ↓
┌──────────────────────────────┐
│  Context Gathering (Parallel) │
├──────────────────────────────┤
│  1. RAG Context              │ ← VectorDB (uploaded documents)
│  2. Research Context         │ ← ResearchService
│  3. Few-Shot Examples        │ ← FewShotLearner
└──────────────────────────────┘
    ↓
Build Enhanced Prompt
    ↓
Azure OpenAI (GPT-4)
    ↓
Generated LinkedIn Post
```

### 2. **Document Processing Flow**

```
Upload Document (PDF/DOCX/TXT)
    ↓
ContentManager.process_file()
    ↓
├─ Validate file type/size
├─ Extract text content
├─ Generate unique filename
└─ Save metadata
    ↓
VectorDB.add_document()
    ↓
├─ Generate embeddings (sentence-transformers)
├─ Store in ChromaDB
└─ Enable semantic search
```

### 3. **RAG (Retrieval-Augmented Generation)**

```
User Query
    ↓
Generate Query Embedding
    ↓
VectorDB.search_similar()
    ↓
├─ Semantic similarity search
├─ Top-k document chunks
└─ Relevance scoring
    ↓
Context Assembly
    ↓
Include in LLM Prompt
```

---

## Technology Stack

### Backend
- **Framework**: Flask 3.0
- **Language Model**: Azure OpenAI (GPT-4)
- **Vector Database**: ChromaDB 0.4.22
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2)
- **Database**: SQLite
- **Caching**: Flask-Caching

### Document Processing
- **PDF**: PyPDF2
- **DOCX**: python-docx
- **RTF**: striprtf

### AI/ML Libraries
- **OpenAI SDK**: openai>=1.12.0
- **Transformers**: transformers>=4.36.0
- **PyTorch**: torch>=2.0.0
- **scikit-learn**: For additional ML utilities

### Web Scraping (Optional)
- **Selenium**: Browser automation
- **BeautifulSoup**: HTML parsing

---

## Service Details

### **PostGenerator** (`services/post_generator.py`)
**Purpose**: Orchestrates the entire post generation process

**Key Methods**:
- `generate_post_enhanced()`: Main generation with all context sources
- `_generate_with_enhanced_context()`: Combines RAG + Research + Examples
- `get_research_context()`: Fetches research enrichment

**Features**:
- Multi-source context aggregation
- Graceful degradation (works without documents)
- Error handling and logging
- Tone and length customization

---

### **VectorDB** (`services/vector_db.py`)
**Purpose**: Manages document embeddings and semantic search

**Key Methods**:
- `add_document()`: Store document with embeddings
- `search_similar()`: Semantic similarity search
- `get_collection_stats()`: Database statistics

**Technology**:
- ChromaDB for vector storage
- sentence-transformers for embeddings
- Cosine similarity for search

---

### **FewShotLearner** (`services/few_shot_learner.py`)
**Purpose**: Provides example-based learning for better generation

**Key Methods**:
- `get_examples()`: Retrieve relevant examples
- `format_examples()`: Format for prompt inclusion

**Features**:
- Filters by tone, length, style
- Maintains example quality
- Easy to add new examples

---

### **ResearchService** (`services/research_service.py`)
**Purpose**: Enriches posts with research context

**Key Methods**:
- `get_research()`: Fetch research for topic
- `cache_research()`: 24-hour caching

**Features**:
- Caching to reduce API calls
- Graceful fallback
- Easy to integrate real web search

---

### **ContentManager** (`services/content_manager.py`)
**Purpose**: Handles file upload and processing

**Key Methods**:
- `process_upload()`: Process uploaded files
- `validate_file()`: Security validation
- `extract_text()`: Multi-format text extraction

**Supported Formats**: PDF, DOCX, TXT, RTF

---

## Data Models

### **Post** (SQLite)
```python
{
    "id": int,
    "content": str,
    "prompt": str,
    "tone": str,
    "length": str,
    "created_at": datetime,
    "metadata": json
}
```

### **Document** (SQLite + ChromaDB)
```python
{
    "id": int,
    "filename": str,
    "file_type": str,
    "size": int,
    "uploaded_at": datetime,
    "embedding_id": str  # ChromaDB reference
}
```

---

## API Endpoints

### **POST /api/generate**
Generate a LinkedIn post with enhanced context

**Request**:
```json
{
  "prompt": "Your detailed prompt",
  "tone": "professional|casual|inspirational",
  "length": "short|medium|long",
  "include_hashtags": true,
  "include_research": true,
  "include_cta": false
}
```

**Response**:
```json
{
  "success": true,
  "post": "Generated LinkedIn post content...",
  "metadata": {
    "used_rag": true,
    "used_research": true,
    "used_examples": true
  }
}
```

---

### **POST /api/upload**
Upload document for RAG

**Request**: `multipart/form-data`
- `file`: Document file
- `file_type`: "document"|"speech"|"recommendation"
- `description`: Optional description

**Response**:
```json
{
  "success": true,
  "filename": "stored_filename.pdf",
  "file_id": 123
}
```

---

### **GET /api/health**
System health check

**Response**:
```json
{
  "status": "healthy",
  "components": {
    "azure": "ok",
    "database": "ok",
    "vector_db": "ok"
  }
}
```

---

## Configuration

### Environment Variables (`.env`)

```bash
# Azure OpenAI (Required)
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key
AZURE_MODEL_NAME=gpt-4-deployment-name
AZURE_API_VERSION=2023-12-01-preview

# Application
SECRET_KEY=your-secret-key
FLASK_ENV=development
DEBUG=True

# File Upload
UPLOAD_FOLDER=uploads
MAX_FILE_SIZE=16777216  # 16MB

# Vector Database
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
VECTOR_DB_COLLECTION=linkedin_content

# Logging
LOG_LEVEL=INFO
LOG_FILE=app.log

# Cache
CACHE_TYPE=simple
CACHE_DEFAULT_TIMEOUT=300
```

---

## Security Considerations

### File Upload Security
- File type validation (whitelist)
- File size limits (16MB default)
- Filename sanitization
- Content validation

### API Security
- Input sanitization
- Rate limiting (optional)
- Error message sanitization
- Secret key management

### Data Privacy
- Local storage only
- No external data sharing
- Session-based access
- Secure Azure credentials

---

## Performance Optimization

### Caching Strategy
- Research results: 24-hour cache
- Embeddings: Persistent in ChromaDB
- Flask caching: 5-minute default

### Parallel Processing
- Concurrent context retrieval (RAG + Research + Examples)
- Async-capable design
- Efficient vector search

### Database Optimization
- ChromaDB indexing
- SQLite with proper indices
- Batch operations where possible

---

## Error Handling

### Graceful Degradation
```
Generation Request
    ↓
Try: RAG Context ──────→ [Success] ──┐
    ↓ [Fail]                          ↓
Continue without RAG                   ↓
    ↓                                  ↓
Try: Research Context ─→ [Success] ──┤
    ↓ [Fail]                          ↓
Continue without Research              ↓
    ↓                                  ↓
Try: Few-Shot Examples → [Success] ──┤
    ↓ [Fail]                          ↓
Continue with basic prompt             ↓
    ↓                                  ↓
Generate Post ←────────────────────────┘
```

### Error Categories
1. **User Errors**: Invalid input, file format
2. **System Errors**: Database, Azure API
3. **Network Errors**: Connection timeouts
4. **Graceful Fallbacks**: Partial functionality

---

## Deployment Architecture

### Local Development
```
Flask Development Server (port 5000)
├── SQLite (local file)
├── ChromaDB (local directory)
└── Uploads (local directory)
```

### Production (Docker)
```
Docker Container
├── Gunicorn (WSGI server)
├── SQLite (mounted volume)
├── ChromaDB (mounted volume)
├── Uploads (mounted volume)
└── Environment variables
```

### Deployment Options
1. **Local**: Python + Flask dev server
2. **Docker**: Containerized deployment
3. **Cloud**: Azure App Service, AWS, GCP

---

## Monitoring & Health Checks

### Health Endpoints
- `/health`: Overall system health
- `/health/azure`: Azure OpenAI status
- `/health/database`: Database connectivity
- `/health/vector_db`: ChromaDB status

### Logging
- Structured logging with levels
- Rotating file logs
- Error tracking
- Performance metrics

---

## Future Enhancements

### Planned Features
- [ ] Streaming responses (real-time generation)
- [ ] Multi-language support
- [ ] Direct LinkedIn posting
- [ ] Advanced analytics dashboard
- [ ] Team collaboration features
- [ ] Custom fine-tuned models

### Integration Opportunities
- Real web search API (Bing, Google)
- Image generation (DALL-E)
- Scheduled posting
- A/B testing framework

---

## Testing Strategy

### Test Levels
1. **Unit Tests**: Individual component testing
2. **Integration Tests**: Service interaction testing
3. **E2E Tests**: Full workflow testing
4. **Performance Tests**: Load and stress testing

### Test Coverage
- Core services: 80%+ coverage
- API endpoints: 100% coverage
- Error paths: Comprehensive coverage

---

## Development Workflow

### Setup
```bash
1. Clone repository
2. Create virtual environment
3. Install dependencies: pip install -r requirements.txt
4. Configure .env with Azure credentials
5. Run: python app.py
```

### Development
```bash
# Run application
python app.py

# Run tests
python -m pytest tests/

# Check health
curl http://localhost:5000/health
```

---

## Troubleshooting Guide

### Common Issues

**Problem**: Azure authentication failed  
**Solution**: Verify `.env` has correct `AZURE_ENDPOINT`, `AZURE_API_KEY`, `AZURE_MODEL_NAME`

**Problem**: No context available  
**Solution**: Upload documents via `/api/upload` or web interface

**Problem**: Slow generation  
**Solution**: Check Azure quota, network connection, reduce token count

**Problem**: Import errors  
**Solution**: Run `pip install -r requirements.txt`

---

## References

- [Azure OpenAI Documentation](https://learn.microsoft.com/en-us/azure/ai-services/openai/)
- [ChromaDB Documentation](https://docs.trychroma.com/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Sentence Transformers](https://www.sbert.net/)

---

**Last Updated**: November 2024  
**Version**: 2.0 (Hybrid System)  
**Status**: Production Ready

