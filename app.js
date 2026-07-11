// Application State
let masterVocabulary = [];
let activeVocabulary = [];
let currentIndex = 0;
let isFlipped = false;
let translationLanguage = 'en';

// DOM Elements
const cardElement = document.getElementById('vocabulary-card');
const frontWord = document.getElementById('front-word');
const frontLevel = document.getElementById('front-level');
const backLevel = document.getElementById('back-level');
const backPos = document.getElementById('back-pos');
const backDefinition = document.getElementById('back-definition');
const backExample = document.getElementById('back-example');
const prevBtn = document.getElementById('prev-card');
const nextBtn = document.getElementById('next-card');
const filterBtns = document.querySelectorAll('.filter-btn');
const cardCounter = document.getElementById('card-counter');
const translateBtn = document.getElementById('translate-btn');
const refreshFrontBtn = document.getElementById('refresh-front-btn');
const refreshBackBtn = document.getElementById('refresh-back-btn');

// Fetch and load vocabulary
function init() {
    try {
        if (typeof VOCABULARY_DATA === 'undefined') {
            throw new Error('VOCABULARY_DATA is not defined. Please run the build script.');
        }
        masterVocabulary = VOCABULARY_DATA;
        setupEventListeners();
        setFilter('ALL');
    } catch (error) {
        console.error(error);
        frontWord.textContent = "Error loading vocabulary";
    }
}

// Shuffles an array in place (Fisher-Yates)
function shuffle(array) {
    for (let i = array.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [array[i], array[j]] = [array[j], array[i]];
    }
    return array;
}

// Set active filter level
function setFilter(level) {
    // Update active button state
    filterBtns.forEach(btn => {
        if (btn.getAttribute('data-level') === level) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });

    // Filter words
    if (level === 'ALL') {
        activeVocabulary = [...masterVocabulary];
    } else {
        activeVocabulary = masterVocabulary.filter(item => item.level.toUpperCase() === level.toUpperCase());
    }

    // Shuffle active vocabulary
    shuffle(activeVocabulary);
    
    // Reset index & card flip
    currentIndex = 0;
    resetCardFlip();
    updateCardDisplay();
}

// Reset flip animation
function resetCardFlip() {
    isFlipped = false;
    cardElement.classList.remove('flipped');
    cardElement.setAttribute('aria-pressed', 'false');
}

// Get clean POS description
function getPosFull(pos) {
    const posMap = {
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
    };
    return posMap[pos] || pos;
}

