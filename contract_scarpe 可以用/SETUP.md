# Contact Scraper - One-Click Setup

## 🚀 Quick Start (3 Steps)

### Step 1: Prepare Your Links
Create a file named `links.csv` with your URLs:

```csv
link,company
https://example.com,Example Company
https://another-site.com,Another Company
https://third-site.com,Third Company
```

**Requirements:**
- Must use column name: `link` or `url`
- Each URL on a new row
- You can add extra columns like `company`, `category`, etc.

---

### Step 2: Double-Click to Run

**Option A - Normal Mode (with translations):**
- Double-click: `run.bat`
- Includes English + Chinese descriptions
- Takes longer but comprehensive

**Option B - Fast Mode (no translations):**
- Double-click: `run_fast.bat`
- Extracts emails/phones/company only
- 2-3x faster!

---

### Step 3: Get Your Results

After running, open `contacts.csv` with:
- Excel
- Google Sheets
- Any text editor

**Output Columns:**
- `link` - Original URL
- `emails` - Found email addresses
- `phones` - Found phone numbers (+format)
- `company_name` - Company name extracted from site
- `company_background_en` - Description in English
- `company_background_zh` - Description in Chinese (normal mode only)

---

## 📋 Example File Structure

```
c:\Users\gwn01\Desktop\claude\
├── run.bat                    ← Double-click to run (normal)
├── run_fast.bat              ← Double-click to run (fast)
├── contact_scraper.py        ← Main script
├── links.csv                 ← Your input (create this)
├── contacts.csv              ← Your output (created after running)
└── SETUP.md                  ← This file
```

---

## ⚙️ Troubleshooting

### "Python is not installed"
- Install Python from: https://www.python.org/
- Make sure to check "Add Python to PATH"

### "links.csv not found"
- Create a `links.csv` file with URLs
- Use the example format above

### Script takes too long
- Use `run_fast.bat` instead
- Or edit `contact_scraper.py` line 190 and increase `workers` to 15-20

### Missing phone numbers
- Some websites don't display contact info publicly
- Try visiting the page manually to verify

---

## 💡 Tips

- **Batch Processing**: Process 50+ links in one go
- **Re-run anytime**: Add more URLs to `links.csv` and run again
- **Keep your data**: Results are saved in `contacts.csv`
- **Fast iteration**: Use `run_fast.bat` while testing

---

That's it! Just prepare your links and double-click `run.bat` 🎉
