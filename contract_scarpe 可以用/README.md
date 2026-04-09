# Contact Scraper

A Python tool to extract email addresses and phone numbers from web pages.

## Features

✅ **Email & Phone Extraction** - Finds contact information on web pages
✅ **Error Handling** - Gracefully handles timeouts, connection errors, invalid URLs
✅ **Smart Rate Limiting** - 1.5 second delay between requests to avoid overwhelming servers
✅ **Batch Processing** - Process multiple links from a CSV file
✅ **CSV Output** - Results saved in organized CSV format

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Step 1: Prepare Your Input CSV

Create a `links.csv` file with a "link" column containing URLs:

```csv
link,company
https://example.com,Example Inc
https://www.google.com,Google
https://github.com,GitHub
```

The CSV can have additional columns (like `company`, `category`, etc.) - they'll be preserved in the output.

### Step 2: Run the Scraper

```bash
python contact_scraper.py
```

### Output

Results are saved to `contacts.csv`:

```csv
link,company,emails,phones
https://example.com,Example Inc,support@example.com; info@example.com,+1 (555) 123-4567
https://www.google.com,Google,contact@google.com,
https://github.com,GitHub,help@github.com; support@github.com,+1-415-XXX-XXXX
```

## Configuration

Edit the script's main section to adjust:

- **INPUT_FILE**: Change `'links.csv'` to your input file name
- **OUTPUT_FILE**: Change `'contacts.csv'` to your desired output file name
- **delay**: Increase/decrease delay between requests (default: 1.5 seconds)

```python
if __name__ == '__main__':
    INPUT_FILE = 'links.csv'
    OUTPUT_FILE = 'contacts.csv'
    scraper = ContactScraper(INPUT_FILE, OUTPUT_FILE, delay=1.5)
    scraper.run()
```

## How It Works

1. **Reads** your CSV file with links
2. **Fetches** each web page with proper headers
3. **Parses** HTML content
4. **Extracts** emails and phone numbers using regex patterns
5. **Saves** results to CSV file with all original columns + emails/phones

## Phone Number Formats Supported

- US/Canada: `(555) 123-4567`, `555-123-4567`, `+1 555 123 4567`
- International: `+44 20 XXXX XXXX`, etc.

## Notes

- Emails and phone numbers are separated by semicolons in the CSV
- Duplicate contacts are removed automatically
- Rate limiting is set to 1.5 seconds between requests (respectful to servers)
- If a page fails to load, that link is skipped and noted in the output
- Contact columns show empty string if no data found

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "No 'link' or 'url' column found" | Ensure your CSV has a column named "link" or "url" |
| Connection timeout errors | Sites may be blocking requests - try increasing delay |
| No emails/phones found | Some sites don't display contact info publicly |
| SSL certificate errors | Ensure requests library is up to date |
