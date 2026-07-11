import json
import urllib.request
import urllib.parse
import os
import re
import time
import concurrent.futures
import sys

cache_path = r"d:\coding\Javascript\FlashCard\data\vocab_cache.json"
vocab_js_path = r"d:\coding\Javascript\FlashCard\data\vocabulary.js"
vocab_json_path = r"d:\coding\Javascript\FlashCard\data\vocabulary.json"

if not os.path.exists(cache_path):
    print("Error: cache file not found.")
    sys.exit(1)

with open(cache_path, "r", encoding="utf-8") as f:
    cache = json.load(f)

# Find failed items
failed_keys = []
for key, item in cache.items():
    definition = item.get("definition", "")
    # Check if definition contains network error or lookup failed or not found
    if "failed" in definition.lower() or "not found" in definition.lower():
        failed_keys.append(key)

print(f"Found {len(failed_keys)} failed definitions to fix.")

def clean_query_word(word):
    # Remove parenthesized content: "bear (animal)" -> "bear"
    cleaned = re.sub(r'\(.*?\)', '', word)
    # Take first word if separated by comma: "a, an" -> "a"
    if ',' in cleaned:
        cleaned = cleaned.split(',')[0]
    # Remove trailing POS tokens
    cleaned = re.sub(r'\b(?:v|n|adj|adv|prep|conj|det|pron|auxiliary|ad)\b', '', cleaned, flags=re.IGNORECASE)
    # Strip any characters that are not letters, spaces, hyphens
    cleaned = re.sub(r'[^a-zA-Z\s\-]', '', cleaned)
    # Normalize spacing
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
    return pos_map.get(pos.replace(' ', '').replace('.', '').replace('/', ''), pos)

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
    return blanked

def re_fetch(key):
    parts = key.split("||")
    word = parts[0]
    pos = parts[1]
    
    query_word = clean_query_word(word)
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(query_word)}"
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )
    
    retries = 5
    delay = 1.0
    
    for attempt in range(retries):
        try:
            # Polite throttle sleep
            time.sleep(0.2)
            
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
                            
                return key, {
                    "definition": definition,
                    "example": f"Example: {blank_target_word(word, example)}" if example and example != "No example sentence available." else "No example sentence available."
                }
                
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return key, {
                    "definition": f"({get_pos_full(pos)}) Definition not found.",
                    "example": "No example sentence available."
                }
            elif e.code == 429: # Rate limited
                time.sleep(delay)
                delay *= 2
            else:
                time.sleep(delay)
        except Exception:
            time.sleep(delay)
            
    # If all retries failed, return key, None to keep the old state
    return key, None

fixed_count = 0
if failed_keys:
    print(f"Re-fetching {len(failed_keys)} failed entries...")
    # Use max_workers=2 to be extra safe against rate limiting
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(re_fetch, key): key for key in failed_keys}
        
        for future in concurrent.futures.as_completed(futures):
            key = futures[future]
            try:
                res_key, res_val = future.result()
                if res_val:
                    # Update cache if it succeeded
                    cache[res_key] = res_val
                    fixed_count += 1
                    if fixed_count % 10 == 0 or fixed_count == len(failed_keys):
                        print(f"Fixed {fixed_count}/{len(failed_keys)} entries.")
                        # Save cache periodically
                        with open(cache_path, "w", encoding="utf-8") as f:
                            json.dump(cache, f, indent=2, ensure_ascii=False)
            except Exception as e:
                print(f"Error processing {key}: {e}")

# Save final cache
with open(cache_path, "w", encoding="utf-8") as f:
    json.dump(cache, f, indent=2, ensure_ascii=False)

print(f"Fixed and saved {fixed_count} definitions in cache.")

# Re-compile vocabulary.js
if os.path.exists(vocab_json_path):
    with open(vocab_json_path, "r", encoding="utf-8") as f:
        vocab_items = json.load(f)
        
    final_data = []
    for item in vocab_items:
        word_clean = item["word"].strip().rstrip('.')
        cache_key = f"{item['word'].lower()}||{item['pos'].lower()}"
        cached = cache.get(cache_key, {
            "definition": f"({get_pos_full(item['pos'])}) Definition not found.",
            "example": "No example sentence available."
        })
        final_data.append({
            "word": word_clean,
            "pos": item["pos"],
            "level": item["level"],
            "definition": cached["definition"],
            "example": cached["example"]
        })
        
    with open(vocab_js_path, "w", encoding="utf-8") as f:
        f.write("// Static Vocabulary Database compiled at build-time\n")
        f.write("const VOCABULARY_DATA = ")
        json.dump(final_data, f, indent=2, ensure_ascii=False)
        f.write(";\n")
        
    print(f"Successfully re-compiled static database with {len(final_data)} items to {vocab_js_path}")
