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
├── app.py / api_routes.py      # Flask app + REST API
├── config.py / requirements.txt
├── docs/                       # Architecture, setup, deployment guides
├── services/                   # Post generation, research, vector DB, etc.
├── integrations/               # Azure + LinkedIn clients
├── utils/                      # Database, file + error helpers
├── templates/ & static/        # Frontend assets
├── tests/ (unit, integration, e2e)
└── deployment/                 # Scripts + health checks
```

---

## 📚 Documentation

Use the `docs/` folder for deep dives:
- **Getting Started**: `QUICK_START.md`, `COMPLETE_SETUP.md`, `AZURE_SETUP_GUIDE.md`
- **Architecture & Implementation**: `architecture.md`, `IMPLEMENTATION_GUIDE.md`, `HYBRID_ARCHITECTURE.md`
- **Features & Reference**: `DOCUMENT_MANAGEMENT.md`, `SOURCE_REFERENCING.md`, `TEST_POST_GENERATION.md`, `QUICK_REFERENCE.md`, `deployment-guide.md`

---

## ✨ Key Features

- **Multi-source context**: RAG over uploaded docs, optional research enrichment, few-shot examples
- **Flexible outputs**: Prompt-first workflow with tone/length presets, hashtags, CTAs
- **Document pipeline**: PDF/DOCX/TXT/RTF ingestion, automatic extraction, vector search
- **Operational guardrails**: Works offline, strong error handling, health checks, caching

---

## 🔧 Configuration

Required:
```
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key
AZURE_MODEL_NAME=gpt-4-deployment-name
```

Recommended extras live in `.env.example` (secret key, upload limits, logging, cache). Full list: `docs/COMPLETE_SETUP.md`.

---

## 🧪 Testing

```bash
# everything
python -m pytest tests/

# targeted suites
python -m pytest tests/unit/
python -m pytest tests/integration/
python -m pytest tests/e2e/
```

---

## 🚀 Deployment

Local: `python app.py` then hit `http://localhost:5000`  
Docker: `docker-compose up --build`  
Production: see `docs/deployment-guide.md`

---

## 📊 API Endpoints

```
POST /api/generate
{
  "prompt": "...",
  "tone": "professional",
  "length": "medium",
  "include_hashtags": true,
  "include_research": true
}

POST /api/upload (multipart/form-data)
  file=@document.pdf
  file_type=document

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

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # then edit credentials
python app.py
```

---

## 🔍 Troubleshooting

Common fixes:
- Azure auth: verify `AZURE_*` values in `.env`
- Missing context: upload docs via UI or `/api/upload`
- Slow runs: confirm Azure quota/network, lower `AZURE_MAX_TOKENS`
- Import errors: reinstall with `pip install -r requirements.txt`
More detail: `docs/IMPLEMENTATION_GUIDE.md`.

---

Need help?  
- Start with `docs/`  
- Check `app.log` for runtime issues  
- Hit `/api/health` for live status

---

## 📄 License

MIT License – see `LICENSE`

---

**Version**: 2.0 (Hybrid System)  
**Status**: Production Ready  
**Last Updated**: November 2024

