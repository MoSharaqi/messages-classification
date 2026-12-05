# **Hadith Channel Classification — Project Summary**

## **1. Project objective**

Build a system to analyze, classify, organize, and publish Arabic religious messages from a Sheikh's Telegram channel.

The expected full collection is approximately **5,000–50,000 messages** (not yet confirmed).

## **2. Data and sample inspection**

- You provided a sample Telegram JSON export.
- We inspected its structure and example messages.
- Fields include `message_id`, `sender`, `date`, `text`, `reply_to_message_id`, `message_type`, `links`, and `media`.
- Some messages have no text but contain media.
- Messages include long religious explanations, advice, book references, programs, and YouTube links.
- Reply relationships and surrounding context may be important.

**Decision:** Preserve original messages, dates, media references, links, and reply relationships.

## **3. Python analysis script**

I generated and syntax-checked:

Download telegram_analyzer.py⁠

It analyzes:

- Message counts and text availability.
- Links and media distribution.
- Reply relationships.
- Preliminary material types.
- Preliminary religious subjects.
- Repeated Arabic terms and themes.
- Messages requiring additional context.
- Potential book and YouTube references.

It produces JSON and CSV reports.

The classifications are heuristic suggestions, not final AI decisions.

## **4. Proposed implementation workflow**

1. Import and preserve the complete Telegram export.
2. Analyze the entire collection.
3. Discover recurring themes and candidate topics.
4. Collaboratively define the final topic hierarchy.
5. Use AI to classify messages.
6. Review and approve classifications manually.
7. Publish approved messages on the public website.

## **5. Website requirements confirmed**

- Arabic-only interface with RTL layout.
- Visitors do not need accounts.
- Browse topics and subtopics.
- Search Arabic words and phrases.
- Filter by material type.
- Combine filters.
- No date filtering.
- Keep dates in the database and display them with messages.
- Show original message text, author, date, topics, related messages, and media.
- Related messages based on shared topics and semantic similarity.
- Private admin dashboard protected by username and password.
- Topic structures and classification relationships managed through the database, so website navigation and filters adapt automatically.

## **6. Important design principles**

- Keep religious subjects separate from material types.
- Allow messages to have multiple topics.
- Preserve original data.
- Never let AI overwrite human-approved classifications.
- Keep AI confidence and explanations as review aids, not proof.
- Do not invent religious interpretations or missing book/video details.

## **7. Still to decide**

Some implementation details remain open:

- Is the initial import file-based or directly from Telegram?
- Should there be one administrator or multiple reviewers?
- Should visitors play media directly or follow external links?
- How should Arabic search normalize diacritics and letter variations?
- What hosting and deployment approach should we use?
- How should search results be sorted?

**Current stage:** Requirements discovery and preparation for full-corpus analysis. We have not started building the application or finalized the topic taxonomy.