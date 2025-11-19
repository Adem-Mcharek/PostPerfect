# Source Referencing - Visual Guide

## 🎯 The Problem Solved

**Before:** Posts were generated but you had no idea which sources were used.  
**Now:** Every post shows exactly which documents and research links were used!

---

## 📍 Where Sources Appear

### 1. Generate Page (Right After Creation)

```
┌─────────────────────────────────────┐
│      Your Post                      │
│  [Copy] [Edit]                      │
├─────────────────────────────────────┤
│                                     │
│  [Generated post content here...]   │
│                                     │
├─────────────────────────────────────┤
│                                     │
│  📚 Sources Referenced              │
│                                     │
│  📄 Documents:                      │
│     • strategy.pdf (PDF)            │
│     • guide.docx (DOCX)             │
│                                     │
│  🔍 Research:                       │
│     • → Latest AI Trends (LinkedIn) │
│     • → AI Papers (Google Scholar)  │
│     • → AI News (Google News)       │
│                                     │
└─────────────────────────────────────┘
```

### 2. History Page (View All Posts)

```
┌─────────────────────────────────────┐
│  📝 Post History                    │
│  [Generate AI posts]  [Copy] [Del]  │
│  11/14/2025 • Professional • Med    │
├─────────────────────────────────────┤
│                                     │
│  [Generated post content...]        │
│                                     │
│  📚 Sources Referenced              │
│                                     │
│  📄 Documents:                      │
│     • strategy.pdf (PDF)            │
│                                     │
│  🔍 Research:                       │
│     • → AI Trends (LinkedIn) ↗      │
│                                     │
└─────────────────────────────────────┘
```

---

## 📊 What Each Source Type Shows

### Document Sources

```
📄 Documents:

┌─────────────────────────────────┐
│ my-strategy.pdf                 │
│ (PDF)                           │
│                                 │
│ ← Blue left border = your file │
│ ← Shows filename & type        │
│ ← Private to you               │
└─────────────────────────────────┘
```

Features:
- Filename shown
- File type displayed
- Icon indicates it's from your docs
- No URL (private uploads)

### Research Sources

```
🔍 Research:

┌──────────────────────────────────┐
│ → Latest AI Trends (LinkedIn) ↗  │
│                                  │
│ ← Blue left border = research    │
│ ← Arrow indicates link           │
│ ← Clickable (opens new tab)      │
│ ← Source platform shown          │
└──────────────────────────────────┘
```

Features:
- Research title
- Source platform (LinkedIn, Scholar, News)
- Clickable arrow → link
- Opens in new tab
- Public URL

---

## 🎨 Color & Icons

### Colors
- **#009EDB** (UN Blue) - Titles and links
- **White** - Background
- **Light Blue** - Source boxes (rgba(0, 158, 219, 0.05))
- **Lighter Blue** - Metadata text

### Icons
- **📄** - Document sources
- **🔍** - Research sources  
- **📚** - Section header
- **→** - Research link arrow

### Visual Hierarchy
```
📚 Sources Referenced        ← Main heading (largest, bold)
                             ← Subtle separator line
📄 Documents:                ← Category heading (medium)
  my-file.pdf (type)         ← Individual source (smaller)
                             
🔍 Research:                 ← Category heading (medium)
  → Link Title (Source)      ← Clickable with arrow
```

---

## 📱 Responsive Design

### Desktop View
```
Full width source display
Multiple sources per row (if many)
Hover effects on links
Plenty of whitespace
```

### Tablet View
```
Adjusted width
Stacked layout for sources
Touches work well
Readable on smaller screens
```

### Mobile View
```
Full screen width
Single column layout
Touch-friendly links
Easy to scroll
Readable fonts
```

---

## 🔗 Interactive Elements

### Clickable Research Links

```
Hover:
  Link turns darker blue
  Cursor changes to pointer
  Slight underline appears

Click:
  Opens in new tab
  Doesn't affect current page
  Maintains your post view
```

### Non-Clickable Document Names

```
Document sources just show info:
  - Filename (not clickable)
  - Type (not clickable)
  - Private to user (can't share)
```

---

## 🎯 Example Scenarios

### Scenario 1: Using Only Documents

```
User uploads:
  • company-handbook.pdf
  • strategy-2024.docx

User generates: "Write about our vision"

Result shows:
  📚 Sources Referenced
  
  📄 Documents:
     company-handbook.pdf (PDF)
     strategy-2024.docx (DOCX)
  
  🔍 Research:
     (none - research disabled)
```

### Scenario 2: Using Only Research

```
User generates: "AI trends for 2024"
Document: (none uploaded)

Result shows:
  📚 Sources Referenced
  
  📄 Documents:
     (none used)
  
  🔍 Research:
     → Latest AI Trends (LinkedIn)
     → AI Research (Google Scholar)
     → AI News (Google News)
```

