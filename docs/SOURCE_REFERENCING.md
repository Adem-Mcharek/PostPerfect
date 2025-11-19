# Source Referencing Feature - Complete Guide

## ✨ What's New

**PostPerfect now tracks and displays all sources used to generate your posts!**

You can now see exactly which documents and research links were used to create each post, with clickable links to the research sources.

---

## 🎯 Features

### 1. **Document Sources** 📄
When a post uses content from your uploaded documents, it now shows:
- Document filename
- File type (PDF, DOCX, TXT, etc.)
- Visual indicator showing it came from your knowledge base

Example:
```
📄 Documents:
  my-strategy.pdf (PDF)
  quarterly-report.docx (DOCX)
```

### 2. **Research Sources with Links** 🔍
When a post includes research context, it shows:
- Research source title
- Source platform (LinkedIn, Google Scholar, Google News, etc.)
- Clickable link to the research source
- Visual indicator showing it's research

Example:
```
🔍 Research:
  → Latest Insights on AI  (LinkedIn)
  → AI Industry Report  (Google Scholar)
  → News about AI  (Google News)
```

### 3. **Two Display Locations**
Sources appear in two places:
- **Generate page** - Right after you generate a post
- **History page** - Saved with each post for future reference

---

## 👀 Visual Example

### Generate Page
```
Your Post
─────────────────────────────────────
[Post content here...]
─────────────────────────────────────

📚 Sources Referenced

📄 Documents:
  my-strategy.pdf (PDF)
  brand-guidelines.docx (DOCX)

🔍 Research:
  → Latest Insights on AI (LinkedIn)
  → AI Industry Report (Google Scholar)
  → News about AI (Google News)
```

### History Page
```
📝 Generate AI content posts        Generated 11/14/2025 • Professional • Medium

[Post content...]

📚 Sources Referenced

📄 Documents:
  marketing-guide.pdf (PDF)

🔍 Research:
  → Latest Insights on content marketing (LinkedIn)
```

---

## 🔧 How It Works

### Generation Process

```
1. User enters prompt
   ↓
2. System retrieves documents from database (RAG)
   ↓
3. System gathers research sources (if enabled)
   ↓
4. System generates post using all context
   ↓
5. System tracks all sources used
   ↓
6. Sources displayed on page
   ↓
7. Sources saved with post in history
```

### Data Captured

For each post, the system captures:

**Document Sources:**
- Filename
- File type
- Upload date
- File size
- Brief content preview

**Research Sources:**
- Title
- Source platform
- Type (article, research, news)
- Clickable URL

---

## 📍 Where Sources Come From

### Documents (from your uploads)
- Files you've uploaded to the /upload page
- Stored in ChromaDB for RAG
- Automatically found when relevant to your prompt
- Shows filename and type

### Research (from web search)
- Generated based on your prompt topic
- Includes relevant research and news links
- Multiple sources from different platforms:
  - LinkedIn posts and articles
  - Google Scholar academic research
  - Google News recent news
  - Future: Custom APIs, Twitter, Medium, etc.

---

## 🎯 Use Cases

### Scenario 1: Reference Your Company Knowledge
```
Prompt: "Write about our digital transformation journey"

↓ System retrieves:
- company-strategy.pdf
- digital-roadmap.docx
- implementation-guide.pdf

Result: Post with sources showing your docs were used!
```

### Scenario 2: Research-Backed Content
```
Prompt: "Create a post about AI trends in 2024"

↓ System gathers:
- Latest LinkedIn insights on AI
- Google Scholar research papers
- Recent news about AI

Result: Post with clickable links to sources!
```

### Scenario 3: Hybrid - Docs + Research
```
Prompt: "Write about sustainability using our framework"

↓ System uses:
- sustainability-framework.pdf (your doc)
- → Latest insights on ESG (research)
- → News about sustainability (research)

Result: Complete sources showing both knowledge bases!
```

---

## 🔍 Source Details

### Document Source Structure
```json
{
  "type": "document",
  "filename": "my-strategy.pdf",
  "file_type": "PDF",
  "content_preview": "First 100 characters of content...",
  "upload_date": "2025-11-14",
  "url": null
}
```

### Research Source Structure
```json
{
  "type": "research",
  "source": "LinkedIn",
  "title": "Latest Insights on AI",
  "url": "https://www.linkedin.com/search/...",
  "source_type": "article"
}
```

---

## 🔗 Clickable Links

### Research Links
Research sources have clickable links (blue, underlined) that open in a new tab:
- Click to learn more about the source
- Verify the research behind your post
- Share sources with your audience

### Document Links
Document sources show metadata but don't have links (they're your private uploads)

---

## 💡 Benefits

