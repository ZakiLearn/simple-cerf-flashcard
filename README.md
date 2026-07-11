# CEFR English Flashcards

Live Demo: https://zakilearn.github.io/simple-cerf-flashcard/

A simple and interactive English vocabulary flashcard application designed to make learning more engaging through a flip-card experience. This project helps learners memorize English words categorized by the CEFR (Common European Framework of Reference for Languages) levels, ranging from A1 (Beginner) to C2 (Proficient).

## Features

* **Interactive Flip Flashcards**
  * Click or tap a card to reveal the definition, grammatical part of speech, and contextual example sentences.

* **Keyboard Navigation**
  * Navigate and interact using shortcuts: Left Arrow for the previous card, Right Arrow for the next card, and Space or Enter to flip the card.

* **CEFR Level Filtering**
  * Filter flashcards by proficiency levels (A1, A2, B1, B2, C1, C2) or view the entire collection.

* **Dynamic Shuffling**
  * Randomizes vocabulary ordering using the Fisher-Yates shuffle algorithm whenever a filter is applied, providing a unique practice session each time.

* **Bilingual Explanations**
  * Toggle definitions between English and Bahasa Indonesia (EN | ID) for enhanced accessibility.

* **Contextual Examples with Word Blanking**
  * Displays example sentences to show usage. The target word in the sentence is automatically masked to challenge the learner and check comprehension.

* **Hybrid Offline Database and Dynamic Caching**
  * Uses a pre-compiled static database containing definitions and example sentences for offline study. Falls back to dynamic dictionary API fetch and LocalStorage caching for missing words.

* **Refresh Feature**
  * Includes a circular refresh button on both card faces to clear local caches and re-fetch definitions or translations in case of network issues.

* **Lightweight and Minimalist UI**
  * Clean, distraction-free black-and-white layout, optimized for both desktop and mobile screens.

## Project Goals

This project provides a lightweight and intuitive vocabulary learning tool that helps users:
* Expand their English vocabulary progressively using CEFR standards.
* Understand meanings in context through definition lookups and translation tools.
* Reinforce long-term memorization through interactive card retrieval.

## Tech Stack

* **HTML5**: Structured semantic layout and ARIA attributes for accessibility.
* **CSS3**: Modern layouts, responsive design, and smooth 3D card flip transitions.
* **JavaScript**: Vanilla ES6+ scripting for DOM manipulation, network fetching, event delegation, and caching.

## How to Run the Project

1. Clone or download this repository.
2. Open the `index.html` file directly in any modern web browser (works offline and locally via the file protocol).
3. If you want to rebuild the static database or fix dictionary entries, you can run the python scripts in the `scripts` directory.

## Keyboard Shortcuts

* **Space / Enter**: Flip card
* **Right Arrow**: Next card
* **Left Arrow**: Previous card

## Future Improvements

* Search vocabulary index.
* Favorite and bookmark words for focused review.
* Dark mode theme toggle.
* Learning progress tracker and statistics.
* Audio pronunciation.
* Spaced Repetition System (SRS) integration.
* Quiz mode.
* Daily vocabulary challenge.
