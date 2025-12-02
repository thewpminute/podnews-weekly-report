#!/usr/bin/env python3
"""
Analyze Podnews Weekly transcripts and generate a comprehensive research report.
Extracts trends, entities, topics, and links findings to episode timestamps.
Uses spaCy NER for automatic person name detection.
"""

import os
import re
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import spacy

# Load spaCy model for Named Entity Recognition
print("Loading spaCy NER model...")
nlp = spacy.load("en_core_web_sm")

TRANSCRIPTS_DIR = "transcripts"
OUTPUT_FILE = "podnews_2025_report.json"

# ============================================================================
# KEYWORD DICTIONARIES FOR ANALYSIS
# ============================================================================

PODCASTING_2_0_TERMS = [
    "podcasting 2.0", "podcast 2.0", "podcast index",
    "value for value", "value4value", "v4v", "boostagram", "boost",
    "streaming sats", "satoshis", "lightning", "rss namespace",
    "podcast:transcript", "podcast:chapters", "podcast:value",
    "podcast:live", "podcast:social", "adam curry", "dave jones",
    "podcastindex.org", "new podcast apps", "fountain", "podverse",
    "castamatic", "curiocaster", "podfriend", "hypercatcher",
    "podcasting 3.0", "podcast 3.0", "godcaster"
]

MONEY_INVESTMENT_TERMS = [
    "million", "billion", "investment", "funding", "revenue",
    "acquisition", "acquired", "buyout", "valuation", "ipo",
    "profit", "profitable", "earnings", "ad revenue", "ad spend",
    "cpm", "sponsor", "sponsorship", "monetization", "monetize",
    "subscription", "premium", "paywall", "partner program",
    "payout", "payment", "deal", "market value", "market size",
    "industry worth", "advertising", "ad market"
]

VIDEO_TERMS = [
    "video podcast", "video podcasting", "youtube", "video-first",
    "video first", "video clip", "clips", "shorts", "reels",
    "tiktok", "visual", "watch", "viewing", "vodcast", "vlog",
    "video rss", "hls video", "video in rss"
]

RADIO_AUDIO_TERMS = [
    "radio", "broadcast", "broadcaster", "broadcasting",
    "fm radio", "am radio", "fm station", "am station", "fm band", "am band",
    "terrestrial radio", "bbc", "npr", "public radio", "commercial radio",
    "radio station", "radio show", "radio host", "on-air", "airwaves",
    "audio-only", "audio first", "audio-first", "audiogram",
    "spoken word", "talk radio", "news radio", "sports radio",
    "sirius", "siriusxm", "iheartradio", "tunein", "radio.com",
    "abc radio", "cbc radio", "radio network", "syndication", "syndicated"
]

PLATFORM_BRANDS = [
    "spotify", "apple podcasts", "apple", "youtube", "amazon",
    "audible", "wondery", "acast", "megaphone", "simplecast",
    "libsyn", "buzzsprout", "podbean", "anchor", "spreaker",
    "transistor", "captivate", "castos", "rss.com", "blubrry",
    "audioboom", "art19", "triton", "stitcher", "iheart",
    "iheartradio", "siriusxm", "pandora", "deezer", "podimo",
    "podcast addict", "overcast", "pocket casts", "castro",
    "google podcasts", "amazon music", "netflix", "patreon",
    "riverside", "squadcast", "zencastr", "podhome", "flightcast",
    "soundstack", "pave studios", "fresh air", "lower street",
    "pacific content", "podmatch", "podcast magic", "dax"
]

# Podcast hosting companies - comprehensive list from Livewire.io
# Source: https://livewire.io - used with attribution
HOSTING_COMPANIES = [
    # Top hosts by market share
    "spotify for creators", "spreaker", "buzzsprout", "podbean", "simplecast",
    "megaphone", "rss.com", "transistor", "libsyn", "captivate",
    "acast", "omny studio", "omnystudio", "podigee", "soundcloud",
    "redcircle", "ivoox", "audioboom", "blubrry", "substack",
    "ausha", "soundon", "castos", "art19", "firstory",
    "squarespace", "wideorbit", "subsplash", "podcaster.de", "audiomeans",
    "podomatic", "riverside", "triton digital", "triton", "letscast.fm",
    "podserve.fm", "podserve", "podspace", "prx", "soundstack",
    "mave", "pinecast", "podcastle", "feedpress", "alitu",
    "fireside", "springcast", "podcast.co", "podcastics", "futuri media",
    "castbox", "sonicbowl", "zencastr", "zencast", "julep hosting",
    "hubhopper", "podetize", "podcloud", "hello audio", "podster.fm",
    "cohost", "podhome", "podcastbude", "congregate", "podeo",
    "octopus", "audion", "enacast", "nucleus", "fusebox",
    "flightcast", "podtoo", "doctorpodcasting", "koelab", "wavpub",
    "podops", "djpod", "dropwave", "syndicast", "typlog",
    "audiostart", "afripods", "casted", "podcasts.com", "anchor"
]

# Podcast listening apps (comprehensive list)
PODCAST_APPS = [
    # Major platforms
    "spotify", "apple podcasts", "youtube", "google podcasts",
    "amazon music", "audible", "stitcher", "pandora", "deezer",
    # Popular third-party apps
    "pocket casts", "pocketcasts", "overcast", "castro", "podcast addict",
    "podimo", "iheartradio", "fountain", "podverse", "castbox",
    "player fm", "podcast republic", "antennapod", "downcast",
    "podcast guru", "snipd", "beyondpod", "doggcatcher", "podkicker",
    "podcruncher", "icatcher", "instacast", "radio public",
    # Podcasting 2.0 apps
    "castamatic", "curiocaster", "podfriend", "hypercatcher", "goodpods",
    "true fans", "truefans", "truefans.fm", "podchaser",
    # International apps
    "ivoox", "tunein", "tunein radio", "ximalaya", "gaana", "resso",
    # Other platforms
    "podbean", "siriusxm", "sirius xm", "luminary", "breaker",
    "laughable", "npr one", "otto radio", "podcoin", "podnods",
    "rssradio", "the podcast app", "mixerbox", "playdicast",
    "exoplayer", "rsbn"
]

# App name consolidation - maps variations to canonical names
APP_CONSOLIDATION = {
    "true fans": "True Fans",
    "truefans": "True Fans",
    "truefans.fm": "True Fans",
    "pocket casts": "Pocket Casts",
    "pocketcasts": "Pocket Casts",
    "podcast addict": "Podcast Addict",
    "apple podcasts": "Apple Podcasts",
    "google podcasts": "Google Podcasts",
    "amazon music": "Amazon Music",
    "player fm": "Player FM",
    "podcast republic": "Podcast Republic",
    "podcast guru": "Podcast Guru",
    "tunein radio": "TuneIn",
    "tunein": "TuneIn",
    "siriusxm": "SiriusXM",
    "sirius xm": "SiriusXM",
    "npr one": "NPR One",
    "otto radio": "Otto Radio",
    "radio public": "RadioPublic",
    "the podcast app": "The Podcast App",
    "icatcher": "iCatcher!",
}

