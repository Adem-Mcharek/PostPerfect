# PostPerfect - LinkedIn Post Generator

AI-powered LinkedIn post generator using RAG, Few-Shot Learning, and Azure OpenAI.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Azure Credentials
Create a `.env` file in this directory:
```env
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key
AZURE_MODEL_NAME=your-deployment-name
```

### 3. Run the Application
```bash
python app.py
```

### 4. Open Browser
Navigate to: **http://localhost:5000**

---

## 📂 Project Structure

```
archive/
├── app.py                    # Flask application entry point
├── api_routes.py            # REST API endpoints
├── config.py                # Configuration management
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (create this)
├── .gitignore              # Git ignore rules
│
├── docs/                    # All documentation
│   ├── architecture.md      # System architecture
│   ├── QUICK_START.md       # Quick setup guide
│   ├── IMPLEMENTATION_GUIDE.md  # Detailed setup
│   └── ...                  # More documentation
│
├── services/                # Core business logic
│   ├── post_generator.py    # Post generation orchestrator
│   ├── few_shot_learner.py  # Example-based learning
│   ├── research_service.py  # Research enrichment
│   ├── vector_db.py         # ChromaDB integration
│   ├── content_manager.py   # File upload/processing
│   └── ...                  # More services
│
├── integrations/            # External API clients
│   ├── azure_client.py      # Azure OpenAI client
│   ├── linkedin_scraper.py  # LinkedIn scraping
│   └── prompt_utils.py      # Prompt engineering
│
├── models/                  # Data models
│   └── data_models.py       # SQLAlchemy models
│
├── utils/                   # Utility functions
│   ├── database.py          # Database operations
│   ├── error_handler.py     # Error management
│   ├── file_processor.py    # Document processing
│   └── ...                  # More utilities
│
├── templates/               # HTML templates
│   ├── base.html           # Base template
│   ├── generate.html       # Post generation page
│   ├── upload.html         # File upload page
│   └── ...                 # More templates
│
├── static/                  # Static assets
│   ├── css/                # Stylesheets
│   ├── js/                 # JavaScript
│   └── img/                # Images
│
├── tests/                   # All tests
│   ├── unit/               # Unit tests
│   ├── integration/        # Integration tests
│   └── e2e/                # End-to-end tests
│
├── deployment/              # Deployment scripts
│   ├── deploy.sh           # Linux deployment
│   ├── deploy.ps1          # Windows deployment
│   ├── health_check.py     # Health check script
│   └── ...                 # More deployment tools
│
├── uploads/                 # Uploaded documents (runtime)
├── chroma_db/              # Vector database (runtime)
└── linkedin_generator.db    # SQLite database (runtime)
```

---

## 📚 Documentation

All documentation is in the `docs/` folder:

### Getting Started
- **[Quick Start](docs/QUICK_START.md)** - 5-minute setup guide
- **[Complete Setup](docs/COMPLETE_SETUP.md)** - Detailed setup instructions
- **[Azure Setup](docs/AZURE_SETUP_GUIDE.md)** - Azure OpenAI configuration

### System Documentation
- **[Architecture](docs/architecture.md)** - Complete system architecture
- **[Implementation Guide](docs/IMPLEMENTATION_GUIDE.md)** - Development guide
- **[Hybrid Architecture](docs/HYBRID_ARCHITECTURE.md)** - Hybrid system design

### Features
- **[Document Management](docs/DOCUMENT_MANAGEMENT.md)** - Document upload and RAG
- **[Source Referencing](docs/SOURCE_REFERENCING.md)** - Source attribution
- **[Test Post Generation](docs/TEST_POST_GENERATION.md)** - Testing guide

### Reference
- **[Quick Reference](docs/QUICK_REFERENCE.md)** - Command reference
- **[Deployment Guide](docs/deployment-guide.md)** - Production deployment
- **[Post Generator Service](docs/post-generator-service.md)** - Service details

---

## ✨ Key Features

