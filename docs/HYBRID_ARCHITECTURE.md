# PostPerfect: Hybrid Post Generation System

## Overview

PostPerfect is an advanced LinkedIn post generator that combines multiple AI techniques and data sources to create authentic, context-rich, and engaging professional content. It's a hybrid system that leverages:

- **Vector Database (RAG)** - Semantic search over user-uploaded documents
- **Few-Shot Learning** - Learning from professional post examples
- **Research Context** - Enriching posts with current information
- **Azure OpenAI** - Advanced language generation
- **Prompt-Based Generation** - User-controlled content creation

## Architecture

### Core Components

```
┌─────────────────────────────────────────────────────────┐
│                    Web Interface (Flask)                 │
│  ┌───────────────────────────────────────────────────┐  │
│  │  /generate        Generate post from prompt       │  │
│  │  /upload          Upload documents (PDF, DOCX)   │  │
│  │  /documents       Manage uploaded files           │  │
│  │  /history         View generated posts            │  │
│  │  /research        Get research context            │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
         ▼
┌─────────────────────────────────────────────────────────┐
│              Post Generation Pipeline                    │
│  ┌────────────────────────────────────────────────────┐ │
│  │  1. Extract prompt from user                       │ │
│  │  2. Retrieve RAG context from documents (Vector DB)│ │
│  │  3. Gather research context (Research Service)    │ │
│  │  4. Load few-shot examples (Few-Shot Learner)     │ │
│  │  5. Build enhanced prompt with all context        │ │
│  │  6. Generate with Azure OpenAI                    │ │
│  │  7. Store result with metadata                    │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
         ▼
┌─────────────────────────────────────────────────────────┐
│              Data Sources & Services                     │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │ Vector DB    │  │ Research     │  │ Few-Shot    │  │
│  │ (ChromaDB)   │  │ Service      │  │ Learner     │  │
│  │              │  │              │  │             │  │
│  │ • Documents  │  │ • Web Search │  │ • Examples  │  │
│  │ • Embeddings │  │ • Topics     │  │ • Styles    │  │
│  │ • Metadata   │  │ • Insights   │  │ • Tones     │  │
│  └──────────────┘  └──────────────┘  └─────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Service Layer Architecture

#### 1. **PostGenerator Service** (`services/post_generator.py`)
Main orchestrator for post generation with enhanced capabilities.

**Methods:**
- `generate_post_enhanced()` - Main generation method with all features
- `_get_rag_context()` - Retrieves relevant documents via semantic search
- `_generate_with_enhanced_context()` - Combines all context sources
- `get_research_context()` - Gets enrichment research data

#### 2. **Vector Database Service** (`services/vector_db.py`)
Manages document embeddings and semantic search (ChromaDB).

**Features:**
- Document ingestion and embedding
- Similarity-based retrieval
- Metadata tracking
- Health checks

#### 3. **Few-Shot Learner** (`services/few_shot_learner.py`)
Manages example posts for prompt engineering.

**Features:**
- Example categorization by style and length
- Dynamic example selection
- Format examples for prompt inclusion
- Learn from user-generated content

#### 4. **Research Service** (`services/research_service.py`)
Enriches posts with contextual research.

**Features:**
- Topic research and insight extraction
- Related topics identification
- Recent developments tracking
- Caching for performance

#### 5. **Content Manager Service** (`services/content_manager.py`)
Manages file uploads and document processing.

**Features:**
- File validation and storage
- Document processing (PDF, DOCX, etc.)
- Metadata management
- Vector DB integration

### API Endpoints

#### Post Generation
```bash
POST /api/generate
{
    "prompt": "Write about digital transformation in healthcare",
    "tone": "professional",
    "length": "medium",
    "include_hashtags": true,
    "include_research": true,
    "include_cta": false
}

Response:
{
    "id": "post_123_20241113_120000",
    "prompt": "Write about digital transformation...",
    "generated_content": "The future of healthcare...",
    "rag_sources": ["document1.pdf", "document2.pdf"],
    "research_context": {...},
    "creation_date": "2024-11-13T12:00:00",
    "status": "draft"
}
```

#### Document Upload
```bash
POST /api/upload
Form Data:
  - file: (PDF/DOCX file)
  - file_type: "recommendation" | "speech" | "document"
  - description: "Optional description"

Response:
{
    "message": "File uploaded successfully",
    "file_id": "file_123",
    "filename": "document.pdf"
}
```

#### Research Endpoint
```bash
POST /api/research
{
    "topic": "AI Ethics",
    "context": "Optional additional context"
}

Response:
{
    "success": true,
    "topic": "AI Ethics",
    "research": {
        "key_insights": [...],
        "related_topics": [...],
        "recent_developments": [...]
    }
}
```

## Data Flow

### Post Generation Flow

```
User Input (Prompt)
    ↓
Validate Input
    ↓
┌───────────────────────────────────────┐
│ Parallel Processing:                  │
│ 1. RAG Context Retrieval              │
│ 2. Research Context Gathering         │
│ 3. Few-Shot Example Selection         │
└───────────────────────────────────────┘
    ↓