REGIONS_COUNTRIES = [
    "united states", "us", "usa", "america", "uk", "united kingdom",
    "britain", "europe", "european", "germany", "france", "spain",
    "rtve", "australia", "canada", "india", "china", "japan",
    "asia", "latin america", "brazil", "mexico", "ireland",
    "nordic", "sweden", "arab", "middle east", "africa"
]

# ============================================================================
# NEW INDUSTRY CATEGORY LISTS
# ============================================================================

# Industry organizations and research firms
INDUSTRY_ORGANIZATIONS = [
    "iab", "interactive advertising bureau", "edison research", "triton digital",
    "podtrac", "chartable", "podsights", "podcast standards project",
    "podcast academy", "the podcast academy", "ambies", "webby awards",
    "sounds profitable", "cumulus", "cumulus media",  # Excluded: podnews (this show)
    "npr", "national public radio", "bbc", "prx", "radiotopia",
    "gimlet", "gimlet media", "stitcher", "siriusxm", "audacy",
    "iheart", "iheartmedia", "entercom", "westwood one",
    "nielsen", "comscore", "kantar", "ipsos", "global",
    "signal hill insights", "magellan ai", "veritone", "podscribe",
    "claritas", "artsai", "spotify advertising", "amazon ads"
]

# Major podcast networks and notable shows
PODCAST_NETWORKS_SHOWS = [
    # Networks
    "wondery", "the ringer", "barstool", "barstool sports", "crooked media",
    "earwolf", "maximum fun", "relay fm", "twit", "5by5", "exactly right",
    "pushkin", "pushkin industries", "lemonada", "lemonada media",
    "slate", "vox media", "new york times", "washington post",
    "daily wire", "the daily wire", "podcast one", "westwood one",
    "audiochuck", "dear media", "cadence13", "team coco", "parcast",
    # Notable shows mentioned
    "joe rogan", "joe rogan experience", "call her daddy", "crime junkie",
    "the daily", "serial", "this american life", "conan o'brien",
    "smartless", "armchair expert", "huberman lab", "lex fridman",
    "acquired", "all-in", "my favorite murder", "stuff you should know",
    "how i built this", "freakonomics", "radiolab", "planet money",
    "no agenda", "podcasting 2.0"  # Excluded: pod news weekly, podnews daily (this show)
]

# Technologies and standards
TECHNOLOGIES_STANDARDS = [
    # Podcast standards
    "rss feed", "podcast rss", "rss 2.0", "json feed",
    "id3 tag", "mp3 file", "aac codec", "opus codec",
    "guid", "enclosure tag", "media rss",
    # Podcasting 2.0 namespace
    "podcast namespace", "podcast:transcript", "podcast:chapters",
    "podcast:value", "podcast:live", "podcast:person", "podcast:funding",
    "podcast:soundbite", "podcast:trailer", "podcast:guid",
    # Protocols and tech
    "activitypub", "activity pub", "mastodon", "fediverse", "nostr",
    "lightning network", "bitcoin", "satoshis",
    "webvtt", "srt file", "transcript", "transcription",
    "descript", "otter.ai", "whisper", "openai whisper",
    "dynamic ad insertion", "programmatic ads", "programmatic advertising",
    "op3", "prefix analytics", "podping", "websub",
    "hls streaming", "live streaming",
    # AI/ML terms (more specific to avoid false positives)
    "artificial intelligence", "machine learning", "chatgpt",
    "claude ai", "large language model", "generative ai", "deepseek", "openai"
]

# Industry events and conferences
INDUSTRY_EVENTS = [
    "podcast movement", "podcast movement evolutions",
    "podfest", "podfest expo", "she podcasts live", "on air fest",
    "hot pod summit", "podcast show london", "the podcast show",
    "radio days", "radiodays europe", "nab show",
    "sxsw", "south by southwest",
    "international podcast day", "world podcast day",
    "podcast upfronts", "iab podcast upfront",
    "rain summit", "podcast advertising summit"
]

# Organizations to exclude from ORG NER detection (false positives)
EXCLUDED_ORGS = {
    # Too generic/common
    "the", "a", "an", "this", "that", "it", "one", "two", "three",
    "rss", "api", "seo", "url", "html", "css", "json", "xml",
    "http", "https", "www", "ios", "macos", "linux", "windows",
    # Common false positives
    "ok", "hey", "hi", "yes", "no", "oh", "yeah", "well",
    "android", "chrome", "safari", "firefox",
    # Already tracked elsewhere
    "spotify", "apple", "youtube", "amazon", "google", "facebook",
    "tiktok", "netflix", "meta", "twitter", "instagram",
    # Show hosts and related
    "pod news", "podnews", "pod news weekly review",
    "the pod news weekly review", "james cridland", "sam sethi",
    "samsethi", "podnews daily", "the pod news daily", "pod news daily",
    # Too short or generic
    "uk", "us", "eu", "ai", "acast",
}

# ORG name consolidation - maps variations to canonical names
ORG_CONSOLIDATION = {
    "pod news": "Podnews",
    "pod news weekly review": "Podnews Weekly",
    "the pod news weekly review": "Podnews Weekly",
    "pod news daily": "Podnews Daily",
    "iab": "IAB",
    "interactive advertising bureau": "IAB",
    "npr": "NPR",
    "national public radio": "NPR",
    "bbc": "BBC",
    "prx": "PRX",
    "siriusxm": "SiriusXM",
    "sirius xm": "SiriusXM",
    "iheart": "iHeart",
    "iheartmedia": "iHeart",
    "iheartradio": "iHeart",
    "the ringer": "The Ringer",
    "the daily wire": "The Daily Wire",
    "daily wire": "The Daily Wire",
    "new york times": "New York Times",
    "washington post": "Washington Post",
    "edison research": "Edison Research",
    "podcast movement": "Podcast Movement",
    "true fans": "True Fans",
}

def clean_org_name(name):
    """Clean and validate a detected organization name."""
    name = name.strip()

    # Skip if too short
    if len(name) < 3:
        return None

    # Skip if in excluded list
    if name.lower() in EXCLUDED_ORGS:
        return None

    # Skip if all lowercase single word (usually not an org)
    if name.islower() and ' ' not in name and len(name) < 6:
        return None

    # Skip if contains numbers only
    if name.replace(' ', '').isdigit():
        return None

    # Skip possessive forms
    if name.endswith("'s") or name.endswith("'S"):
        name = name[:-2]

    # Apply consolidation
    lookup_key = name.lower()
    if lookup_key in ORG_CONSOLIDATION:
        return ORG_CONSOLIDATION[lookup_key]

    # Title case for consistency
    return name.title() if name.islower() else name