### 1. **Multi-Source Context Generation**
- **RAG**: Uses uploaded documents as knowledge base
- **Research**: Enriches with current research context
- **Few-Shot Learning**: Learns from professional examples

### 2. **Flexible Post Generation**
- Prompt-based (not topic-based)
- Multiple tones: Professional, Casual, Inspirational
- Multiple lengths: Short, Medium, Long
- Optional hashtags and CTAs

### 3. **Document Management**
- Upload PDF, DOCX, TXT, RTF files
- Automatic text extraction
- Vector embeddings for semantic search
- Document library management

### 4. **Robust System**
- Graceful degradation (works without documents)
- Comprehensive error handling
- Health monitoring
- Performance caching

---

## 🔧 Configuration

### Required Environment Variables
```bash
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key
AZURE_MODEL_NAME=gpt-4-deployment-name
```

### Optional Environment Variables
```bash
# Application
SECRET_KEY=your-secret-key
FLASK_ENV=development
DEBUG=True

# File Upload
UPLOAD_FOLDER=uploads
MAX_FILE_SIZE=16777216  # 16MB

# Logging
LOG_LEVEL=INFO
LOG_FILE=app.log

# Cache
CACHE_TYPE=simple
CACHE_DEFAULT_TIMEOUT=300
```

See `docs/COMPLETE_SETUP.md` for complete configuration options.

---

## 🧪 Testing

### Run All Tests
```bash
python -m pytest tests/
```

### Run Specific Test Suites
```bash
# Unit tests
python -m pytest tests/unit/

# Integration tests
python -m pytest tests/integration/

# End-to-end tests
python -m pytest tests/e2e/
```

---

## 🚀 Deployment

### Local Development
```bash
python app.py
# Visit http://localhost:5000
```

### Docker Deployment
```bash
docker-compose up --build
```

### Production Deployment
See `docs/deployment-guide.md` for detailed production deployment instructions.

---

## 📊 API Endpoints

### Generate Post
```bash
POST /api/generate
Content-Type: application/json

{
  "prompt": "Your detailed prompt",
  "tone": "professional",
  "length": "medium",
  "include_hashtags": true,
  "include_research": true
}
```

### Upload Document
```bash
POST /api/upload
Content-Type: multipart/form-data

file: document.pdf
file_type: document
description: Optional description
```

### Health Check
```bash
GET /api/health
```

---

## 🛠️ Technology Stack

- **Backend**: Flask 3.0, Python 3.8+
- **AI/ML**: Azure OpenAI, sentence-transformers, ChromaDB
- **Database**: SQLite, ChromaDB (vector)
- **Document Processing**: PyPDF2, python-docx
- **Frontend**: HTML, CSS, JavaScript, Bootstrap

---

## 📝 Development

### Setup Development Environment
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Run application
python app.py
```

### Code Structure
- **Services**: Business logic in `services/`
- **Integrations**: External APIs in `integrations/`
- **Utils**: Helper functions in `utils/`
- **Models**: Data models in `models/`
- **Tests**: All tests in `tests/`

---

## 🔍 Troubleshooting

### Common Issues

**Azure authentication failed**
- Check `.env` has correct `AZURE_ENDPOINT`, `AZURE_API_KEY`, `AZURE_MODEL_NAME`

**No context available**
- Upload documents via `/api/upload` or web interface

**Slow generation**
- Check Azure quota and network connection
- Reduce `AZURE_MAX_TOKENS` if needed

**Import errors**
- Run `pip install -r requirements.txt`

See `docs/IMPLEMENTATION_GUIDE.md` for more troubleshooting.

---

## 📞 Support

- **Documentation**: Check the `docs/` folder
- **Issues**: Review error logs in `app.log`
- **Health Check**: Visit `/api/health`

---

## 📄 License

[Add your license here]

---

**Version**: 2.0 (Hybrid System)  
**Status**: Production Ready  
**Last Updated**: November 2024