// Blank out the target word in example text
function blankTargetWord(word, text) {
    if (!text) return '';
    
    // Build regex based on whether the word ends with 'e' (to match inflected forms like 'examined', 'examining')
    let regexStr = `\\b${word.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&')}(?:s|ed|ing|es)?\\b`;
    if (word.endsWith('e') && word.length > 2) {
        const root = word.slice(0, -1).replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&');
        regexStr = `\\b${root}(?:e|es|ed|ing)\\b`;
    }
    
    const regex = new RegExp(regexStr, 'gi');
    let blanked = text.replace(regex, '________');
    
    // If the word has multiple sub-words (e.g. "agree with"), also try blanking out parts
    if (word.includes(' ')) {
        const parts = word.split(' ').map(p => p.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&'));
        const partsRegex = new RegExp(`\\b(${parts.join('|')})(?:s|ed|ing|es)?\\b`, 'gi');
        blanked = blanked.replace(partsRegex, '________');
    }
    return blanked;
}

// Translate English text to Indonesian using public Google Translate client API
async function translateToIndonesian(text, word, pos) {
    const cacheKey = `vocab_trans_${word.toLowerCase()}_${pos.toLowerCase()}`;
    const cachedTrans = localStorage.getItem(cacheKey);
    if (cachedTrans) {
        return cachedTrans;
    }
    
    try {
        const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=id&dt=t&q=${encodeURIComponent(text)}`;
        const response = await fetch(url);
        if (!response.ok) throw new Error('Translation failed');
        const data = await response.json();
        const translation = data[0][0][0];
        localStorage.setItem(cacheKey, translation);
        return translation;
    } catch (e) {
        console.warn("Translation error:", e);
        return `${text} (Gagal menerjemahkan)`;
    }
}

// Fetch definition and example dynamically if missing from local database
async function getOrFetchDetails(item) {
    // If the item already has a pre-compiled definition from build time, use it!
    if (item.definition && !item.definition.includes("Definition lookup failed") && !item.definition.includes("Definition not found")) {
        return {
            definition: item.definition,
            example: item.example
        };
    }
    
    // Check local storage cache next
    const cacheKey = `vocab_cache_${item.word.toLowerCase()}_${item.pos.toLowerCase()}`;
    const cachedData = localStorage.getItem(cacheKey);
    if (cachedData) {
        return JSON.parse(cachedData);
    }
    
    // Otherwise, fetch it dynamically from public API
    try {
        const queryWord = item.word.replace(/\(.*?\)/g, '').split(',')[0].replace(/\b(?:v|n|adj|adv|prep|conj|det|pron|auxiliary)\b/g, '').trim();
        const response = await fetch(`https://api.dictionaryapi.dev/api/v2/entries/en/${encodeURIComponent(queryWord)}`);
        if (!response.ok) throw new Error('Word not found');
        const data = await response.json();
        
        let definition = 'No definition found.';
        let example = 'No example sentence available.';
        let found = false;
        const targetPos = getPosFull(item.pos).toLowerCase();
        
        for (const entry of data) {
            for (const meaning of entry.meanings) {
                const meaningPos = meaning.partOfSpeech.toLowerCase();
                if (meaningPos === targetPos || meaningPos.includes(targetPos) || !found) {
                    for (const defObj of meaning.definitions) {
                        definition = defObj.definition;
                        if (defObj.example) {
                            example = defObj.example;
                            found = true;
                            break;
                        }
                    }
                    if (found) break;
                }
            }
            if (found) break;
        }
        
        const result = {
            definition: definition,
            example: example ? `Example: ${blankTargetWord(item.word, example)}` : 'No example sentence available.'
        };
        localStorage.setItem(cacheKey, JSON.stringify(result));
        return result;
    } catch (e) {
        return {
            definition: `(${getPosFull(item.pos)}) Definition not loaded. Connect to the internet to fetch details.`,
            example: 'No example sentence available.'
        };
    }
}

// Handle translation toggle click
async function handleTranslationToggle(e) {
    if (e) e.stopPropagation();
    if (activeVocabulary.length === 0) return;
    
    const currentItem = activeVocabulary[currentIndex];
    
    // Display loading while fetching definition if needed
    const details = await getOrFetchDetails(currentItem);
    
    if (translationLanguage === 'en') {
        translationLanguage = 'id';
        translateBtn.classList.add('active-id');
        
        // Show loading state for translation if not cached
        const cacheKey = `vocab_trans_${currentItem.word.toLowerCase()}_${currentItem.pos.toLowerCase()}`;
        if (!localStorage.getItem(cacheKey)) {
            backDefinition.textContent = "Menerjemahkan...";
        }
        
        const indonesianDef = await translateToIndonesian(details.definition, currentItem.word, currentItem.pos);
        
        // Ensure we are still on the same card and mode is still ID
        const checkItem = activeVocabulary[currentIndex];
        if (checkItem && checkItem.word === currentItem.word && translationLanguage === 'id') {
            backDefinition.textContent = indonesianDef;
        }
    } else {
        translationLanguage = 'en';
        translateBtn.classList.remove('active-id');
        backDefinition.textContent = details.definition;
    }
}

// Load and show details on back side
async function loadDetails(item) {
    // Show loading placeholders initially if not pre-compiled
    if (!item.definition || item.definition.includes("Definition lookup failed") || item.definition.includes("Definition not found")) {
        backDefinition.textContent = "Loading definition...";
        backExample.textContent = "Loading example...";
    }
    
    const details = await getOrFetchDetails(item);
    
    // Check if we are still on the same word before updating DOM (prevents race condition)
    const currentItem = activeVocabulary[currentIndex];
    if (currentItem && currentItem.word === item.word) {
        if (translationLanguage === 'id') {
            backDefinition.textContent = "Menerjemahkan...";
            const indonesianDef = await translateToIndonesian(details.definition, item.word, item.pos);
            const checkItem = activeVocabulary[currentIndex];
            if (checkItem && checkItem.word === item.word && translationLanguage === 'id') {
                backDefinition.textContent = indonesianDef;
            }
        } else {
            backDefinition.textContent = details.definition;
        }
        backExample.textContent = details.example;
    }
}

// Update card elements with current data
function updateCardDisplay() {
    if (activeVocabulary.length === 0) {
        frontWord.textContent = "No words";
        frontLevel.textContent = "-";
        cardCounter.textContent = "0 / 0";
        return;
    }

    const currentItem = activeVocabulary[currentIndex];
    
    // Front card update
    frontWord.textContent = currentItem.word;
    frontLevel.textContent = currentItem.level;

    // Back card update
    backLevel.textContent = currentItem.level;
    backPos.textContent = `(${getPosFull(currentItem.pos)})`;

    cardCounter.textContent = `${currentIndex + 1} / ${activeVocabulary.length}`;

    // If already flipped, load the details immediately
    if (isFlipped) {
        loadDetails(currentItem);
    }
}

// Handle refresh click (clears cache for current word and re-fetches details)
async function handleRefresh(e) {
    if (e) e.stopPropagation();
    if (activeVocabulary.length === 0) return;
    
    const currentItem = activeVocabulary[currentIndex];
    const wordKey = currentItem.word.toLowerCase();
    const posKey = currentItem.pos.toLowerCase();
    
    // Clear LocalStorage caches for this word
    localStorage.removeItem(`vocab_cache_${wordKey}_${posKey}`);
    localStorage.removeItem(`vocab_trans_${wordKey}_${posKey}`);
    
    // Reload definitions/translation in UI
    loadDetails(currentItem);
}

// Navigation functions
function nextCard() {
    if (activeVocabulary.length === 0) return;
    currentIndex = (currentIndex + 1) % activeVocabulary.length;
    resetCardFlip();
    // Use timeout to allow card to flip back before changing text
    setTimeout(() => {
        updateCardDisplay();
    }, 150);
}

function prevCard() {
    if (activeVocabulary.length === 0) return;
    currentIndex = (currentIndex - 1 + activeVocabulary.length) % activeVocabulary.length;
    resetCardFlip();
    setTimeout(() => {
        updateCardDisplay();
    }, 150);
}

// Flip Card handler
function toggleFlip() {
    if (activeVocabulary.length === 0) return;
    isFlipped = !isFlipped;
    cardElement.classList.toggle('flipped', isFlipped);
    cardElement.setAttribute('aria-pressed', isFlipped ? 'true' : 'false');
    
    if (isFlipped) {
        const currentItem = activeVocabulary[currentIndex];
        loadDetails(currentItem);
    }
}

// Event Listeners setup
function setupEventListeners() {
    // Navigation
    nextBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        nextCard();
    });
    
    prevBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        prevCard();
    });

    // Flipping
    cardElement.addEventListener('click', toggleFlip);

    // Translation toggle
    translateBtn.addEventListener('click', handleTranslationToggle);

    // Refresh clicks
    refreshFrontBtn.addEventListener('click', handleRefresh);
    refreshBackBtn.addEventListener('click', handleRefresh);

    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight') {
            nextCard();
        } else if (e.key === 'ArrowLeft') {
            prevCard();
        } else if (e.key === ' ' || e.key === 'Enter') {
            // Only flip if focused element isn't a level-filter button or actions
            if (!document.activeElement.classList.contains('filter-btn') && 
                !document.activeElement.classList.contains('nav-btn') &&
                document.activeElement !== translateBtn &&
                document.activeElement !== refreshFrontBtn &&
                document.activeElement !== refreshBackBtn) {
                e.preventDefault(); // Prevents page scrolling on spacebar press
                toggleFlip();
            }
        }
    });

    // Level Filter clicks
    filterBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            const level = btn.getAttribute('data-level');
            setFilter(level);
        });
    });
}

// Run application
init();