Build Enhanced Prompt with:
    • User prompt
    • RAG context (if available)
    • Research insights
    • Example posts
    • Tone/length specifications
    ↓
Generate with Azure OpenAI
    ↓
Format Output
    ↓
Store in Database
    ↓
Return to User
```

## Configuration

### Environment Variables

```bash
# Azure OpenAI
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key
AZURE_MODEL_NAME=your-deployment-name
AZURE_API_VERSION=2024-02-01

# Vector Database
VECTOR_DB_URL=optional-chromadb-url
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
VECTOR_DB_COLLECTION=linkedin_content

# Application
DEBUG=True
FLASK_ENV=development
UPLOAD_FOLDER=uploads
MAX_FILE_SIZE=16777216  # 16MB

# Logging
LOG_LEVEL=INFO
LOG_FILE=app.log
```

## Usage Guide

### Basic Generation

1. **Upload Documents** (Optional but Recommended)
   - Go to Upload page
   - Upload PDF/DOCX files
   - Files are processed and indexed

2. **Generate Post**
   - Go to Generate page
   - Enter your prompt
   - Select tone and length
   - Toggle research and hashtags
   - Click Generate

3. **Edit and Refine**
   - Edit generated content
   - Copy to clipboard
   - Regenerate if needed

### Advanced Features

#### Research Integration
Enable "Research context" to:
- Add current information to prompts
- Include recent developments
- Enrich with topical insights
- Cache results for performance

#### Few-Shot Learning
System automatically:
- Learns from professional post examples
- Matches tone and style
- Provides writing guidance
- Improves over time

#### RAG (Retrieval-Augmented Generation)
Uploaded documents are:
- Converted to embeddings
- Stored in vector database
- Retrieved for relevant queries
- Used to ground post generation

## Features

### ✅ Implemented
- [x] Prompt-based post generation
- [x] Vector database integration (ChromaDB)
- [x] Few-shot learning examples
- [x] Research context enrichment
- [x] Document upload and processing
- [x] Azure OpenAI integration
- [x] Minimalistic web UI
- [x] Post editing and copying
- [x] Post history tracking
- [x] Multiple tone options
- [x] Customizable post length
- [x] Hashtag generation
- [x] Call-to-action options

### 🎯 Benefits

1. **Quality Content**
   - Multiple context sources
   - Few-shot learning guidance
   - Professional examples

2. **Contextual Accuracy**
   - RAG grounds content in documents
   - Research adds relevance
   - User control via prompts

3. **Flexibility**
   - No LinkedIn scraping needed
   - Works with any documents
   - Customizable tone and length
   - Optional research enhancement

4. **Robustness**
   - Graceful degradation
   - Fallback mechanisms
   - Error handling
   - Health checks

## Simplified UI

The UI is intentionally minimalistic:
- **Clean design** - No unnecessary elements
- **Fast loading** - Optimized performance
- **Mobile-responsive** - Works on all devices
- **Intuitive** - Minimal learning curve

### Key Pages
- **Generate** - Main post creation page
- **Upload** - Document management
- **Documents** - View uploaded files
- **History** - Generated posts archive
- **Dashboard** - Quick stats and recent activity

## Performance Considerations

1. **Caching**
   - Research results cached for 24 hours
   - Vector DB queries optimized
   - Recent posts cached

2. **Parallel Processing**
   - RAG, research, and examples fetched in parallel
   - Reduces overall generation time

3. **Database Indexing**
   - Vector DB uses HNSW for fast similarity search
   - Metadata indexed for quick retrieval

4. **Response Streaming** (Future)
   - Stream posts as they're generated
   - Better UX for longer content

## Security

- File upload validation
- Document encryption at rest (configurable)
- API authentication (configurable)
- Rate limiting (configurable)
- Input sanitization
- Error messages don't leak sensitive data

## Troubleshooting

### No Context Available
- Upload relevant documents to /upload
- Try broader prompts
- Check document file format (PDF, DOCX)

### Poor Generation Quality
- Refine your prompt with more details
- Upload domain-specific documents
- Try different tone/length combinations
- Enable research context

### Slow Generation
- Check network connection
- Verify Azure OpenAI availability
- Monitor server resources
- Check Vector DB health

## Future Enhancements

1. **Multi-Language Support**
   - Support for 10+ languages
   - Automatic translation

2. **Platform Integration**
   - Direct posting to LinkedIn
   - Cross-platform scheduling

3. **Advanced Analytics**
   - Content performance tracking
   - Engagement metrics
   - Optimization suggestions

4. **Collaborative Features**
   - Team workspaces
   - Shared document libraries
   - Approval workflows

5. **Content Templates**
   - Industry-specific templates
   - Role-based suggestions
   - Seasonal content ideas

## Support & Contribution

For issues, suggestions, or contributions:
1. Check existing documentation
2. Review error logs in `/app.log`
3. Check /health endpoint for system status
4. Submit detailed issue reports

## License

proprietary - 2024 PostPerfect Team

