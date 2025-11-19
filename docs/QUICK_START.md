# PostPerfect Quick Start Guide

## 🚀 Get Started in 5 Minutes

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment

Create `.env` file with your Azure credentials:

```bash
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-api-key
AZURE_MODEL_NAME=your-deployment-name
FLASK_ENV=development
```

### 3. Run the App

```bash
python app.py
```

Visit: http://localhost:5000

### 4. Start Generating Posts

1. **Upload a Document (Optional but Recommended)**
   - Click "Upload" 
   - Select PDF or DOCX file
   - Click Generate to add to knowledge base

2. **Generate Your First Post**
   - Click "Generate"
   - Enter your prompt: *"Write about innovation in tech"*
   - Click "Generate"
   - Edit if needed
   - Copy to clipboard

Done! 🎉

---

## 📋 Features

### Core Features
- ✅ **Prompt-Based Generation** - Write posts from your ideas
- ✅ **Document Context** - Ground posts in your documents
- ✅ **Research Enrichment** - Add current context
- ✅ **Few-Shot Learning** - Learn from examples
- ✅ **Editing** - Tweak generated content
- ✅ **History** - Track all posts

### Customization
- **Tone:** Professional, Casual, Enthusiastic, Informative
- **Length:** Short, Medium, Long
- **Options:** Hashtags, Call-to-Action, Research

---

## 🛠️ API Examples

### Generate a Post

```bash
curl -X POST http://localhost:5000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Write about remote work culture",
    "tone": "professional",
    "length": "medium",
    "include_hashtags": true,
    "include_research": true
  }'
```

### Upload a Document

```bash
curl -X POST http://localhost:5000/api/upload \
  -F "file=@myfile.pdf" \
  -F "file_type=document"
```

### Get Recent Posts

```bash
curl http://localhost:5000/api/posts/recent?limit=5
```

---

## 📁 File Structure

```
archive/
├── app.py                 # Main application
├── config.py             # Configuration
├── api_routes.py         # API endpoints
├── services/
│   ├── post_generator.py       # Generation logic
│   ├── few_shot_learner.py     # Examples
│   ├── research_service.py     # Research
│   └── vector_db.py            # Document database
├── templates/
│   ├── generate.html     # Main page
│   ├── upload.html
│   ├── history.html
│   └── ...
└── requirements.txt      # Dependencies
```

---

## 🔧 Common Tasks

### Change Settings

Edit `.env`:
```bash
# Model
AZURE_MODEL_NAME=gpt-4

# Performance
AZURE_MAX_TOKENS=2000
AZURE_TEMPERATURE=0.8

# Upload size
MAX_FILE_SIZE=33554432  # 32MB
```

### Add Custom Examples

Edit `services/few_shot_learner.py`:

```python
learner.add_example(
    "Your example post text...",
    {"style": "professional", "length": "medium"}
)
```

### Check System Health

```bash
curl http://localhost:5000/health
```

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| "No context available" | Upload documents first |
| "Azure auth failed" | Check .env variables |
| "Slow generation" | Reduce AZURE_MAX_TOKENS |
| "No modules found" | Run `pip install -r requirements.txt` |

---

## 📚 Learn More

- **Architecture:** See `HYBRID_ARCHITECTURE.md`
- **Setup:** See `IMPLEMENTATION_GUIDE.md`
- **Original Docs:** See `README.md`

---

## 💡 Pro Tips

1. **Upload domain-specific documents** - Results improve with relevant context
2. **Use detailed prompts** - More detail = better posts
3. **Try different tones** - See what resonates
4. **Enable research** - Adds current, relevant info
5. **Edit and save** - Refine generated content

---

## 🎯 What's New?

This is a **hybrid system** combining:

| Component | Source | Purpose |
|-----------|--------|---------|
| Vector DB | Archive | Document context (RAG) |
| Generation | Archive | Post creation & storage |
| Few-Shot Learning | Project | Example-guided generation |
| Research | Project | Context enrichment |
| UI | Archive | Minimalistic, clean interface |

**Key Difference:** Generates from **prompts** (not topics), uses **documents** (not scraping)

---

## 📞 Need Help?

1. Check logs: `tail -f app.log`
2. Run health check: `curl http://localhost:5000/health`
3. Review `IMPLEMENTATION_GUIDE.md`
4. Check `.env` configuration

---

**Happy posting!** 🚀