# Names to exclude from person detection (false positives, hosts, common words)
EXCLUDED_NAMES = {
    # Hosts (filtered from charts but kept in data) - including common misspellings
    "james cridland", "sam sethi", "sam sethy", "james", "sam",
    "buzz sprout", "stuartmorgan",
    # Common false positives from NER
    "ok", "hey", "hi", "yes", "no", "oh", "yeah", "well", "thanks",
    "thank you", "bye", "hello", "sorry", "please", "right",
    # Brand/company names that get detected as people
    "spotify", "apple", "youtube", "amazon", "google", "facebook",
    "instagram", "tiktok", "netflix", "disney", "meta", "libsyn",
    "riverside", "buzzsprout", "acast", "podbean", "transistor",
    "captivate", "megaphone", "simplecast", "spreaker", "blubrry",
    "podverse", "fountain", "overcast", "castro", "deezer", "podimo",
    "patreon", "substack", "wondery", "audible", "stitcher", "pandora",
    "podchaser", "goodpods", "castbox", "rephonic", "chartable", "podsights",
    "triton", "omny", "omnystudio", "art19", "audioboom", "fireside",
    "pinecast", "castos", "podhome", "redcircle", "anchor", "rss.com",
    # Single common words
    "the", "a", "an", "i", "you", "we", "they", "it",
    # Days/months sometimes detected
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
    # Other common false positives
    "podnews", "podcast", "podcasting", "podcaster", "episode", "episodes",
    "weekly", "daily", "news", "audio", "video", "rss", "feed",
    "godcaster", "headliner", "descript", "squadcast", "zencastr",
    # Social networks and other services
    "mastodon", "bluesky", "linkedin", "twitter", "threads", "twitch",
    # More brand/company names
    "soundstack", "podmatch", "podpage", "buzzcast", "pocket casts", "pocket cast",
    "godaddy", "napster", "himalaya", "stingray", "audacia", "goalhanger",
    "goldhanger", "libsin", "stripe", "chrome", "bitcoin", "odyssey",
    # Common false positives (not people)
    "hooray", "hurrah", "blueberry", "jingle", "luddites", "gen z",
    "lateral", "strike", "darwin", "yorkshire", "manchester",
    # More brands and non-people
    "radiotopia", "rodecaster", "audiochuck", "mastercard", "wetransfer",
    "cybertruck", "wondercraft", "wondercraftai", "crosswires", "broadcaster",
    "advertising", "transcriber", "unbelievable", "neomorphism", "whereabouts",
    "listennotescom", "coca-colas",
    # Common first names that appear alone
    "daniel", "michael", "david", "john", "robert", "james", "william",
    "chris", "matt", "mike", "steve", "tom", "mark", "paul", "kevin",
    "brian", "ryan", "jason", "jeff", "scott", "eric", "andrew", "adam",
    "sarah", "jennifer", "emily", "jessica", "ashley", "amanda", "emma",
    "russell", "sheila", "thomas", "jackson", "corbett", "alberto",
    "claire", "hamilton", "steven", "stephanie", "janine", "stephen",
    "donald", "webster", "gordon", "bloomer", "mcdermott",
    # Tech terms and protocols
    "activity pub", "activitypub", "albi api", "albi go",
    # Places that get detected as people
    "akron ohio", "albert hall", "ohio", "liechtenstein", "america shire",
    # Concatenated/malformed names
    "brendancarr", "jimmykimmell", "adam adam", "alex hello",
    "alberto ben greg", "adoliticius", "danielette",
    # Malformed multi-word entries
    "annie tech stuff", "apple app store", "apple james happy days",
    "blue sky twitter", "booster gram shade", "booster grand ball",
    "booster ground ball", "cameron mole much", "chris morales breakfast show",
    "comedy central before", "eel pie island", "james and sam",
    "james joe rogan", "jason lewis patreon", "mole much", "hinderberg",
    "jimmy buffett theory", "john spurlock's livewire", "laurie conklink great",
    "lila crafty walker", "mastodon joseph cox old", "matt cundall very",
    "jim james rocky", "lp lizzie pollock",
    # Slogans/phrases
    "always be watching",
    # Non-people that start with common first names
    "apple store", "apple pay", "apple maps", "apple audiobooks",
    "audio xe", "audio hijack", "audio pixel", "audio xi",
    "buzz sprouts", "buzz prouts", "buzz brats",
    "captivate studio", "captivate blueberry",
    "flight studio", "flight story", "flight path",
    "fountain dunn", "fountain bruce", "fountain sam",
    "good pods", "good tape", "good lord", "good hang",
    "creator partnerships", "creator lab",
    "kill tony", "kill list",
}