### Scenario 3: Hybrid (Docs + Research)

```
User has:
  • expertise-guide.pdf
  
User generates: "Share insights on leadership"
Research: enabled

Result shows:
  📚 Sources Referenced
  
  📄 Documents:
     expertise-guide.pdf (PDF)
  
  🔍 Research:
     → Leadership Trends (LinkedIn)
     → Research on Management (Scholar)
     → Leadership News (News)
```

### Scenario 4: No Sources Used

```
User generates with no documents
User disables research

Result shows:
  (No "Sources Referenced" section)
  (Post generated from templates/patterns only)
```

---

## 📋 Source Reference Format

### How Sources Are Stored

```json
{
  "all_sources": [
    {
      "type": "document",
      "filename": "my-strategy.pdf",
      "file_type": "PDF",
      "content_preview": "First 100 chars...",
      "upload_date": "2025-11-14",
      "url": null
    },
    {
      "type": "research",
      "source": "LinkedIn",
      "title": "Latest AI Trends",
      "url": "https://www.linkedin.com/...",
      "source_type": "article"
    }
  ]
}
```

---

## 🔄 Flow Diagram

```
User Generates Post
        ↓
System Retrieves Sources
  ├─ From uploaded docs
  └─ From research APIs
        ↓
System Tracks All Sources
  ├─ Document info
  └─ Research links
        ↓
System Generates Post
        ↓
Sources Displayed
  ├─ On generate page (real-time)
  └─ On history page (saved)
        ↓
User Sees Sources
  ├─ Which docs were used
  └─ Can click research links
```

---

## ✨ Key Features at a Glance

| Feature | Document | Research |
|---------|----------|----------|
| Shows Name | ✓ | ✓ |
| Shows Type | ✓ | ✓ |
| Shows Source Platform | ✗ | ✓ |
| Clickable Link | ✗ | ✓ |
| Opens New Tab | ✗ | ✓ |
| Private | ✓ | ✗ |
| Public/Shareable | ✗ | ✓ |

---

## 🎯 Usage Patterns

### Pattern 1: Professional Reference
```
Purpose: Credible post with sources
Process:
  1. Upload company docs
  2. Generate with research ON
  3. See sources below post
  4. Share post knowing sources are there
```

### Pattern 2: Learning from Sources
```
Purpose: Understand what influenced post
Process:
  1. Generate post
  2. Look at sources section
  3. Click research links
  4. Learn about the topics
  5. Improve future prompts
```

### Pattern 3: Documentation
```
Purpose: Track post origins
Process:
  1. Generate post
  2. Screenshot with sources
  3. Save for records
  4. Reference later if needed
```

### Pattern 4: Audience Engagement
```
Purpose: Share sources with followers
Process:
  1. Generate post
  2. Copy sources section
  3. Reply to post with sources
  4. Invite audience to explore
  5. Build thought leadership
```

---

## 💡 Best Practices

### When Creating Posts
✅ Enable research for current topics  
✅ Upload relevant documents first  
✅ Check sources after generation  
✅ Review research links if curious  

### When Sharing Posts
✅ Note which sources you used  
✅ Consider mentioning documents  
✅ Share research links if helpful  
✅ Build credibility through transparency  

### When Evaluating Posts
✅ Check if doc sources are relevant  
✅ Click research links to verify  
✅ Look for patterns in sources  
✅ Improve prompts based on sources  

---

## 🚀 Quick Actions

### View Sources in History
```
1. Go to /history
2. Find your post
3. Scroll to "📚 Sources Referenced"
4. See what was used
5. Click links to explore
```

### Generate with Specific Sources
```
1. Upload docs to /upload
2. Go to /generate
3. Write prompt about uploaded topic
4. Check "Research context"
5. Generate
6. See both docs and research!
```

### Disable Research Sources
```
1. Go to /generate
2. Uncheck "Research context"
3. Generate post
4. Only document sources shown
5. Faster generation
```

---

## 🎓 Learning Path

### Beginner
1. Generate a post
2. Scroll down to see sources
3. Notice document vs research
4. Click a research link

### Intermediate
1. Upload your documents
2. Generate with documents + research
3. Compare posts with/without docs
4. See how sources affect content

### Advanced
1. Upload strategic documents
2. Use specific prompts
3. Analyze source patterns
4. Optimize for best sources

---

## 🌟 Key Takeaways

✅ **Transparency** - Know exactly what sources powered your post  
✅ **Credibility** - Show your research and knowledge  
✅ **Verification** - Click to check sources are real  
✅ **Documentation** - Track what inspired each post  
✅ **Learning** - Understand what makes good posts  

---

**PostPerfect Source Referencing: Making your posts transparent and credible! 🎉**




