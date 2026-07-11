import json
import urllib.request
import urllib.parse
import concurrent.futures
import time
import sys
import os
import re

vocab_json_path = r"d:\coding\Javascript\FlashCard\data\vocabulary.json"
cache_path = r"d:\coding\Javascript\FlashCard\data\vocab_cache.json"
output_js_path = r"d:\coding\Javascript\FlashCard\data\vocabulary.js"

# Ensure output directory exists
os.makedirs(os.path.dirname(output_js_path), exist_ok=True)

# Load existing vocabulary
if not os.path.exists(vocab_json_path):
    print(f"Error: {vocab_json_path} does not exist. Run parse_pdf.py first.")
    sys.exit(1)

with open(vocab_json_path, "r", encoding="utf-8") as f:
    vocab_items = json.load(f)

# Load cache if exists
cache = {}
if os.path.exists(cache_path):
    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            cache = json.load(f)
        print(f"Loaded {len(cache)} cached definitions.")
    except Exception:
        print("Cache file corrupted, starting fresh.")

def clean_query_word(word):
    cleaned = re.sub(r'\(.*?\)', '', word)
    if ',' in cleaned:
        cleaned = cleaned.split(',')[0]
    cleaned = re.sub(r'\b(?:v|n|adj|adv|prep|conj|det|pron|auxiliary)\b', '', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def get_pos_full(pos):
    pos_map = {
        'n': 'noun',
        'v': 'verb',
        'adj': 'adjective',
        'adv': 'adverb',
        'prep': 'preposition',
        'conj': 'conjunction',
        'det': 'determiner',
        'pron': 'pronoun',
        'number': 'number',
        'exclam': 'exclamation'
    }
    return pos_map.get(pos, pos)

def blank_target_word(word, text):
    if not text:
        return ""
    escaped = re.escape(word)
    regex_str = rf"\b{escaped}(?:s|ed|ing|es)?\b"
    if word.endswith('e') and len(word) > 2:
        root = re.escape(word[:-1])
        regex_str = rf"\b{root}(?:e|es|ed|ing)\b"
    regex = re.compile(regex_str, re.IGNORECASE)
    blanked = regex.sub("________", text)
    
    if " " in word:
        parts = [re.escape(p) for p in word.split(" ")]
        parts_regex = re.compile(rf"\b({'|'.join(parts)})(?:s|ed|ing|es)?\b", re.IGNORECASE)
        blanked = parts_regex.sub("________", blanked)
    return blanked

def fetch_details(item):
    word = item["word"]
    pos = item["pos"]
    level = item["level"]
    
    cache_key = f"{word.lower()}||{pos.lower()}"
    if cache_key in cache:
        # Check if the cached entry is valid (not a failed network lookup)
        cached = cache[cache_key]
        if "failed due to network error" not in cached["definition"]:
            return {
                "word": word,
                "pos": pos,
                "level": level,
                "definition": cached["definition"],
                "example": cached["example"]
            }
        
    # Be polite to the public API: wait 150ms before initiating the request
    time.sleep(0.15)
    
    query_word = clean_query_word(word)
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(query_word)}"
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )
    
    retries = 3
    delay = 1.0
    
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode())
                
                definition = "No definition found."
                example = "No example sentence available."
                found = False
                target_pos = get_pos_full(pos).lower()
                
                for entry in data:
                    for meaning in entry.get("meanings", []):
                        meaning_pos = meaning.get("partOfSpeech", "").lower()
                        if meaning_pos == target_pos or target_pos in meaning_pos or not found:
                            for defObj in meaning.get("definitions", []):
                                definition = defObj.get("definition", definition)
                                if defObj.get("example"):
                                    example = defObj["example"]
                                    found = True
                                    break
                            if found:
                                break
                    if found:
                        break
                
                if not found and data:
                    for entry in data:
                        for meaning in entry.get("meanings", []):
                            for defObj in meaning.get("definitions", []):
                                if defObj.get("example"):
                                    example = defObj["example"]
                                    found = True
                                    break
                            if found:
                                break
                        if found:
                            break
                
                res = {
                    "definition": definition,
                    "example": f"Example: {blank_target_word(word, example)}" if example and example != "No example sentence available." else "No example sentence available."
                }
                return {
                    "word": word,
                    "pos": pos,
                    "level": level,
                    **res
                }
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {
                    "word": word,
                    "pos": pos,
                    "level": level,
                    "definition": f"({get_pos_full(pos)}) Definition not found in database.",
                    "example": "No example sentence available."
                }
            elif e.code == 429: # Rate limited
                time.sleep(delay)
                delay *= 2
            else:
                time.sleep(delay)
        except Exception:
            time.sleep(delay)
            
    return {
        "word": word,
        "pos": pos,
        "level": level,
        "definition": f"({get_pos_full(pos)}) Definition lookup failed due to network error.",
        "example": "No example sentence available."
    }

total_items = len(vocab_items)
print(f"Beginning definitions pre-fetching for {total_items} words...")

# Thread pool with 3 workers to prevent rate limits
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
    # Submit all words
    futures = {executor.submit(fetch_details, item): item for item in vocab_items}
    
    count = 0
    for future in concurrent.futures.as_completed(futures):
        item = futures[future]
        count += 1
        try:
            res = future.result()
            # Save to cache immediately
            cache_key = f"{res['word'].lower()}||{res['pos'].lower()}"
            cache[cache_key] = {
                "definition": res["definition"],
                "example": res["example"]
            }
            
            # Print progress and save cache to disk every 10 items
            if count % 10 == 0 or count == total_items:
                print(f"Progress: {count}/{total_items} words processed.")
                with open(cache_path, "w", encoding="utf-8") as f:
                    json.dump(cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error processing {item['word']}: {e}")

# Compile the final javascript file
final_data = []
for item in vocab_items:
    cache_key = f"{item['word'].lower()}||{item['pos'].lower()}"
    cached = cache.get(cache_key, {
        "definition": f"({get_pos_full(item['pos'])}) Definition not found.",
        "example": "No example sentence available."
    })
    final_data.append({
        "word": item["word"],
        "pos": item["pos"],
        "level": item["level"],
        "definition": cached["definition"],
        "example": cached["example"]
    })

with open(output_js_path, "w", encoding="utf-8") as f:
    f.write("// Static Vocabulary Database compiled at build-time\n")
    f.write("const VOCABULARY_DATA = ")
    json.dump(final_data, f, indent=2, ensure_ascii=False)
    f.write(";\n")

print(f"Success! Saved static database with {len(final_data)} items to {output_js_path}")
