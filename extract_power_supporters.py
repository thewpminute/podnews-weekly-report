#!/usr/bin/env python3
"""
Extract Power Supporters from Podnews Weekly transcripts.
Finds the "thank you to our power supporters" sections and extracts names.
"""

import os
import re
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime

def parse_srt_file(filepath):
    """Parse an SRT file and return list of (timestamp, text) tuples."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split into subtitle blocks
    blocks = re.split(r'\n\n+', content.strip())
    segments = []

    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            # First line is index, second is timestamp, rest is text
            try:
                timestamp_line = lines[1]
                text = ' '.join(lines[2:])

                # Parse timestamp
                match = re.match(r'(\d{2}):(\d{2}):(\d{2})', timestamp_line)
                if match:
                    h, m, s = map(int, match.groups())
                    timestamp = f"{h:02d}:{m:02d}:{s:02d}"
                    segments.append((timestamp, text))
            except:
                continue

    return segments


def find_power_supporter_section(segments):
    """Find the section where power supporters are thanked."""
    full_text = ' '.join([s[1] for s in segments])

    # Look for "thank you to" followed by names near "power supporter"
    # The pattern is usually: "Thank you to [list of names]" after mentioning power supporters

    # Find indices of segments mentioning power supporters
    supporter_indices = []
    for i, (ts, text) in enumerate(segments):
        if 'power supporter' in text.lower():
            supporter_indices.append(i)

    return supporter_indices, full_text


def extract_names_from_context(segments, supporter_indices):
    """Extract names from the context around power supporter mentions."""
    names = []

    for idx in supporter_indices:
        # Get context: 2 segments before and 10 after
        start = max(0, idx - 2)
        end = min(len(segments), idx + 15)

        context_text = ' '.join([segments[i][1] for i in range(start, end)])

        # Look for "Thank you to" pattern followed by names
        match = re.search(r'[Tt]hank you to\s+(.+?)(?:All of you|who|\.|\!|If you)', context_text, re.DOTALL)
        if match:
            names_text = match.group(1)
            # Extract names - they're usually capitalized and separated by commas or 'and'
            potential_names = re.findall(r'([A-Z][a-z]+(?:\s+[A-Z][a-z\-]+)?)', names_text)
            names.extend(potential_names)

    return names


def extract_names_comprehensive(full_text):
    """
    More comprehensive name extraction looking for the thank you list pattern.
    """
    names = set()

    # Clean up the text - normalize whitespace
    full_text = re.sub(r'\s+', ' ', full_text)

    # Common words that aren't names (expanded list)
    skip_words = {
        'Thank', 'You', 'To', 'Our', 'Power', 'Supporters', 'Supporter',
        'And', 'The', 'Are', 'Who', 'Went', 'Have', 'All', 'Of', 'Us',
        'Yes', 'So', 'Is', 'It', 'This', 'That', 'With', 'For', 'From',
        'Being', 'Many', 'Others', 'Excellent', 'Credit', 'Card', 'People',
        'Like', 'Every', 'Single', 'Month', 'Their', 'Fame', 'Media',
        'He', 'She', 'They', 'But', 'Also', 'Those', 'One', 'Well', 'Hey',
        'Use', 'Could', 'Will', 'Please', 'Good', 'Great', 'Another',
        'Look', 'What', 'Anyway', 'Words', 'Thanks', 'Super', 'Talking',
        'Somewhere', 'Other', 'Speeches', 'Weekly', 'Daily', 'Tune',
        # Brand names / companies / sponsors that aren't supporter names
        'Apple', 'Spotify', 'Patreon', 'Facebook', 'Disney', 'Descript',
        'Riverside', 'Hindenburg', 'Overcast', 'Libsin', 'Acast', 'Fountain',
        'Podcasting', 'Pod', 'Linux', 'Tube', 'Oscar',
        'Studio Dragonfly', 'Clean Feed', 'Buzz Sprout', 'Buzzsprout',
        'Bus Sprout', 'Boss Sprout', 'Bus Brow', 'Buzz Brow',
        'Star Podcasting', 'Calaroga Shark', 'Blue Sky', 'Pivot Productions',
        'Decant Group', 'Podcast Movement', 'Weekly Review', 'Infinite Dial',
        'Power Supporters', 'Around Podcasting', 'American Express',
        # Host names - they wouldn't thank themselves
        'James Cridland', 'Sam Sethi', 'Sam', 'James', 'Sam Seth',
        # Research companies / not people
        'Edison Research', 'True Fans', 'Star Tempest', 'Pod News',
        # Countries / locations
        'Australia', 'New Zealand',
        # Misheard/garbage matches
        'Three Gosh', 'Mr Seffi', 'Mr Trump', 'Or Dave', 'James Appreciate',
        'Visa Ron', 'Estep Jr', 'Dermott', 'Smith', 'Dunkley', 'Janine',
        'John Mc', 'David John', 'Mzileen Smith',
    }

    def is_valid_name(name):
        """Check if a name appears to be a valid person name."""
        name = name.strip()
        if not name or len(name) < 3:
            return False
        if name in skip_words:
            return False
        # Skip single words that look like common words
        if ' ' not in name and name.lower() in {'speaker', 'janine', 'silas', 'eileen', 'brown', 'smith'}:
            # These could be last names only, keep them but mark for potential cleanup
            pass
        # Skip names that end with hyphen (incomplete)
        if name.endswith('-'):
            return False
        # Skip names with "Mc" prefix that got split
        if name == 'John Mc' or name.endswith(' Mc'):
            return False
        return True

    # Pattern 1: "people like [Name], he/she of [company] fame" - very common pattern
    people_like_pattern = r'people like ([A-Z][a-z]+(?:\s+[A-Z][a-z\-]+)?),?\s*(?:he|she|they)?\s*(?:of)?'
    for match in re.finditer(people_like_pattern, full_text):
        name = match.group(1).strip()
        if is_valid_name(name):
            names.add(name)

    # Pattern 2: Look for "John McDermott" style full names (First Last with Mc/Mac prefix handling)
    full_name_pattern = r'\b([A-Z][a-z]+\s+(?:Mc|Mac)?[A-Z][a-z\-]+)\b'

    # Find context around "power supporter" mentions
    supporter_contexts = re.finditer(r'.{200}power supporter.{200}', full_text, re.IGNORECASE)
    for context_match in supporter_contexts:
        context = context_match.group(0)
        for name_match in re.finditer(full_name_pattern, context):
            name = name_match.group(1).strip()
            if is_valid_name(name):
                names.add(name)

    # Pattern 3: "thank you to [Name], [Name]" sections
    thank_you_section = re.search(
        r'thank you (?:to|for)\s+(.{50,600}?)(?:power supporter|excellent|All of you|weeklypodnews|weekly\.podnews|If you)',
        full_text, re.IGNORECASE | re.DOTALL
    )
    if thank_you_section:
        text = thank_you_section.group(1)
        # Look for "First Last" patterns
        for name_match in re.finditer(full_name_pattern, text):
            name = name_match.group(1).strip()
            if is_valid_name(name):
                names.add(name)

    return names


def normalize_name(name):
    """Normalize name variations from transcription errors."""
    # Known transcription variations -> canonical name
    name_mappings = {
        'Neil Vellio': 'Neil Velio',
        'Brian Ensminger': 'Brian Entsminger',
        'Cy Jobling': 'Si Jobling',
        'Cy Joblin': 'Si Jobling',
        'Leo Velio': 'Neil Velio',
        'James Burtt': 'James Burt',
        'Clearweight Brown': 'Claire Waite-Brown',
        'Claywait Brown': 'Claire Waite-Brown',
        'Todd Cochran': 'Todd Cochrane',
        'Ms Eileen': 'Eileen Smith',
        'Megan Lazarevic': 'Megan Lazovick',
        'Andreaa Coscai': 'Andrea Coscai',
    }
    return name_mappings.get(name, name)


def process_all_transcripts(transcripts_dir):
    """Process all transcripts and extract power supporter data."""
    results = {}
    all_supporters = defaultdict(list)  # name -> list of episodes

    transcript_files = sorted(Path(transcripts_dir).glob('*.srt'))

    for filepath in transcript_files:
        filename = filepath.name
        # Extract date from filename
        date_match = re.match(r'(\d{4}-\d{2}-\d{2})', filename)
        if not date_match:
            continue

        date = date_match.group(1)
        title = filename.replace('.srt', '').replace(date + '_', '').replace('_', ' ')

        print(f"\nProcessing: {filename}")

        segments = parse_srt_file(filepath)
        supporter_indices, full_text = find_power_supporter_section(segments)

        if not supporter_indices:
            print(f"  No power supporter section found")
            continue

        print(f"  Found {len(supporter_indices)} power supporter mentions")

        # Extract names using multiple methods
        names1 = extract_names_from_context(segments, supporter_indices)
        names2 = extract_names_comprehensive(full_text)

        all_names = set(names1) | names2

        # Filter and clean names
        cleaned_names = set()
        for name in all_names:
            # Skip if it's a common word or too short
            name = name.strip()
            if len(name) > 2 and name[0].isupper():
                # Skip if it contains numbers or special chars
                if re.match(r'^[A-Za-z\s\-]+$', name):
                    cleaned_names.add(name)

        if cleaned_names:
            # Normalize names for consistent counting
            normalized_names = set()
            for name in cleaned_names:
                normalized_names.add(normalize_name(name))

            print(f"  Extracted names: {sorted(normalized_names)}")
            results[date] = {
                'date': date,
                'title': title,
                'filename': filename,
                'supporters': list(normalized_names)
            }

            for name in normalized_names:
                all_supporters[name].append({
                    'date': date,
                    'title': title
                })

    return results, all_supporters


def generate_report(results, all_supporters):
    """Generate a JSON report of power supporters over time."""

    # Sort supporters by number of mentions
    sorted_supporters = sorted(
        all_supporters.items(),
        key=lambda x: len(x[1]),
        reverse=True
    )

    report = {
        'generated': datetime.now().isoformat(),
        'total_episodes_analyzed': len(results),
        'unique_supporters': len(all_supporters),
        'supporters_by_mentions': [
            {
                'name': name,
                'mention_count': len(episodes),
                'episodes': episodes
            }
            for name, episodes in sorted_supporters
        ],
        'episodes': results
    }

    return report


def main():
    transcripts_dir = Path(__file__).parent / 'transcripts'

    print("Extracting Power Supporters from Podnews Weekly transcripts...")
    print("=" * 60)

    results, all_supporters = process_all_transcripts(transcripts_dir)

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Episodes with power supporter mentions: {len(results)}")
    print(f"Unique supporter names found: {len(all_supporters)}")

    print("\nTop 20 Most Mentioned Supporters:")
    sorted_supporters = sorted(all_supporters.items(), key=lambda x: len(x[1]), reverse=True)
    for name, episodes in sorted_supporters[:20]:
        print(f"  {name}: {len(episodes)} episodes")

    # Generate and save report
    report = generate_report(results, all_supporters)

    output_file = Path(__file__).parent / 'power_supporters_report.json'
    with open(output_file, 'w') as f:
        json.dump(report, f, indent=2)

    print(f"\nReport saved to: {output_file}")


if __name__ == '__main__':
    main()
