import csv
import re
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, unquote
from typing import Tuple, Set
import sys
import json
from deep_translator import GoogleTranslator
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import random

class ContactScraper:
    def __init__(self, input_file: str, output_file: str, delay: float = 0.5, workers: int = 5, skip_translation: bool = False):
        """
        Initialize the scraper.

        Args:
            input_file: CSV file with links (expecting a 'link' or 'url' column)
            output_file: CSV file to write results
            delay: Delay between requests in seconds (default 0.5s)
            workers: Number of parallel workers (default 5)
            skip_translation: Skip translation to speed up (default False)
        """
        self.input_file = input_file
        self.output_file = output_file
        self.delay = delay
        self.workers = workers
        self.skip_translation = skip_translation
        self.session = self._create_session()
        self.lock = threading.Lock()  # For thread-safe operations

    def _create_session(self) -> requests.Session:
        """Create a session with rotating user agents to avoid blocking."""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        ]
        session = requests.Session()
        session.headers.update({
            'User-Agent': random.choice(user_agents),
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
        })
        session.timeout = 15
        return session

    def _get_thread_session(self) -> requests.Session:
        """Get or create a session for the current thread."""
        if not hasattr(self, '_thread_local'):
            self._thread_local = threading.local()

        if not hasattr(self._thread_local, 'session'):
            self._thread_local.session = self._create_session()

        return self._thread_local.session

    def _extract_emails(self, text: str) -> Set[str]:
        """Extract email addresses from text."""
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = set(re.findall(email_pattern, text))
        return emails

    def _extract_phones_from_tel_links(self, soup) -> Set[str]:
        """Extract phone numbers from tel: links."""
        phones = set()
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            if href.startswith('tel:'):
                phone = href.replace('tel:', '').strip()
                phone = re.sub(r'[ext.;x].*', '', phone)  # Remove extensions
                if self._is_valid_phone(phone):
                    formatted = self._format_phone_number(phone)
                    phones.add(formatted)
        return phones

    def _extract_phones_from_jsonld(self, soup) -> Set[str]:
        """Extract phone numbers from JSON-LD structured data."""
        phones = set()
        for script in soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                self._extract_phones_from_json(data, phones)
            except:
                pass
        return phones

    def _extract_phones_from_json(self, data, phones: Set[str]):
        """Recursively extract phone numbers from JSON-LD data."""
        if isinstance(data, dict):
            for key, value in data.items():
                if key in ['telephone', 'phone', 'phoneNumber', 'contactPoint']:
                    if isinstance(value, str):
                        phone = value.strip()
                        if self._is_valid_phone(phone):
                            formatted = self._format_phone_number(phone)
                            phones.add(formatted)
                    elif isinstance(value, dict) and 'telephone' in value:
                        phone = value['telephone'].strip()
                        if self._is_valid_phone(phone):
                            formatted = self._format_phone_number(phone)
                            phones.add(formatted)
                elif isinstance(value, (dict, list)):
                    self._extract_phones_from_json(value, phones)
        elif isinstance(data, list):
            for item in data:
                self._extract_phones_from_json(item, phones)

    def _is_valid_phone(self, phone: str) -> bool:
        """Check if string is a valid phone number."""
        digits_only = re.sub(r'\D', '', phone)
        return len(digits_only) >= 7

    def _extract_phone_numbers(self, text: str, soup) -> Set[str]:
        """Extract phone numbers from text and HTML structure."""
        phones = set()

        # 1. Extract from tel: links (most reliable)
        phones.update(self._extract_phones_from_tel_links(soup))

        # 2. Extract from JSON-LD structured data
        phones.update(self._extract_phones_from_jsonld(soup))

        # 3. Extract from text with better patterns
        phone_patterns = [
            # International format: +966-1-2345-6789 or +966 1 2345 6789
            r'\+\d{1,3}[\s\-.]?\(?\d{1,4}\)?[\s\-.]?\d{1,4}[\s\-.]?\d{1,4}(?:[\s\-.]?\d{1,4})?',
            # US/Canada: (123) 456-7890 or 123-456-7890
            r'\(?[\s]?(\d{3})\)?[\s\-.]?(\d{3})[\s\-.]?(\d{4})',
            # International without +: 966-1-2345-6789
            r'\b\d{2,3}[\s\-.]?\d{1,4}[\s\-.]?\d{1,4}[\s\-.]?\d{1,4}\b',
        ]

        for pattern in phone_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    phone = ''.join(match)
                else:
                    phone = match

                if self._is_valid_phone(phone):
                    formatted = self._format_phone_number(phone)
                    phones.add(formatted)

        return phones

    def _format_phone_number(self, phone: str) -> str:
        """Format and normalize phone number."""
        if not phone:
            return ""

        # URL decode if needed
        phone = unquote(phone)

        # Remove common extensions
        phone = re.sub(r'[ext.;x].*', '', phone, flags=re.IGNORECASE)

        # Remove whitespace, punctuation except +
        phone = re.sub(r'[\s\-\(\)\.\,]', '', phone)

        # Remove multiple + signs
        phone = re.sub(r'\++', '+', phone)

        # Remove all non-digit/plus characters
        phone = re.sub(r'[^\d\+]', '', phone)

        # Normalize country code prefixes
        # 00966 → +966, 0966 → +966
        phone = re.sub(r'^\+?0{2,}(\d)', r'+\1', phone)  # 00XXX → +XXX
        phone = re.sub(r'^0(\d)', r'+\1', phone)  # 0XXX → +XXX (but only at start)

        # Ensure starts with +
        if not phone.startswith('+'):
            phone = '+' + phone

        return phone

    def _deduplicate_phones(self, phones: Set[str]) -> Set[str]:
        """Remove duplicate phone numbers with different formatting and normalize prefixes."""
        normalized = {}

        for phone in phones:
            # Extract just digits for comparison
            digits_only = re.sub(r'\D', '', phone)

            if len(digits_only) >= 7:
                # Normalize to 11+ digit versions (most complete)
                # This helps identify duplicates like +966X and +9661X as the same
                key = digits_only[-10:]  # Use last 10 digits as base

                if key not in normalized:
                    normalized[key] = phone

        return set(normalized.values())

    def _translate_text(self, text: str, target_lang: str) -> str:
        """Translate text to target language."""
        if not text or len(text.strip()) < 3:
            return ""

        try:
            translator = GoogleTranslator(source_language='auto', target_language=target_lang)
            translated = translator.translate(text[:500])  # Limit to 500 chars for translation
            return translated
        except Exception as e:
            print(f"  [TRANSLATE_ERROR] {str(e)[:50]}")
            return text

    def _extract_company_name(self, soup) -> str:
        """Extract company name from page."""
        # Try meta og:site_name
        og_site = soup.find('meta', property='og:site_name')
        if og_site and og_site.get('content'):
            return og_site.get('content').strip()

        # Try meta og:title
        og_title = soup.find('meta', property='og:title')
        if og_title and og_title.get('content'):
            return og_title.get('content').strip()

        # Try title tag
        title = soup.find('title')
        if title and title.text:
            return title.text.strip()

        # Try h1
        h1 = soup.find('h1')
        if h1 and h1.text:
            return h1.text.strip()

        return ""

    def _extract_company_background(self, soup, text: str) -> str:
        """Extract company background/description from page."""
        # Try meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            desc = meta_desc.get('content').strip()
            if len(desc) > 10:
                return desc[:300]

        # Try og:description
        og_desc = soup.find('meta', property='og:description')
        if og_desc and og_desc.get('content'):
            desc = og_desc.get('content').strip()
            if len(desc) > 10:
                return desc[:300]

        # Try to find About section or about text
        for tag in soup.find_all(['p', 'div', 'section']):
            tag_text = tag.get_text(strip=True)
            if len(tag_text) > 50 and ('about' in tag_text.lower() or 'company' in tag_text.lower() or 'we are' in tag_text.lower()):
                return tag_text[:300]

        # Get first substantial paragraph
        paragraphs = soup.find_all('p')
        for p in paragraphs:
            p_text = p.get_text(strip=True)
            if len(p_text) > 50:
                return p_text[:300]

        return ""

    def _fetch_and_parse(self, url: str) -> Tuple[str, bool]:
        """
        Fetch and parse a URL with robust encoding handling and retry logic.

        Returns:
            Tuple of (html_text, success)
        """
        max_retries = 3
        for attempt in range(max_retries):
            try:
                if not url.startswith(('http://', 'https://')):
                    url = 'https://' + url

                session = self._get_thread_session()
                response = session.get(url, allow_redirects=True, timeout=15)
                response.raise_for_status()

                # Get raw bytes and decode with error handling
                html_bytes = response.content

                # Try encodings in order of likelihood
                encodings_to_try = [
                    response.encoding,
                    'utf-8',
                    'gb2312',  # Simplified Chinese
                    'gbk',     # Extended Chinese
                    'big5',    # Traditional Chinese
                    'latin-1',
                    'iso-8859-1'
                ]

                html_text = None
                for encoding in encodings_to_try:
                    if encoding is None:
                        continue
                    try:
                        html_text = html_bytes.decode(encoding, errors='ignore')
                        if html_text and len(html_text) > 100:
                            break
                    except:
                        continue

                if not html_text:
                    html_text = html_bytes.decode('utf-8', errors='ignore')

                return html_text, True

            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    wait = 2 ** attempt
                    time.sleep(wait)
                    continue
                print(f"  [TIMEOUT] {url}")
                return "", False
            except requests.exceptions.ConnectionError:
                if attempt < max_retries - 1:
                    wait = 2 ** attempt
                    time.sleep(wait)
                    continue
                print(f"  [ERROR] Connection error: {url}")
                return "", False
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429:  # Rate limited
                    if attempt < max_retries - 1:
                        wait = (2 ** attempt) * 2
                        time.sleep(wait)
                        continue
                print(f"  [ERROR] HTTP error {e.response.status_code}: {url}")
                return "", False
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(1)
                    continue
                print(f"  [ERROR] {str(e)[:50]}")
                return "", False

        return "", False

    def scrape_url(self, url: str) -> Tuple[Set[str], Set[str], str, str, str]:
        """Scrape a single URL and extract contacts, company name, and background (English and Mandarin)."""
        html, success = self._fetch_and_parse(url)

        if not success or not html:
            return set(), set(), "", "", ""

        try:
            # Parse HTML with error handling
            soup = BeautifulSoup(html, 'html.parser')

            # Extract company info before removing scripts
            company_name = self._extract_company_name(soup)
            company_background_en = self._extract_company_background(soup, html)

            # Translate to Mandarin (skip if flag is set)
            company_background_zh = ""
            if company_background_en and not self.skip_translation:
                company_background_zh = self._translate_text(company_background_en, 'zh-Hans')

            # Extract phones BEFORE removing scripts (need JSON-LD data)
            text = soup.get_text(separator=' ', strip=True)
            emails = self._extract_emails(text)
            phones = self._extract_phone_numbers(text, soup)  # Pass soup for structured data extraction

            # Remove script and style elements
            for script in soup(['script', 'style']):
                script.decompose()

            return emails, phones, company_name, company_background_en, company_background_zh
        except Exception as e:
            print(f"  [PARSE_ERROR] {str(e)[:50]}")
            return set(), set(), "", "", ""

    def _process_single_url(self, idx: int, total: int, row: dict, link_column: str) -> dict:
        """Process a single URL and return result."""
        url = row[link_column].strip()
        if not url:
            with self.lock:
                print(f"[{idx}/{total}] [SKIP] Empty link")
            return {**row, 'emails': '', 'phones': '', 'company_name': '', 'company_background_en': '', 'company_background_zh': ''}

        with self.lock:
            print(f"[{idx}/{total}] [SCRAPING] {url[:60]}")

        emails, phones, company_name, company_background_en, company_background_zh = self.scrape_url(url)

        # Deduplicate and clean phones
        phones = self._deduplicate_phones(phones)

        return {
            **row,
            'emails': '; '.join(sorted(emails)) if emails else '',
            'phones': '; '.join(sorted(phones)) if phones else '',
            'company_name': company_name if company_name else '',
            'company_background_en': company_background_en if company_background_en else '',
            'company_background_zh': company_background_zh if company_background_zh else ''
        }

    def run(self):
        """Main execution method with parallel processing."""
        try:
            # Read input CSV with encoding handling
            rows = []
            link_column = None

            # Try different encodings for the CSV file
            csv_encodings = ['utf-8-sig', 'utf-8', 'latin-1', 'cp1252', 'gbk', 'gb2312']

            for encoding in csv_encodings:
                try:
                    with open(self.input_file, 'r', encoding=encoding) as f:
                        reader = csv.DictReader(f)
                        if not reader.fieldnames:
                            print("[ERROR] Input file is empty or invalid")
                            return

                        # Find link column (try common names)
                        for col in ['link', 'url', 'Link', 'URL']:
                            if col in reader.fieldnames:
                                link_column = col
                                break

                        if not link_column:
                            print(f"[ERROR] No 'link' or 'url' column found. Available columns: {reader.fieldnames}")
                            return

                        rows = list(reader)
                        print(f"[INFO] CSV loaded with encoding: {encoding}")
                        break
                except (UnicodeDecodeError, UnicodeError):
                    continue
                except Exception as e:
                    print(f"[ERROR] Failed to read CSV with {encoding}: {str(e)[:50]}")
                    continue

            if not rows:
                print("[ERROR] Could not read CSV file with any encoding")
                return

            print(f"[INFO] Found {len(rows)} links to process")
            print(f"[INFO] Using {self.workers} parallel workers")
            if self.skip_translation:
                print(f"[INFO] Translation DISABLED (faster mode)\n")
            else:
                print(f"[INFO] Translation ENABLED\n")

            # Process URLs in parallel
            results = {}
            with ThreadPoolExecutor(max_workers=self.workers) as executor:
                futures = {}
                for idx, row in enumerate(rows, 1):
                    future = executor.submit(self._process_single_url, idx, len(rows), row, link_column)
                    futures[future] = idx

                for future in as_completed(futures):
                    result = future.result()
                    results[futures[future]] = result

            # Sort results by original index
            sorted_results = [results[i] for i in sorted(results.keys())]

            # Write output CSV with UTF-8 encoding
            fieldnames = list(rows[0].keys()) + ['emails', 'phones', 'company_name', 'company_background_en', 'company_background_zh'] if rows else ['emails', 'phones', 'company_name', 'company_background_en', 'company_background_zh']

            with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(sorted_results)

            print(f"\n[SUCCESS] Done! Results saved to: {self.output_file}")

        except FileNotFoundError:
            print(f"[ERROR] Input file not found: {self.input_file}")
        except Exception as e:
            print(f"[ERROR] {str(e)}")

if __name__ == '__main__':
    # Define input and output files
    INPUT_FILE = 'links.csv'
    OUTPUT_FILE = 'contacts.csv'

    print("[INFO] Contact Scraper Started\n")
    print(f"Input: {INPUT_FILE}")
    print(f"Output: {OUTPUT_FILE}\n")

    # Settings:
    # - delay: Time between requests (default 0.5s, faster than before)
    # - workers: Number of parallel threads (default 5, increase for more speed)
    # - skip_translation: Set to True to disable translation for faster processing

    scraper = ContactScraper(INPUT_FILE, OUTPUT_FILE, delay=0.3, workers=10, skip_translation=True)
    scraper.run()
