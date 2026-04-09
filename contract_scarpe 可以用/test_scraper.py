import sys
sys.path.insert(0, '.')
from contact_scraper import ContactScraper

# Test with fewer links and faster settings
scraper = ContactScraper('test_links.csv', 'test_output.csv', delay=0.3, workers=2, skip_translation=True)
scraper.run()