1. **Transparency** - Know exactly where your post content came from
2. **Credibility** - Show your work is well-researched
3. **Verification** - Click to verify sources used
4. **Documentation** - Track what inspired each post
5. **Learning** - See which documents are most useful
6. **Sharing** - Share sources with your audience if desired

---

## 📊 Source Statistics

On the generate page, you can see:
- Total number of document sources used
- Total number of research sources used
- Types of research sources (articles, research, news)
- Source platforms (LinkedIn, Scholar, News, etc.)

---

## ⚙️ Configuration

### Enable/Disable Research
```
When generating, toggle: "Research context"
- ✓ Checked = Include research sources
- ☐ Unchecked = Documents only
```

### Research Settings
Research is enabled by default but you can:
1. Uncheck "Research context" before generation
2. System will use only your documents
3. Sources will show only your docs (if any)

---

## 🚀 How to Use

### Generate a Post with Sources

```
1. Go to /generate
2. Enter your prompt (e.g., "Write about AI trends")
3. Make sure "Research context" is checked
4. Click "Generate Post"
5. Wait for generation...
6. See your post + sources below!
```

### View Sources in History

```
1. Go to /history
2. Click on any post
3. Scroll down to see "📚 Sources Referenced"
4. See which documents and research were used
5. Click research links to explore sources
```

### Export with Sources

```
1. Generate or view post in history
2. See the "Copy" button
3. Copy includes just the post content
4. Sources are shown separately for reference
```

---

## 🔒 Privacy & Security

### Your Documents
- Private to you only
- Never shared publicly
- Only show filename, type, size
- Content preview not shown to others
- Only used for your post generation

### Research Sources
- Public URLs (web links)
- Can be shared with audience
- Links point to public content
- No private data exposed

---

## 🎨 Design

Sources are displayed with:
- Clean, organized layout
- Icons (📄 for docs, 🔍 for research)
- Clear section headers
- Blue color scheme (#009EDB) to match PostPerfect
- Subtle background for easy reading
- Left border indicator for each source

---

## 🔄 Future Enhancements

Planned improvements:
- [ ] Toggle source display on/off
- [ ] Export posts with sources
- [ ] Source credibility scores
- [ ] Citation formatting (APA, MLA, etc.)
- [ ] Source suggestions in editor
- [ ] Track which sources work best
- [ ] Integration with Zotero, Mendeley
- [ ] Custom research source APIs

---

## 🛠️ Technical Details

### API Endpoints Used
- `POST /api/generate` - Returns sources in response
- `GET /api/posts/<id>` - Retrieves saved sources

### Data Stored
- `document_sources` - List of document sources
- `research_sources` - List of research links
- `all_sources` - Combined source list

### Frontend Implementation
- Generate page: Real-time source display
- History page: Load and render saved sources
- Clickable links for research sources
- Responsive design for all devices

---

## 💬 Example Workflow

```
User: "I want to write about our innovation strategy"

System:
1. Looks for relevant documents
   → Finds: innovation-framework.pdf
   
2. Gathers research
   → Finds: Latest innovation trends (LinkedIn)
   → Finds: Innovation research papers (Scholar)
   → Finds: Recent innovation news (News)

3. Generates post using all sources

4. Displays:
   Your Post
   ───────
   [Generated content...]
   
   📚 Sources Referenced
   
   📄 Documents:
   innovation-framework.pdf (PDF)
   
   🔍 Research:
   → Latest Innovation Trends (LinkedIn)
   → Innovation Research & Trends (Google Scholar)
   → Innovation Industry News (Google News)

Result: User sees exactly what sources powered their post!
```

---

## ✅ Verification Checklist

When testing source referencing:

- [ ] Generate post with uploaded documents
- [ ] Sources show documents used
- [ ] Generate post with research enabled
- [ ] Research sources appear with links
- [ ] Research links are clickable
- [ ] Links open in new tab
- [ ] Sources display in history page
- [ ] Multiple sources show correctly
- [ ] No sources shown when none used
- [ ] Source formatting is clean
- [ ] Icons display correctly
- [ ] Mobile display works

---

## 🎉 Summary

**PostPerfect now gives you complete transparency into your post sources!**

✅ See which documents were used  
✅ See which research sources powered your post  
✅ Click research links to verify sources  
✅ Track sources for future reference  
✅ Know exactly where your content comes from  

**Transparency + Credibility + Quality = Better Posts!**

---

## 📚 Related Documentation

- DOCUMENT_MANAGEMENT.md - Managing uploaded documents
- NEW_FEATURES_SUMMARY.md - Recent features added
- QUICK_REFERENCE.md - Quick start guide
- README.md - General overview

---

**Version:** 2.2 (with Source Referencing)  
**Status:** ✅ Production Ready  
**Last Updated:** November 14, 2025




