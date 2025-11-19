# Azure OpenAI Setup Guide

## 🎯 Quick Setup

### 1. Get Azure Credentials

You need three things from Azure:
1. **AZURE_ENDPOINT** - Your Azure OpenAI resource endpoint
2. **AZURE_API_KEY** - Your API key
3. **AZURE_MODEL_NAME** - Your deployment name (e.g., `gpt-4`, `gpt-35-turbo`)

**Steps:**
- Go to [Azure Portal](https://portal.azure.com)
- Create or find your OpenAI resource
- Click "Keys and Endpoint"
- Copy:
  - **Endpoint** (looks like: `https://your-resource.openai.azure.com/`)
  - **Key 1** or **Key 2**
- For model name, check your deployments in Azure

### 2. Set Environment Variables

Create/edit `.env` file in `archive/` directory:

```env
# Azure OpenAI Configuration
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-key-here
AZURE_MODEL_NAME=gpt-4
AZURE_API_VERSION=2024-02-01
```

**Important:** 
- The `.env` file is git-ignored for security
- Make sure NOT to commit your API keys
- Keep your credentials private!

### 3. Verify Connection

Run the test script:

```bash
cd archive
python test_azure.py
```

**Expected output:**
```
✅ AZURE_ENDPOINT: https://your-resource.openai.azure.com/
✅ AZURE_API_KEY: ****xxxx
✅ AZURE_MODEL_NAME: gpt-4
✅ AZURE_API_VERSION: 2024-02-01

✅ OpenAI library imported successfully
✅ Azure OpenAI client created successfully!
✅ API request successful!

📝 Response: Hello from Azure OpenAI!
✅ ALL TESTS PASSED - Azure connection is working!
```

---

## 🔍 Troubleshooting

### Error: "Missing required Azure credentials"

**Solution:** Add the three required variables to `.env`:
```env
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_API_KEY=your-key-here
AZURE_MODEL_NAME=gpt-4
```

### Error: "Failed to initialize Azure client"

**Possible causes:**
1. Invalid endpoint URL format
2. Wrong API key
3. Incorrect model name
4. Azure region not matching

**Solution:**
- Verify all credentials in Azure Portal
- Check endpoint format (should end with `/`)
- Ensure API key is from the correct resource
- Confirm model deployment exists in your resource

### Error: "API request failed"

**Possible causes:**
1. Rate limiting
2. Token limit exceeded
3. Invalid request format
4. Deployment not found

**Solution:**
- Check Azure quotas and limits
- Verify model deployment name matches exactly
- Review Azure logs for details

### Slow Posts Generation

If posts take 2-7 seconds to generate:
- This is **normal** during first generation (model loading)
- Subsequent requests are much faster
- If always slow, check Azure region latency

---

## 📋 API Version Options

Different API versions available:

| Version | Year | Notes |
|---------|------|-------|
| 2024-02-01 | 2024 | Latest (recommended) |
| 2023-12-01-preview | 2023 | Older but stable |
| 2023-05-15 | 2023 | Legacy |

---

## 🚀 Starting the App

Once Azure is configured:

```bash
cd archive
python app.py
```

Should see:
```
✅ Telemetry suppression activated
 * Running on http://127.0.0.1:5000
```

---

## ✅ Verification Checklist

- [ ] Azure credentials obtained from Portal
- [ ] `.env` file created with three variables
- [ ] `test_azure.py` runs successfully
- [ ] App starts without Azure errors
- [ ] Posts generate with proper formatting

---

## 🔐 Security Notes

**DO:**
- ✅ Store credentials in `.env` (git-ignored)
- ✅ Use environment variables for deployment
- ✅ Rotate keys regularly
- ✅ Use least-privilege service principals

**DON'T:**
- ❌ Commit `.env` to git
- ❌ Hardcode credentials in code
- ❌ Share API keys
- ❌ Use production keys in development

---

## 📞 Getting Help

If Azure setup fails:

1. Run `test_azure.py` to get detailed error
2. Check Azure Portal for resource status
3. Verify credentials exactly match Portal
4. Check Azure region availability
5. Review Azure logs for API errors

---

**Last Updated:** 2025-11-13  
**Status:** Complete Setup Guide ✅

