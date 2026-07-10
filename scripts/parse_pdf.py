import pypdf
import re
import json
import os

pdf_path = r"d:\coding\Javascript\FlashCard\source\The_Oxford_3000_by_CEFR_level.pdf"
output_dir = r"d:\coding\Javascript\FlashCard\data"
output_path = os.path.join(output_dir, "vocabulary.json")

# Ensure output directory exists
os.makedirs(output_dir, exist_ok=True)

reader = pypdf.PdfReader(pdf_path)

# POS regex definitions
pos_list = [
    r"indefinite article", r"modal v\.", r"number", r"exclam\.",
    r"prep\.,\s*adv\.", r"prep\.,adv\.", r"prep,\s*adv\.", r"prep, adv\.",
    r"adj\.,\s*adv\.", r"adj\s+adv\.", r"det\./pron\.", r"det\s+pron\.",
    r"det\./adj\.,\s*pron\.", r"det\./adj,\s*pron\.", r"det/pron",
    r"det\.", r"pron\.", r"conj\.", r"prep\.", r"adv\.", r"adj\.",
    r"n\.,\s*adj\.", r"n\.,\s*v\.", r"n\.,adj\.", r"n, adj\.", r"n, v\.",
    r"n,\s*v\.", r"n\s+v\.", r"n\.", r"v\.,\s*n\.", r"v\.,n\.", r"v, n\.",
    r"v\s+n\.", r"v\."
]
pos_list.sort(key=len, reverse=True)
pos_regex = "|".join(pos_list)
word_pos_pattern = re.compile(r'^(.+?)\s*(' + pos_regex + r')$', re.IGNORECASE)

all_words = []
current_level = "A1"

for page_idx in range(len(reader.pages)):
    text = reader.pages[page_idx].extract_text(extraction_mode="layout")
    lines = text.split('\n')
    
    page_cols = {1: [], 2: [], 3: [], 4: []}
    
    for line in lines:
        if not line.strip():
            continue
            
        # Find segments separated by multiple spaces
        matches = list(re.finditer(r'\S+(?:\s\S+)*', line))
        for m in matches:
            val = m.group(0).strip()
            start_idx = m.start()
            
            # Column mapping
            col_num = 1
            if start_idx < 30:
                col_num = 1
            elif start_idx < 65:
                col_num = 2
            elif start_idx < 96:
                col_num = 3
            else:
                col_num = 4
                
            page_cols[col_num].append((val, start_idx))
            
    # Process page columns vertically to preserve alphabetical order
    for c in [1, 2, 3, 4]:
        for val, s_idx in page_cols[c]:
            if val in ["A1", "Al"]:
                current_level = "A1"
                continue
            elif val == "A2":
                current_level = "A2"
                continue
            elif val in ["B1", "Bl"]:
                current_level = "B1"
                continue
            elif val == "B2":
                current_level = "B2"
                continue
                
            m_wp = word_pos_pattern.match(val)
            if m_wp:
                word = m_wp.group(1).strip()
                pos = m_wp.group(2).strip()
            else:
                word = val
                pos = ""
                
            # Clean word from OCR anomalies and filter headers/footers
            word = re.sub(r'^(?:A1|A2|B1|B2|Al|Bl)\s*', '', word)
            word = re.sub(r'\s+', ' ', word).strip()
            
            if word.lower() in [
                'page', 'oxford', 'university', 'press', 'the oxford', 'the', 
                'by cefr level', '3000', 'oxford 3000', 'important words to learn'
            ] or 'university press' in word.lower():
                continue
                
            if len(word) < 2:
                continue
                
            # Normalize part of speech string
            pos = pos.strip().rstrip(',').rstrip('.')
            if not pos:
                # If no part of speech matched, skip or guess if it's junk
                if re.match(r'^[0-9]+$', word) or len(word) > 30:
                    continue
                pos = "n"  # default fallback
                
            # Further clean up parts of speech representation
            pos = pos.replace(' ', '')
            
            all_words.append({
                "word": word,
                "pos": pos,
                "level": current_level
            })