# Name consolidation mapping - maps variations to canonical names
NAME_CONSOLIDATION = {
    # Todd Cochrane variations
    "todd cochran": "Todd Cochrane",
    "todd cochrane": "Todd Cochrane",
    # Adam Curry variations
    "adam currie": "Adam Curry",
    "adam curry": "Adam Curry",
    # Alban Brooke variations
    "alban brook": "Alban Brooke",
    "alban brooke": "Alban Brooke",
    "albin brook": "Alban Brooke",
    "albin brooke": "Alban Brooke",
    # Ashley Carman variations
    "ashley carmen": "Ashley Carman",
    "ashley carman": "Ashley Carman",
    # Kendall Breitman variations
    "kendall brietman": "Kendall Breitman",
    "kendall breitman": "Kendall Breitman",
    "kendall brightman": "Kendall Breitman",
    # Megan Lazovick variations
    "megan lazovick": "Megan Lazovick",
    "megan lazarevic": "Megan Lazovick",
    "megan lazovic": "Megan Lazovick",
    # Claire Waite Brown variations
    "claire waite-brown": "Claire Waite Brown",
    "claire wake brown": "Claire Waite Brown",
    "claire wade brown": "Claire Waite Brown",
    "claire wheat-brown": "Claire Waite Brown",
    # Russell Harrower variations
    "russell harrower": "Russell Harrower",
    "russell harrow": "Russell Harrower",
    "russell harraway": "Russell Harrower",
    "russell harrowworth": "Russell Harrower",
    "russell harrowwer": "Russell Harrower",
    "russell harrowett": "Russell Harrower",
    # Cameron Moll variations
    "cameron moll": "Cameron Moll",
    "cameron mull": "Cameron Moll",
    "cameron mould": "Cameron Moll",
    "cameron mole": "Cameron Moll",
    # Liam Heffernan variations
    "liam heffernan": "Liam Heffernan",
    "liam hefner": "Liam Heffernan",
    "liam hefferman": "Liam Heffernan",
    # Sheila Dee variations
    "sheila d.": "Sheila Dee",
    "sheila dee": "Sheila Dee",
    "sheila d": "Sheila Dee",
    "sheila t.": "Sheila Dee",
    # Norma Jean Belenky variations
    "norma jean belenky": "Norma Jean Belenky",
    "norma jean belenke": "Norma Jean Belenky",
    "norma jean-balenke": "Norma Jean Belenky",
    # Rachel Corbett variations
    "rachel corbett": "Rachel Corbett",
    "rachel colbert": "Rachel Corbett",
    # Gautam Raj Anand variations
    "gautam raj": "Gautam Raj Anand",
    "gautam rajanand": "Gautam Raj Anand",
    # Barry Luijbregts variations
    "barry luijbregts": "Barry Luijbregts",
    "barry lubrex": "Barry Luijbregts",
    # Marco Arment variations
    "marco arment": "Marco Arment",
    "marco armin": "Marco Arment",
    # Orson Welles variations
    "orson welles": "Orson Welles",
    "orson welles'": "Orson Welles",
    "orson wells": "Orson Welles",
    # Benjamin Bellamy variations
    "benjamin bellamy": "Benjamin Bellamy",
    "benjamin benhamy": "Benjamin Bellamy",
    # Will Malnati variations
    "will malnati": "Will Malnati",
    "will minati": "Will Malnati",
    # Andrea Koscaj variations
    "andrea koskaj": "Andrea Koscaj",
    "andrea koskay": "Andrea Koscaj",
    # Giles Gear variations (likely Giles Geare)
    "giles gear": "Giles Gear",
    "giles gere": "Giles Gear",
    # Jimmy Kimmel variations
    "jimmy kimmel": "Jimmy Kimmel",
    "jimmy kibble": "Jimmy Kimmel",
    # Larry Rosin variations
    "larry rosen": "Larry Rosin",
    "larry rosin": "Larry Rosin",
    # Amy Poehler variations
    "amy poehler": "Amy Poehler",
    "amy polar": "Amy Poehler",
    # Elena variations
    "elena tsakakis": "Elena Tsakakis",
    "elena tsikikis": "Elena Tsakakis",
    # Emily Villate variations
    "emily villate": "Emily Villate",
    "emily villat": "Emily Villate",
    # Greg Glenday variations
    "greg glenday": "Greg Glenday",
    "greg glendale": "Greg Glenday",
    # Pierre Bouvard variations
    "pierre bovard": "Pierre Bouvard",
    "pierre bouvard": "Pierre Bouvard",
}

# Regex to match speaker labels at the start of text (e.g., "John Spurlock:", "Sam Sethi:")
SPEAKER_LABEL_PATTERN = re.compile(r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*:\s*')

def strip_speaker_labels(text):
    """Remove speaker labels from the start of transcript text.

    Speaker labels appear as "Name:" or "First Last:" at the beginning of lines
    in transcripts to indicate who is speaking. These should not count as mentions.
    """
    # Handle multiple lines - speaker labels can appear at start of any line
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        # Remove speaker label from start of line
        cleaned = SPEAKER_LABEL_PATTERN.sub('', line)
        cleaned_lines.append(cleaned)
    return '\n'.join(cleaned_lines)

def clean_person_name(name):
    """Clean and validate a detected person name."""
    # Strip whitespace and normalize
    name = name.strip()

    # Skip if too short (likely not a real name)
    if len(name) < 3:
        return None

    # Skip if in excluded list
    if name.lower() in EXCLUDED_NAMES:
        return None

    # Skip if all lowercase (usually not a name)
    if name.islower():
        return None

    # Skip if contains numbers
    if any(c.isdigit() for c in name):
        return None

    # Skip if contains special characters (except hyphen, apostrophe, period)
    allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ '-.")
    if not all(c in allowed_chars for c in name):
        return None

    # Skip names starting with "A " or "The " (article prefix)
    lower_name = name.lower()
    if lower_name.startswith(('a ', 'the ')):
        return None

    # Skip possessive forms ending with 'S or 's
    if name.endswith("'S") or name.endswith("'s"):
        return None

    # Skip if contains greeting words
    if ' hello' in lower_name or 'hello ' in lower_name:
        return None

    # Single word names need to be longer and look like actual names
    words = name.split()
    if len(words) == 1:
        # Single words under 10 chars are usually not standalone names
        # (Most single-name celebrities have longer names or we'd add them explicitly)
        if len(name) < 10:
            return None

    # Skip if duplicate consecutive words (e.g., "Adam Adam")
    if len(words) >= 2:
        for i in range(len(words) - 1):
            if words[i].lower() == words[i + 1].lower():
                return None

    # Skip if it looks like a company suffix
    if lower_name.endswith(('cast', 'pod', 'fm', 'audio', 'media', 'tech', 'app', 'ly')):
        return None

    # Skip if it looks like a place (contains state/city indicators)
    if any(place in lower_name for place in [' ohio', ' york', ' london', ' california']):
        return None

    # Skip if contains platform/brand names or other non-person words
    bad_words = ['youtube', 'british', 'podmatch', 'spotify', 'podcast', 'american',
                 'australia', 'canadian', 'german', 'french', 'irish', 'spanish',
                 'patreon', 'twitter', 'app store', 'breakfast show', 'tech stuff',
                 'happy days', 'blue sky', 'booster gram', 'booster grand', 'booster ground',
                 'comedy central', 'island', ' show', 'and sam', ' before', ' after',
                 'central', 'heard ', 'mastodon', ' great', ' very', ' old', ' theory',
                 'livewire', ' crafty', ' rocky', ' lp ']
    if any(word in lower_name for word in bad_words):
        return None

    # Skip if more than 4 words (likely not a real name)
    if len(words) > 4:
        return None

    # Normalize to title case
    normalized = name.title()

    # Apply name consolidation (merge spelling variations)
    lookup_key = normalized.lower()
    if lookup_key in NAME_CONSOLIDATION:
        return NAME_CONSOLIDATION[lookup_key]

    return normalized

PREDICTION_INDICATORS = [
    "predict", "prediction", "forecast", "expect", "will be",
    "going to", "by 2025", "by 2026", "next year", "future",
    "upcoming", "trend", "trending"
]

CONTROVERSY_TERMS = [
    "controversy", "controversial", "backlash", "criticism",
    "debate", "disagree", "wrong", "problem", "issue", "concern",
    "fail", "failed", "failure", "lawsuit", "legal", "banned"
]


# ============================================================================
# SRT PARSING
# ============================================================================

def parse_srt(filepath):
    """Parse SRT file and return list of segments with timestamps and text."""
    segments = []

    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()

    # Split into blocks (separated by blank lines)
    blocks = re.split(r'\n\s*\n', content.strip())

    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            # Line 1: sequence number
            # Line 2: timestamp (00:00:00,000 --> 00:00:02,500)
            # Line 3+: text
            timestamp_match = re.match(
                r'(\d{2}:\d{2}:\d{2})[,.](\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2})[,.](\d{3})',
                lines[1]
            )
            if timestamp_match:
                start_time = timestamp_match.group(1)
                text = ' '.join(lines[2:]).strip()
                if text:
                    segments.append({
                        'timestamp': start_time,
                        'text': text
                    })

    return segments


def parse_episode_info(filename):
    """Extract date and title from filename."""
    # Format: 2025-01-03_Title_Here.srt
    match = re.match(r'(\d{4}-\d{2}-\d{2})_(.+)\.srt', filename)
    if match:
        date_str = match.group(1)
        title = match.group(2).replace('_', ' ')
        return {
            'date': date_str,
            'title': title,
            'filename': filename,
            'url': None  # Will be populated from RSS if available
        }
    return None


def fetch_episode_urls():
    """Fetch episode URLs, person tags, and chapters URL from RSS feed."""
    import requests
    import xml.etree.ElementTree as ET

    # Namespace for podcast:person tags
    ns = {'podcast': 'https://podcastindex.org/namespace/1.0'}

    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
        response = requests.get("https://rss.buzzsprout.com/1538779.rss", headers=headers)
        root = ET.fromstring(response.content)

        episode_data = {}
        for item in root.findall('.//item'):
            title_elem = item.find('title')
            guid_elem = item.find('guid')

            if title_elem is not None and guid_elem is not None:
                # Extract episode ID from guid (e.g., "Buzzsprout-18265376")
                guid = guid_elem.text
                if guid and 'Buzzsprout-' in guid:
                    episode_id = guid.replace('Buzzsprout-', '')
                    url = f"https://www.buzzsprout.com/1538779/{episode_id}"

                    # Extract podcast:person tags for this episode
                    persons = []
                    for person in item.findall('podcast:person', ns):
                        person_data = {
                            'name': person.text.strip() if person.text else '',
                            'role': person.get('role', ''),
                            'img': person.get('img', ''),
                            'href': person.get('href', '')
                        }
                        # Only include if we have a name
                        if person_data['name']:
                            persons.append(person_data)

                    # Extract podcast:chapters URL
                    chapters_url = None
                    chapters_elem = item.find('podcast:chapters', ns)
                    if chapters_elem is not None:
                        chapters_url = chapters_elem.get('url', '')

                    # Store by lowercase title for matching
                    episode_data[title_elem.text.lower().strip()] = {
                        'url': url,
                        'persons': persons,
                        'chapters_url': chapters_url
                    }

        return episode_data
    except Exception as e:
        print(f"Warning: Could not fetch episode data: {e}")
        return {}


# ============================================================================
# TEXT ANALYSIS FUNCTIONS
# ============================================================================

def find_mentions(text, terms, case_sensitive=False):
    """Find all mentions of terms in text, return matches with context."""
    mentions = []
    search_text = text if case_sensitive else text.lower()

    for term in terms:
        search_term = term if case_sensitive else term.lower()
        if search_term in search_text:
            mentions.append(term)

    return mentions


def extract_money_figures(text):
    """Extract monetary figures from text."""
    # Pattern to find money amounts like "$100 million", "2.5 billion", etc.
    money_pattern = r'\$?[\d.,]+\s*(?:million|billion|m\b|b\b|thousand|k\b)'
    return re.findall(money_pattern, text.lower())


def extract_quotes(text, min_words=10):
    """Extract potential notable quotes (sentences with strong statements)."""
    quote_indicators = [
        "I think", "I believe", "we need to", "the future",
        "most important", "biggest", "game changer", "revolutionary",
        "this is why", "the problem is", "the solution is"
    ]

    sentences = re.split(r'[.!?]+', text)
    quotes = []

    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence.split()) >= min_words:
            for indicator in quote_indicators:
                if indicator.lower() in sentence.lower():
                    quotes.append(sentence)
                    break

    return quotes


