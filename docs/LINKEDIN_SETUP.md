# LinkedIn Scraping Setup Guide

## Required Environment Variables

Add these to your `.env` file for persistent LinkedIn authentication:

```env
# LinkedIn Credentials (Required for persistent login)
LINKEDIN_EMAIL=your.email@example.com
LINKEDIN_PASSWORD=your_linkedin_password

# ITU LinkedIn URL (default is provided)
ITU_LINKEDIN_URL=https://www.linkedin.com/company/international-telecommunication-union/
```

## 🚀 **NEW: Persistent Session Management**

The system now maintains persistent LinkedIn login sessions, eliminating the need to re-authenticate for each scraping operation.

### Key Features:

1. **Persistent Browser Profile**: Uses a dedicated browser profile to maintain login sessions
2. **Automatic Session Validation**: Checks for existing valid sessions before attempting login
3. **Page URL-Based Scraping**: Specify any LinkedIn page URL to scrape (not just ITU)
4. **Session Persistence**: Once logged in, stays logged in across app restarts
5. **Consistent IP/User Agent**: Reduces LinkedIn security challenges

## How It Works

1. **First Login**: System uses credentials from `.env` file and saves session to persistent browser profile
2. **Subsequent Runs**: Checks for existing session first - no re-login needed
3. **Session Validation**: Automatically validates and reuses existing LinkedIn sessions
4. **Any Page Scraping**: You can now scrape from any LinkedIn company/profile page

## Benefits of Persistent Sessions

- ✅ **No more repeated login prompts**
- ✅ **Faster scraping (no login delay)**
- ✅ **Fewer security challenges from LinkedIn**
- ✅ **Consistent browser fingerprint**
- ✅ **Session survives app restarts**
- ✅ **Scrape any LinkedIn page, not just ITU**

## Usage

### 1. Setup Environment Variables
```env
LINKEDIN_EMAIL=your.email@example.com
LINKEDIN_PASSWORD=your_linkedin_password
```

### 2. First Time Login
- Start the app
- Go to "Scraped Posts" page
- Click "Trigger Scraping"
- Enter any LinkedIn page URL
- System will login once and save session

### 3. Future Scraping
- No credentials needed
- Just enter the LinkedIn page URL you want to scrape
- System automatically uses saved session

## Supported LinkedIn URLs

You can now scrape from:
- ✅ Company pages: `https://www.linkedin.com/company/company-name/`
- ✅ Personal profiles: `https://www.linkedin.com/in/username/`
- ✅ University pages: `https://www.linkedin.com/school/university-name/`
- ✅ Any LinkedIn page with posts

## Session Management

- **Session Storage**: Saved in `browser_profile/` directory
- **Session Info**: Tracked in `linkedin_session.json`
- **Auto-Cleanup**: Sessions automatically validated before use
- **Manual Reset**: Delete `browser_profile/` folder to reset session

## Troubleshooting

If you encounter login issues:
1. Delete the `browser_profile/` folder
2. Restart the application
3. Let the system re-authenticate

The persistent session system dramatically improves the scraping experience by eliminating repetitive authentication!
