#!/usr/bin/env python3
"""
Download podcast transcripts from RSS feed.
Filters episodes from January 2025 onwards.
"""

import os
import re
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime

RSS_URL = "https://rss.buzzsprout.com/1538779.rss"
OUTPUT_DIR = "transcripts"
CUTOFF_DATE = datetime(2025, 1, 1, tzinfo=None)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
}

# Namespace mappings for podcast:transcript tags
NAMESPACES = {
    'podcast': 'https://podcastindex.org/namespace/1.0',
    'itunes': 'http://www.itunes.com/dtds/podcast-1.0.dtd'
}

def fetch_rss(url):
    """Fetch and parse RSS feed."""
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    return ET.fromstring(response.content)

def parse_pub_date(date_str):
    """Parse RSS pubDate to datetime."""
    try:
        return parsedate_to_datetime(date_str).replace(tzinfo=None)
    except Exception:
        return None

def sanitize_filename(title):
    """Create safe filename from episode title."""
    safe = re.sub(r'[^\w\s-]', '', title)
    safe = re.sub(r'\s+', '_', safe.strip())
    return safe[:100]

def get_transcript_urls(item):
    """Extract transcript URLs from episode item."""
    transcripts = {}
    for transcript in item.findall('podcast:transcript', NAMESPACES):
        url = transcript.get('url')
        content_type = transcript.get('type', '')

        if 'json' in content_type:
            transcripts['json'] = url
        elif 'srt' in content_type or 'subrip' in content_type:
            transcripts['srt'] = url
        elif 'vtt' in content_type:
            transcripts['vtt'] = url
        elif 'html' in content_type:
            transcripts['html'] = url

    return transcripts

def download_transcript(url, filepath):
    """Download transcript file."""
    try:
        response = requests.get(url, headers=HEADERS)
        response.raise_for_status()
        with open(filepath, 'wb') as f:
            f.write(response.content)
        return True
    except Exception as e:
        print(f"  Error downloading {url}: {e}")
        return False

def main():
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"Fetching RSS feed from {RSS_URL}...")
    root = fetch_rss(RSS_URL)

    episodes = []
    for item in root.findall('.//item'):
        title_elem = item.find('title')
        pub_date_elem = item.find('pubDate')

        if title_elem is None or pub_date_elem is None:
            continue

        title = title_elem.text
        pub_date = parse_pub_date(pub_date_elem.text)

        if pub_date is None:
            continue

        # Filter by cutoff date
        if pub_date < CUTOFF_DATE:
            continue

        transcripts = get_transcript_urls(item)
        if transcripts:
            episodes.append({
                'title': title,
                'date': pub_date,
                'transcripts': transcripts
            })

    print(f"Found {len(episodes)} episodes from January 2025 onwards with transcripts.\n")

    # Sort by date (oldest first)
    episodes.sort(key=lambda x: x['date'])

    # Download transcripts (using SRT format - common and readable)
    downloaded = 0
    for ep in episodes:
        date_str = ep['date'].strftime('%Y-%m-%d')
        safe_title = sanitize_filename(ep['title'])

        print(f"[{date_str}] {ep['title']}")

        # Prefer SRT, fallback to VTT, then JSON
        for fmt in ['srt', 'vtt', 'json']:
            if fmt in ep['transcripts']:
                url = ep['transcripts'][fmt]
                filename = f"{date_str}_{safe_title}.{fmt}"
                filepath = os.path.join(OUTPUT_DIR, filename)

                if download_transcript(url, filepath):
                    print(f"  Downloaded: {filename}")
                    downloaded += 1
                break

    print(f"\nDownloaded {downloaded} transcripts to '{OUTPUT_DIR}/' directory.")

if __name__ == "__main__":
    main()
