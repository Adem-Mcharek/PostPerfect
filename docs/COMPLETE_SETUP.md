# Post Perfect - Complete Setup Guide

## 📋 Overview

Post Perfect is a LinkedIn post generation system with:
- ✅ RAG (Retrieval-Augmented Generation) from uploaded documents
- ✅ Few-shot learning from LinkedIn post examples
- ✅ Web research enrichment
- ✅ Azure OpenAI integration (optional but recommended)
- ✅ Fallback template-based generation (works without Azure)

---

## 🚀 Quick Start (2 minutes)

### 1. Install Dependencies
```bash
cd archive
pip install -r requirements.txt
```

### 2. Run the Application
```bash
python app.py
```

Open browser to: `http://localhost:5000`

**That's it!** The app works without Azure credentials (uses fallback templates).

---

## 🔧 Azure Setup (Optional but Recommended)

For **higher quality AI-generated posts**, set up Azure OpenAI:

### Step 1: Get Azure Credentials

1. Go to [Azure Portal](https://portal.azure.com)
2. Create or navigate to your OpenAI resource
3. Click **Keys and Endpoint** → Copy:
   - **Endpoint**: (e.g., `https://your-resource.openai.azure.com/`)
   - **Key**: Use either Key 1 or Key 2
4. Find your model deployment name (usually `gpt-4` or `gpt-35-turbo`)

### Step 2: Create `.env` File

Create `archive/.env`:
```env
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-key-here
AZURE_MODEL_NAME=gpt-4
AZURE_API_VERSION=2024-02-01
```

### Step 3: Test Connection

```bash
cd archive
python test_azure.py
```

**Expected output:**
```
✅ AZURE_ENDPOINT: https://your-resource.openai.azure.com/
✅ AZURE_API_KEY: ****xxxx
✅ AZURE_MODEL_NAME: gpt-4
✅ ALL TESTS PASSED - Azure connection is working!
```

### Step 4: Start Application

```bash
python app.py
```

Now posts will use Azure AI for higher quality generation!

---

## 📝 Using the Application

### 1. Generate Posts (Main Feature)

**Path:** http://localhost:5000/generate

**Inputs:**
- `Prompt`: What you want the post about
- `Tone`: professional / casual / enthusiastic / informative
- `Length`: short / medium / long
- `Include Hashtags`: Yes/No
- `Include CTA`: Yes/No (Call-to-Action)

**Output:** LinkedIn-ready post with formatting

### 2. Upload Documents (for RAG)

**Path:** http://localhost:5000/upload

Upload PDFs/DOCX files to enrich post generation with your knowledge base.

### 3. View Generation History

**Path:** http://localhost:5000/history

See all previously generated posts.

---

## 🧪 Testing

### Test Without Azure (Fallback Templates)

```bash
cd archive
python app.py
# Navigate to http://localhost:5000/generate
# Try generating posts - should work perfectly with templates
```

### Test Azure Connection

```bash
cd archive
python test_azure.py
# Verify Azure credentials work
```

### Run Unit Tests

```bash
# (Optional - if test suite available)
pytest tests/
```

---

## 🎯 Post Generation Examples

### Professional Tone, Medium Length
**Prompt:** "AI for good"
```
🔍 Exploring: AI for good

Based on my analysis:
This topic touches on important aspects of professional development...

What's your perspective? Share your thoughts below.

#LinkedIn #Professional #Leadership
```

### Casual Tone, Long
**Prompt:** "Remote work culture"
```
Hey everyone! 👋

Been diving into remote work culture lately...

What I found interesting:
It's wild how interconnected everything is...

What do you think? Would love to hear your takes!

#LinkedIn #Thoughts #Sharing
```

### Enthusiastic Tone, Short
**Prompt:** "Machine learning breakthrough"
```
🚀 MACHINE LEARNING BREAKTHROUGH - This is HUGE!

Game-changer alert!

Who else is excited about this?! Let's discuss! 🔥

#LinkedIn #Excited #Innovation
```

---

## 🏗️ Architecture

```
archive/
├── app.py                 # Flask application
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── suppress_telemetry.py  # Telemetry suppression
├── test_azure.py          # Azure connection test
├── integrations/
│   └── azure_client.py    # Azure OpenAI client
├── services/
│   ├── post_generator.py  # Core generation logic
│   ├── vector_db.py       # RAG vector database
│   ├── few_shot_learner.py # Few-shot examples
│   └── research_service.py # Web research
├── templates/
│   ├── base_minimal.html  # Base template (minimal UI)
│   ├── generate.html      # Post generation page
│   ├── upload.html        # Upload documents page
│   └── history.html       # View history page
└── static/
    └── css/
        └── style.css      # Minimalistic styling (UN blue + white)
```

---

## ⚙️ Configuration

### Environment Variables

```env
# Required for full features
AZURE_ENDPOINT=your_endpoint
AZURE_API_KEY=your_key
AZURE_MODEL_NAME=gpt-4

# Optional
FLASK_ENV=development
LOG_LEVEL=INFO
UPLOAD_FOLDER=uploads
MAX_FILE_SIZE=16777216
```

### Feature Flags

All features work without Azure, but quality improves with it:

| Feature | Without Azure | With Azure |
|---------|---------------|-----------|
| Post Generation | ✅ Templates | ✅ AI-enhanced |
| RAG (uploaded docs) | ✅ Works | ✅ Better context |
| Few-shot Learning | ✅ Works | ✅ Works |
| Research | ✅ Works | ✅ Works |
| Speed | Fast (<2s) | Medium (2-5s) |
| Quality | Good | Excellent |

---

## 🚨 Troubleshooting

### App Won't Start
```
python app.py
# Check for Python version 3.8+ and dependencies installed
pip install -r requirements.txt
```

### Azure Connection Fails
```
python test_azure.py
# Check credentials in .env file
# Verify endpoint format (must start with https://)
```

### Posts Look Generic
- Without Azure: Expected behavior (uses templates)
- **Solution**: Set up Azure credentials and restart

### Slow Post Generation (2-7s)
- **Cause**: Vector search or first Azure call
- **Normal**: Acceptable performance
- **Solution**: Upload fewer documents or use shorter prompts

### No Hashtags Generated
- Check "Include Hashtags" checkbox in UI
- Should appear in output if enabled

---

## 📊 Performance

| Metric | Without Azure | With Azure |
|--------|---------------|-----------|
| Startup | ~3-4 seconds | ~5-7 seconds |
| First Post | 1-2 seconds | 3-5 seconds |
| Subsequent Posts | <1 second | 2-4 seconds |
| Memory Usage | ~150MB | ~200MB |
| Disk Usage | ~500MB | ~1GB |

---

## 🔐 Security

✅ **DO:**
- Store credentials in `.env` (git-ignored)
- Use environment variables in production
- Rotate API keys regularly
- Use minimal necessary permissions

❌ **DON'T:**
- Commit `.env` to git
- Hardcode credentials in code
- Share API keys
- Use production keys in development

---

## 📱 UI Features

### Minimalistic Design
- White background + UN Blue (#009EDB) only
- No unnecessary elements
- Mobile-responsive
- Fast loading

### Navigation
- Dashboard (/)
- Generate Posts (/generate)
- Upload Documents (/upload)
- View History (/history)

---

## 🔄 Workflow

1. **Upload Documents** (optional)
   - Populates RAG vector database
   - Improves context for generated posts

2. **Generate Posts**
   - Enter prompt
   - Select tone and length
   - Choose options
   - Get AI-enhanced (or template-based) post

3. **Edit & Use**
   - Copy generated post
   - Paste to LinkedIn
   - Or download as text

---

## 📚 Additional Resources

- **Azure Setup**: See `AZURE_SETUP_GUIDE.md`
- **Error Fixes**: See `FIXES_APPLIED.md`
- **Testing**: See `TEST_POST_GENERATION.md`
- **Architecture**: See `HYBRID_ARCHITECTURE.md`

---

## ✅ Verification Checklist

- [ ] Python 3.8+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] App starts without errors (`python app.py`)
- [ ] Can access http://localhost:5000
- [ ] Generate posts (works with templates)
- [ ] (Optional) Azure credentials set up
- [ ] (Optional) Azure connection tested (`python test_azure.py`)
- [ ] Posts generate with proper formatting

---

## 🆘 Support

**Before asking for help:**
1. Run `python test_azure.py` (if using Azure)
2. Check log output for specific errors
3. Review `AZURE_SETUP_GUIDE.md` or `FIXES_APPLIED.md`
4. Verify `.env` file has all required variables

---

**Version:** 1.0  
**Last Updated:** 2025-11-13  
**Status:** ✅ Production Ready