def categorize_segment(text):
    """Determine primary categories for a text segment."""
    categories = []
    text_lower = text.lower()

    if any(term in text_lower for term in PODCASTING_2_0_TERMS):
        categories.append("podcasting_2_0")
    if any(term in text_lower for term in MONEY_INVESTMENT_TERMS):
        categories.append("money_investment")
    if any(term in text_lower for term in VIDEO_TERMS):
        categories.append("video")
    if any(term in text_lower for term in RADIO_AUDIO_TERMS):
        categories.append("radio_audio")
    if any(term in text_lower for term in CONTROVERSY_TERMS):
        categories.append("controversy")
    if any(term in text_lower for term in PREDICTION_INDICATORS):
        categories.append("predictions")

    return categories


# ============================================================================
# MAIN ANALYSIS ENGINE
# ============================================================================

class TranscriptAnalyzer:
    def __init__(self, transcripts_dir):
        self.transcripts_dir = Path(transcripts_dir)
        self.episodes = []
        self.all_text = ""

        # Aggregated results
        self.brand_mentions = Counter()
        self.people_mentions = Counter()
        self.hosting_mentions = Counter()
        self.app_mentions = Counter()
        self.topic_mentions = defaultdict(Counter)
        self.money_mentions = []
        self.p2_mentions = []
        self.video_mentions = []
        self.radio_audio_mentions = []
        self.predictions = []
        self.controversies = []
        self.notable_quotes = []
        self.region_mentions = Counter()

        # New industry tracking (hybrid NER + curated lists)
        self.org_mentions = Counter()  # From NER ORG detection
        self.industry_org_mentions = Counter()  # Curated industry orgs
        self.network_show_mentions = Counter()  # Networks and shows
        self.technology_mentions = Counter()  # Tech standards
        self.event_mentions = Counter()  # Industry events

        # Detailed citations with timestamps for drill-down
        self.brand_citations = defaultdict(list)
        self.people_citations = defaultdict(list)
        self.hosting_citations = defaultdict(list)
        self.app_citations = defaultdict(list)
        self.region_citations = defaultdict(list)
        self.topic_term_citations = defaultdict(lambda: defaultdict(list))  # topic -> term -> citations

        # New category citations
        self.org_citations = defaultdict(list)
        self.industry_org_citations = defaultdict(list)
        self.network_show_citations = defaultdict(list)
        self.technology_citations = defaultdict(list)
        self.event_citations = defaultdict(list)

        # Detailed findings with timestamps
        self.detailed_findings = []

    def load_episodes(self):
        """Load all transcript files."""
        srt_files = sorted(self.transcripts_dir.glob("*.srt"))

        # Fetch episode URLs and person data from RSS
        print("Fetching episode URLs and person tags from RSS feed...")
        episode_data = fetch_episode_urls()

        for srt_file in srt_files:
            episode_info = parse_episode_info(srt_file.name)
            if episode_info:
                segments = parse_srt(srt_file)
                episode_info['segments'] = segments
                episode_info['full_text'] = ' '.join(s['text'] for s in segments)

                # Match episode data by title
                title_lower = episode_info['title'].lower().strip()
                # Normalize for matching: remove punctuation and extra spaces
                import re
                title_normalized = re.sub(r'[^\w\s]', '', title_lower)
                title_words = set(title_normalized.split())

                best_match_data = None
                best_match_score = 0

                for rss_title, data in episode_data.items():
                    rss_normalized = re.sub(r'[^\w\s]', '', rss_title)
                    rss_words = set(rss_normalized.split())

                    # Calculate word overlap score
                    if title_words and rss_words:
                        overlap = len(title_words & rss_words)
                        score = overlap / max(len(title_words), len(rss_words))

                        if score > best_match_score and score > 0.5:
                            best_match_score = score
                            best_match_data = data

                if best_match_data:
                    episode_info['url'] = best_match_data['url']
                    episode_info['persons'] = best_match_data['persons']
                    episode_info['chapters_url'] = best_match_data.get('chapters_url')
                else:
                    episode_info['persons'] = []
                    episode_info['chapters_url'] = None

                self.episodes.append(episode_info)
                self.all_text += " " + episode_info['full_text']

        print(f"Loaded {len(self.episodes)} episodes")

    def analyze_episode(self, episode):
        """Analyze a single episode for all metrics."""
        findings = {
            'episode': episode['filename'],
            'date': episode['date'],
            'title': episode['title'],
            'mentions': []
        }

        for segment in episode['segments']:
            text = segment['text']
            timestamp = segment['timestamp']
            text_lower = text.lower()

            # Citation template
            def make_citation(context_text):
                return {
                    'episode': episode['filename'],
                    'title': episode['title'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'context': context_text[:200]
                }

            # Check for brand mentions
            for brand in PLATFORM_BRANDS:
                if brand.lower() in text_lower:
                    self.brand_mentions[brand] += 1
                    self.brand_citations[brand].append(make_citation(text))
                    findings['mentions'].append({
                        'type': 'brand',
                        'entity': brand,
                        'timestamp': timestamp,
                        'context': text[:200]
                    })

            # Check for hosting company mentions
            for host in HOSTING_COMPANIES:
                if host.lower() in text_lower:
                    self.hosting_mentions[host] += 1
                    self.hosting_citations[host].append(make_citation(text))

            # Check for podcast app mentions
            for app in PODCAST_APPS:
                if app.lower() in text_lower:
                    # Use consolidated name if available
                    canonical_name = APP_CONSOLIDATION.get(app.lower(), app.title())
                    self.app_mentions[canonical_name] += 1
                    self.app_citations[canonical_name].append(make_citation(text))

            # Check for people and org mentions using NER
            # Strip speaker labels (e.g., "John Spurlock:") before NER to avoid false positives
            text_for_ner = strip_speaker_labels(text)
            doc = nlp(text_for_ner)
            for ent in doc.ents:
                if ent.label_ == "PERSON":
                    person_name = clean_person_name(ent.text)
                    if person_name:
                        self.people_mentions[person_name] += 1
                        self.people_citations[person_name].append(make_citation(text))
                        findings['mentions'].append({
                            'type': 'person',
                            'entity': person_name,
                            'timestamp': timestamp,
                            'context': text[:200]
                        })
                elif ent.label_ == "ORG":
                    org_name = clean_org_name(ent.text)
                    if org_name:
                        self.org_mentions[org_name] += 1
                        self.org_citations[org_name].append(make_citation(text))

            # Check for industry organizations (curated list)
            for org in INDUSTRY_ORGANIZATIONS:
                if org.lower() in text_lower:
                    canonical = ORG_CONSOLIDATION.get(org.lower(), org.title())
                    self.industry_org_mentions[canonical] += 1
                    self.industry_org_citations[canonical].append(make_citation(text))

            # Check for podcast networks and shows (curated list)
            for network in PODCAST_NETWORKS_SHOWS:
                if network.lower() in text_lower:
                    canonical = ORG_CONSOLIDATION.get(network.lower(), network.title())
                    self.network_show_mentions[canonical] += 1
                    self.network_show_citations[canonical].append(make_citation(text))

            # Check for technologies and standards (curated list)
            for tech in TECHNOLOGIES_STANDARDS:
                if tech.lower() in text_lower:
                    self.technology_mentions[tech] += 1
                    self.technology_citations[tech].append(make_citation(text))

            # Check for industry events (curated list)
            for event in INDUSTRY_EVENTS:
                if event.lower() in text_lower:
                    canonical = ORG_CONSOLIDATION.get(event.lower(), event.title())
                    self.event_mentions[canonical] += 1
                    self.event_citations[canonical].append(make_citation(text))

            # Check for Podcasting 2.0 discussions
            p2_found = find_mentions(text, PODCASTING_2_0_TERMS)
            if p2_found:
                self.topic_mentions['podcasting_2_0'].update(p2_found)
                for term in p2_found:
                    self.topic_term_citations['podcasting_2_0'][term].append(make_citation(text))
                self.p2_mentions.append({
                    'episode': episode['filename'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'terms': p2_found,
                    'context': text[:300]
                })

            # Check for money/investment discussions
            money_found = find_mentions(text, MONEY_INVESTMENT_TERMS)
            if money_found:
                self.topic_mentions['money_investment'].update(money_found)
                for term in money_found:
                    self.topic_term_citations['money_and_investment'][term].append(make_citation(text))
                figures = extract_money_figures(text)
                self.money_mentions.append({
                    'episode': episode['filename'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'terms': money_found,
                    'figures': figures,
                    'context': text[:300]
                })

            # Check for video discussions
            video_found = find_mentions(text, VIDEO_TERMS)
            if video_found:
                self.topic_mentions['video'].update(video_found)
                for term in video_found:
                    self.topic_term_citations['video_podcasting'][term].append(make_citation(text))
                self.video_mentions.append({
                    'episode': episode['filename'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'terms': video_found,
                    'context': text[:300]
                })

            # Check for Radio & Audio discussions
            radio_audio_found = find_mentions(text, RADIO_AUDIO_TERMS)
            if radio_audio_found:
                self.topic_mentions['radio_audio'].update(radio_audio_found)
                for term in radio_audio_found:
                    self.topic_term_citations['radio_audio'][term].append(make_citation(text))
                self.radio_audio_mentions.append({
                    'episode': episode['filename'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'terms': radio_audio_found,
                    'context': text[:300]
                })

            # Check for predictions
            pred_found = find_mentions(text, PREDICTION_INDICATORS)
            if pred_found:
                self.predictions.append({
                    'episode': episode['filename'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'context': text[:400]
                })

            # Check for controversies
            controversy_found = find_mentions(text, CONTROVERSY_TERMS)
            if controversy_found:
                self.controversies.append({
                    'episode': episode['filename'],
                    'date': episode['date'],
                    'timestamp': timestamp,
                    'terms': controversy_found,
                    'context': text[:300]
                })

            # Check for region mentions
            for region in REGIONS_COUNTRIES:
                if region.lower() in text_lower:
                    self.region_mentions[region.title()] += 1
                    self.region_citations[region.title()].append(make_citation(text))

        # Extract notable quotes from full episode text
        quotes = extract_quotes(episode['full_text'])
        for quote in quotes[:5]:  # Limit per episode
            self.notable_quotes.append({
                'episode': episode['filename'],
                'date': episode['date'],
                'quote': quote[:500]
            })

        self.detailed_findings.append(findings)

    def analyze_all(self):
        """Run analysis on all episodes."""
        print("Analyzing episodes...")
        for i, episode in enumerate(self.episodes):
            self.analyze_episode(episode)
            if (i + 1) % 10 == 0:
                print(f"  Processed {i + 1}/{len(self.episodes)} episodes")
        print("Analysis complete!")

    def compute_trends(self):
        """Compute trends over time (monthly aggregation) - actual mention counts."""
        monthly_topics = defaultdict(lambda: defaultdict(int))

        for episode in self.episodes:
            month = episode['date'][:7]  # YYYY-MM
            text_lower = episode['full_text'].lower()

            # Count actual occurrences of each term, not just presence
            for term in PODCASTING_2_0_TERMS:
                monthly_topics[month]['podcasting_2_0'] += text_lower.count(term.lower())
            for term in VIDEO_TERMS:
                monthly_topics[month]['video'] += text_lower.count(term.lower())
            for term in RADIO_AUDIO_TERMS:
                monthly_topics[month]['radio_audio'] += text_lower.count(term.lower())
            for term in MONEY_INVESTMENT_TERMS:
                monthly_topics[month]['money'] += text_lower.count(term.lower())

        return dict(monthly_topics)

    def compute_weekly_entity_trends(self):
        """Compute weekly trends for top entities (brands, hosting, apps, people)."""
        from datetime import datetime as dt

        # Get top entities from each category
        top_brands = [name for name, _ in self.brand_mentions.most_common(15)]
        top_hosting = [name for name, _ in self.hosting_mentions.most_common(15)]
        top_apps = [name for name, _ in self.app_mentions.most_common(15)]
        top_people = [name for name, _ in self.people_mentions.most_common(15)]

        # Initialize weekly tracking
        weekly_brands = defaultdict(lambda: defaultdict(int))
        weekly_hosting = defaultdict(lambda: defaultdict(int))
        weekly_apps = defaultdict(lambda: defaultdict(int))
        weekly_people = defaultdict(lambda: defaultdict(int))

        for episode in self.episodes:
            # Get ISO week (YYYY-WXX format)
            ep_date = dt.strptime(episode['date'], '%Y-%m-%d')
            week = ep_date.strftime('%Y-W%W')
            text_lower = episode['full_text'].lower()

            # Count brand mentions
            for brand in top_brands:
                if brand.lower() in text_lower:
                    weekly_brands[week][brand] += text_lower.count(brand.lower())

            # Count hosting mentions
            for host in top_hosting:
                if host.lower() in text_lower:
                    weekly_hosting[week][host] += text_lower.count(host.lower())

            # Count app mentions
            for app in top_apps:
                if app.lower() in text_lower:
                    weekly_apps[week][app] += text_lower.count(app.lower())

            # Count people mentions (use name consolidation)
            for person in top_people:
                person_lower = person.lower()
                if person_lower in text_lower:
                    weekly_people[week][person] += text_lower.count(person_lower)

        return {
            'brands': dict(weekly_brands),
            'hosting': dict(weekly_hosting),
            'apps': dict(weekly_apps),
            'people': dict(weekly_people),
            'top_entities': {
                'brands': top_brands,
                'hosting': top_hosting,
                'apps': top_apps,
                'people': top_people
            }
        }

    def generate_report(self):
        """Generate the final JSON report."""
        trends = self.compute_trends()
        weekly_entity_trends = self.compute_weekly_entity_trends()

        # Deduplicate and limit mentions for cleaner output
        def dedupe_mentions(mentions, limit=100):
            seen = set()
            deduped = []
            for m in mentions:
                key = (m['episode'], m['timestamp'])
                if key not in seen:
                    seen.add(key)
                    deduped.append(m)
            return deduped[:limit]

        report = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_episodes": len(self.episodes),
                "date_range": {
                    "start": self.episodes[0]['date'] if self.episodes else None,
                    "end": self.episodes[-1]['date'] if self.episodes else None
                },
                "description": "Podnews Weekly 2025 Research Report - Analysis of podcast industry trends, discussions, and key topics"
            },

            "summary": {
                "total_brand_mentions": sum(self.brand_mentions.values()),
                "total_people_mentions": sum(self.people_mentions.values()),
                "unique_people_detected": len(self.people_mentions),
                "total_p2_discussions": len(self.p2_mentions),
                "total_money_discussions": len(self.money_mentions),
                "total_video_discussions": len(self.video_mentions),
                "total_radio_audio_discussions": len(self.radio_audio_mentions),
                "total_predictions": len(self.predictions),
                "total_controversies": len(self.controversies)
            },

            "top_brands": [
                {"name": name, "mentions": count}
                for name, count in self.brand_mentions.most_common(30)
            ],

            "top_hosting_companies": [
                {"name": name, "mentions": count}
                for name, count in self.hosting_mentions.most_common()
            ],

            "top_podcast_apps": [
                {"name": name, "mentions": count}
                for name, count in self.app_mentions.most_common()
            ],

            # New industry categories
            "top_organizations_ner": [
                {"name": name, "mentions": count}
                for name, count in self.org_mentions.most_common(30)
            ],

            "industry_organizations": [
                {"name": name, "mentions": count}
                for name, count in self.industry_org_mentions.most_common(20)
            ],

            "networks_and_shows": [
                {"name": name, "mentions": count}
                for name, count in self.network_show_mentions.most_common(25)
            ],

            "technologies_standards": [
                {"name": name, "mentions": count}
                for name, count in self.technology_mentions.most_common(25)
            ],

            "industry_events": [
                {"name": name, "mentions": count}
                for name, count in self.event_mentions.most_common(15)
            ],

            "top_people": [
                {"name": name, "mentions": count}
                for name, count in self.people_mentions.most_common(50)
            ],

            # All detected people (for reference/transparency)
            "all_people": [
                {"name": name, "mentions": count}
                for name, count in self.people_mentions.most_common()
            ],

            # Citations for drill-down (all citations stored)
            "citations": {
                "brands": {
                    name: self.brand_citations[name]
                    for name, _ in self.brand_mentions.most_common(30)
                },
                "hosting": {
                    name: self.hosting_citations[name]
                    for name, _ in self.hosting_mentions.most_common()
                },
                "apps": {
                    name: self.app_citations[name]
                    for name, _ in self.app_mentions.most_common()
                },
                "people": {
                    name: self.people_citations[name]
                    for name, _ in self.people_mentions.most_common(50)
                },
                "regions": {
                    name: self.region_citations[name]
                    for name, _ in self.region_mentions.most_common(20)
                },
                "organizations": {
                    name: self.org_citations[name]
                    for name, _ in self.org_mentions.most_common(30)
                },
                "industry_orgs": {
                    name: self.industry_org_citations[name]
                    for name, _ in self.industry_org_mentions.most_common(20)
                },
                "networks_shows": {
                    name: self.network_show_citations[name]
                    for name, _ in self.network_show_mentions.most_common(25)
                },
                "technologies": {
                    name: self.technology_citations[name]
                    for name, _ in self.technology_mentions.most_common(25)
                },
                "events": {
                    name: self.event_citations[name]
                    for name, _ in self.event_mentions.most_common(15)
                },
                "topics": {
                    topic: {
                        term: citations
                        for term, citations in self.topic_term_citations[topic].items()
                    }
                    for topic in ['podcasting_2_0', 'money_and_investment', 'video_podcasting', 'radio_audio']
                }
            },

            "top_regions": [
                {"name": name, "mentions": count}
                for name, count in self.region_mentions.most_common(20)
            ],

            "topic_analysis": {
                "podcasting_2_0": {
                    "term_frequency": dict(self.topic_mentions['podcasting_2_0'].most_common(20)),
                    "discussions": dedupe_mentions(self.p2_mentions, 50)
                },
                "money_and_investment": {
                    "term_frequency": dict(self.topic_mentions['money_investment'].most_common(20)),
                    "discussions": dedupe_mentions(self.money_mentions, 50)
                },
                "video_podcasting": {
                    "term_frequency": dict(self.topic_mentions['video'].most_common(20)),
                    "discussions": dedupe_mentions(self.video_mentions, 50)
                },
                "radio_audio": {
                    "term_frequency": dict(self.topic_mentions['radio_audio'].most_common(20)),
                    "discussions": dedupe_mentions(self.radio_audio_mentions, 50)
                }
            },

            "predictions_made": dedupe_mentions(self.predictions, 50),

            "controversies_debates": dedupe_mentions(self.controversies, 30),

            "notable_quotes": self.notable_quotes[:50],

            "monthly_trends": trends,

            "weekly_entity_trends": weekly_entity_trends,

            "episodes": [
                {
                    "filename": ep['filename'],
                    "date": ep['date'],
                    "title": ep['title'],
                    "url": ep.get('url'),
                    "persons": ep.get('persons', []),
                    "chapters_url": ep.get('chapters_url')
                }
                for ep in self.episodes
            ],

            # Transcript segments for search functionality
            "transcripts": [
                {
                    "episode": ep['filename'],
                    "date": ep['date'],
                    "title": ep['title'],
                    "url": ep.get('url'),
                    "segments": [
                        {
                            "timestamp": seg['timestamp'],
                            "text": seg['text']
                        }
                        for seg in ep['segments']
                    ]
                }
                for ep in self.episodes
            ]
        }

        return report

    def save_report(self, output_file):
        """Save report to JSON files (split for performance)."""
        report = self.generate_report()

        # Split into summary (fast load) and search data (lazy load)
        # Extract heavy data for separate file
        citations = report.pop('citations', {})
        transcripts = report.pop('transcripts', [])

        # Save main summary file (small, loads instantly)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        # Save search data separately (large, lazy loaded)
        search_file = output_file.replace('.json', '_search.json')
        search_data = {
            'citations': citations,
            'transcripts': transcripts
        }
        with open(search_file, 'w', encoding='utf-8') as f:
            json.dump(search_data, f, indent=2, ensure_ascii=False)

        # Calculate file sizes
        import os
        summary_size = os.path.getsize(output_file) / 1024 / 1024
        search_size = os.path.getsize(search_file) / 1024 / 1024

        print(f"\nReport saved:")
        print(f"  Summary: {output_file} ({summary_size:.2f} MB) - loads immediately")
        print(f"  Search:  {search_file} ({search_size:.2f} MB) - lazy loaded")

        # Put back for return value (for print_summary compatibility)
        report['citations'] = citations
        report['transcripts'] = transcripts
        return report


def print_summary(report):
    """Print a human-readable summary of the report."""
    print("\n" + "="*70)
    print("PODNEWS WEEKLY 2025 - RESEARCH REPORT SUMMARY")
    print("="*70)

    meta = report['metadata']
    print(f"\nAnalyzed {meta['total_episodes']} episodes")
    print(f"Date range: {meta['date_range']['start']} to {meta['date_range']['end']}")

    print("\n--- TOP 10 BRANDS/PLATFORMS ---")
    for item in report['top_brands'][:10]:
        print(f"  {item['name']}: {item['mentions']} mentions")

    print(f"\n--- TOP 10 PEOPLE (of {report['summary']['unique_people_detected']} unique detected) ---")
    for item in report['top_people'][:10]:
        print(f"  {item['name']}: {item['mentions']} mentions")

    print("\n--- TOP REGIONS ---")
    for item in report['top_regions'][:10]:
        print(f"  {item['name']}: {item['mentions']} mentions")

    summary = report['summary']
    print("\n--- TOPIC COVERAGE ---")
    print(f"  Podcasting 2.0 discussions: {summary['total_p2_discussions']}")
    print(f"  Money/Investment discussions: {summary['total_money_discussions']}")
    print(f"  Video podcasting discussions: {summary['total_video_discussions']}")
    print(f"  Radio & Audio discussions: {summary['total_radio_audio_discussions']}")
    print(f"  Predictions made: {summary['total_predictions']}")
    print(f"  Controversies/Debates: {summary['total_controversies']}")

    print("\n--- MONTHLY TRENDS ---")
    for month in sorted(report['monthly_trends'].keys()):
        topics = report['monthly_trends'][month]
        topic_str = ", ".join(f"{k}:{v}" for k, v in topics.items())
        print(f"  {month}: {topic_str}")

    print("\n" + "="*70)


def main():
    analyzer = TranscriptAnalyzer(TRANSCRIPTS_DIR)
    analyzer.load_episodes()
    analyzer.analyze_all()
    report = analyzer.save_report(OUTPUT_FILE)
    print_summary(report)

    print(f"\nFull report with timestamps saved to: {OUTPUT_FILE}")
    print("Use this JSON file to build interactive charts and visualizations.")


if __name__ == "__main__":
    main()