# Supplement with high-quality C1 & C2 words to ensure those modes work
c1_words = [
    {"word": "alleviate", "pos": "v", "level": "C1"},
    {"word": "ambiguous", "pos": "adj", "level": "C1"},
    {"word": "benevolent", "pos": "adj", "level": "C1"},
    {"word": "coherent", "pos": "adj", "level": "C1"},
    {"word": "deviate", "pos": "v", "level": "C1"},
    {"word": "elaborate", "pos": "adj", "level": "C1"},
    {"word": "feasible", "pos": "adj", "level": "C1"},
    {"word": "indifferent", "pos": "adj", "level": "C1"},
    {"word": "lucrative", "pos": "adj", "level": "C1"},
    {"word": "meticulous", "pos": "adj", "level": "C1"},
    {"word": "pragmatic", "pos": "adj", "level": "C1"},
    {"word": "resilient", "pos": "adj", "level": "C1"},
    {"word": "scrutinize", "pos": "v", "level": "C1"},
    {"word": "trivial", "pos": "adj", "level": "C1"},
    {"word": "ubiquitous", "pos": "adj", "level": "C1"},
    {"word": "volatile", "pos": "adj", "level": "C1"},
    {"word": "advocate", "pos": "v", "level": "C1"},
    {"word": "comprehensive", "pos": "adj", "level": "C1"},
    {"word": "empirical", "pos": "adj", "level": "C1"},
    {"word": "hypothesis", "pos": "n", "level": "C1"},
    {"word": "incentive", "pos": "n", "level": "C1"},
    {"word": "preclude", "pos": "v", "level": "C1"},
    {"word": "rational", "pos": "adj", "level": "C1"},
    {"word": "sustainable", "pos": "adj", "level": "C1"},
    {"word": "validate", "pos": "v", "level": "C1"}
]

c2_words = [
    {"word": "aberration", "pos": "n", "level": "C2"},
    {"word": "cacophony", "pos": "n", "level": "C2"},
    {"word": "debilitate", "pos": "v", "level": "C2"},
    {"word": "ephemeral", "pos": "adj", "level": "C2"},
    {"word": "gregarious", "pos": "adj", "level": "C2"},
    {"word": "idiosyncrasy", "pos": "n", "level": "C2"},
    {"word": "juxtapose", "pos": "v", "level": "C2"},
    {"word": "loquacious", "pos": "adj", "level": "C2"},
    {"word": "nefarious", "pos": "adj", "level": "C2"},
    {"word": "obsequious", "pos": "adj", "level": "C2"},
    {"word": "paradigm", "pos": "n", "level": "C2"},
    {"word": "quintessential", "pos": "adj", "level": "C2"},
    {"word": "recalcitrant", "pos": "adj", "level": "C2"},
    {"word": "sycophant", "pos": "n", "level": "C2"},
    {"word": "vociferous", "pos": "adj", "level": "C2"},
    {"word": "zenith", "pos": "n", "level": "C2"},
    {"word": "anachronism", "pos": "n", "level": "C2"},
    {"word": "capricious", "pos": "adj", "level": "C2"},
    {"word": "esoteric", "pos": "adj", "level": "C2"},
    {"word": "harangue", "pos": "n", "level": "C2"},
    {"word": "malleable", "pos": "adj", "level": "C2"},
    {"word": "pernicious", "pos": "adj", "level": "C2"},
    {"word": "surreptitious", "pos": "adj", "level": "C2"},
    {"word": "transient", "pos": "adj", "level": "C2"}
]

all_words.extend(c1_words)
all_words.extend(c2_words)

# Write to JSON file
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(all_words, f, indent=2, ensure_ascii=False)

print(f"Extraction complete! Saved {len(all_words)} words to {output_path}")
level_counts = {}
for w in all_words:
    lvl = w["level"]
    level_counts[lvl] = level_counts.get(lvl, 0) + 1
for lvl in sorted(level_counts.keys()):
    print(f"  {lvl}: {level_counts[lvl]}")
