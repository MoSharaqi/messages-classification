# Project Architecture & Procedure

## Arabic Religious Message Classification and Publishing Platform

**Document purpose:** Explain the proposed system architecture, main
components, data flow, and operating procedure.\
**Status:** Draft architecture for discussion --- not an implementation
specification.\
**Date:** 5 December 2026

------------------------------------------------------------------------

## 1. Project overview

The project turns an exported collection of Arabic messages written by a
Sheikh into a structured, searchable public knowledge library.

The source data is JSON and appears to follow a Telegram-export-like
structure. Each message may contain:

-   A unique message ID
-   Sender/channel name
-   Publication date
-   Arabic text
-   A reply-to message ID
-   Message type
-   Links
-   Media references, including images and potentially voice messages

The collection is expected to contain approximately **5,000--50,000
messages**.

All messages belong to the broader religious collection. Recommendations
for books or videos, voice messages, advice, reminders, and other
material are not treated as non-religious content. They are different
forms of religious-related material and may also have one or more
religious subject classifications.

### Main outcomes

1.  Import and preserve the original messages and their references.
2.  Use AI to discover recurring subjects and propose a topic taxonomy.
3.  Review and approve the taxonomy before large-scale classification.
4.  Use AI to classify messages, explain its suggestions, and provide
    confidence estimates.
5.  Let an editor review and correct classifications in a table.
6.  Preserve AI suggestions separately from human-approved
    classifications.
7.  Publish approved messages on a public website with search and
    filters.
8.  Keep selected messages marked for later investigation, such as
    YouTube recommendations, book references, and voice messages.

------------------------------------------------------------------------

## 2. High-level architecture

The system is divided into five main areas:

1.  **Source data and ingestion** --- import JSON and media references.
2.  **Processing and AI analysis** --- normalize, discover topics,
    classify, and identify follow-up work.
3.  **Editorial review** --- manage topics and approve or correct AI
    results.
4.  **Database and media storage** --- preserve source records,
    decisions, and media references.
5.  **Public website** --- allow visitors to browse and search approved
    content.

``` text
                  SOURCE MATERIAL
        Telegram-style JSON export + media files
                           |
                           v
                 1. INGESTION PIPELINE
          Validate -> Parse -> Normalize -> Preserve
                           |
                           v
                     DATABASE
        Original messages / links / media references
                           |
                           v
                 2. AI PROCESSING
        +--------------------------------------+
        | Content and material-type detection |
        | Topic discovery and taxonomy proposal|
        | Message classification              |
        | Explanation and confidence estimate |
        | Follow-up item detection             |
        +--------------------------------------+
                           |
                           v
                3. EDITORIAL DASHBOARD
        +--------------------------------------+
        | Review proposed topic taxonomy       |
        | Review messages in a table           |
        | Edit / approve / reject suggestions  |
        | Manage topics and subtopics          |
        | Track deferred investigations        |
        +--------------------------------------+
                           |
                    Approved records
                           |
                           v
                  4. PUBLICATION API
                           |
                           v
                  5. PUBLIC WEBSITE
        Search / Topic filters / Date filters /
        Material-type filters / Related messages
```

The diagram is conceptual. It does not prescribe a specific programming
language, framework, hosting provider, or AI vendor.

------------------------------------------------------------------------

## 3. Core design principles

### 3.1 Preserve source data

The original imported message must remain unchanged and retrievable. AI
processing and editorial work should create separate records rather than
rewriting the source text.

Preserve, where available:

-   Original message ID
-   Original sender
-   Original date
-   Original text, including Arabic characters and punctuation
-   Reply relationship
-   Original message type
-   Original links
-   Original media references

If text normalization is needed for search or analysis, store the
normalized form separately. Never replace the original Arabic text with
a normalized version.

### 3.2 Separate the subject, material type, and workflow status

These are distinct concepts:

-   **Religious subject:** What does the message discuss? Examples might
    include Hadith sciences, Quran sciences, Tazkiyah, or another
    subject discovered in the collection.
-   **Material type:** What form does the message take? Examples include
    explanation, advice, book recommendation, YouTube recommendation, or
    voice message.
-   **Workflow status:** What has happened to the record? Examples
    include awaiting AI analysis, awaiting human review, approved, or
    awaiting further investigation.

A book recommendation can therefore be both a book recommendation by
material type and related to Hadith sciences by subject.

### 3.3 Preserve AI and human decisions separately

The system should retain:

-   AI's original proposed topics
-   AI's explanation for each suggestion
-   AI's confidence estimate
-   The editor's approved topics
-   The review decision and its history

Re-running AI must not silently overwrite approved classifications. A
new AI run should create a new suggestion/version for comparison.

### 3.4 Human approval controls publication

The proposed default is that only approved records are visible on the
public website. Unreviewed AI output should remain in the editorial area
until approved.

------------------------------------------------------------------------

## 4. Main system components

### 4.1 Data ingestion

**Purpose:** Import the JSON collection and register its messages in the
database.

Procedure:

1.  Accept the JSON export and, where available, its accompanying media
    directory.
2.  Validate the file structure and required fields.
3.  Parse each message.
4.  Preserve the original record and source identifiers.
5.  Register links, reply references, and media references.
6.  Detect duplicate imports using stable source identifiers and
    import-batch information.
7.  Produce an import report containing successful records, skipped
    records, and validation errors.

The importer should be repeatable. Importing the same export again
should not create duplicate messages.

**Important:** The sample record contains a media reference such as
`photos/author_9641335431.jpg`. This is a reference, not necessarily the
actual media file. The system should record whether the referenced file
was found and stored.

### 4.2 Message analysis and enrichment

Before classification, the system can prepare useful analysis fields:

-   Detected language (expected to be Arabic)
-   Whether meaningful text is present
-   Whether the message contains links
-   Whether it references media
-   Whether it is a reply or part of a sequence
-   Possible material type
-   Whether additional context may be needed

These fields are enrichment data. They must not change the original
message.

### 4.3 Topic discovery and taxonomy management

The final topic list is intentionally **not fixed yet**.

Proposed procedure:

1.  Analyze the collection, or a representative sample if a full pass is
    impractical.
2.  Identify recurring religious subjects, concepts, and themes.
3.  Generate a proposed hierarchy of main topics and subtopics.
4.  Identify likely duplicates, overlaps, and ambiguous boundaries.
5.  Present the proposal for discussion and editing.
6.  Allow the editor to add, rename, merge, deactivate, or reorganize
    topics.
7.  Approve a taxonomy version for use in message classification.

AI may later suggest a new topic when a message does not fit the
approved taxonomy. Such suggestions should enter a topic-review queue
rather than automatically changing the approved taxonomy.

Topic changes should be versioned or audited so that the system can
explain which taxonomy was used for a particular classification.

### 4.4 AI message classification

For each message, the AI should be able to propose:

-   One or more religious subjects
-   Main topic and optional subtopics, once the taxonomy design is
    agreed
-   Material type
-   A concise explanation supporting the classification
-   A confidence estimate
-   Whether the message needs human attention
-   Whether further investigation is recommended

A message may have multiple religious subjects. The exact rules for
primary versus secondary topics remain to be agreed.

**Confidence note:** AI confidence is an estimate to help prioritize
review, not proof that a classification is correct. It should not
replace human approval.

### 4.5 Editorial review dashboard

The review interface is expected to be a table with inline editing.

Potential table columns:

  Column            Purpose
  ----------------- ------------------------------------------
  Message ID        Identify the source message
  Date              Show original publication date
  Text preview      Read the Arabic message
  Material type     Show the AI proposal
  Proposed topics   Show AI topic suggestions
  Explanation       Explain why AI suggested the topics
  Confidence        Help prioritize review
  Review status     Show pending, approved, or needs changes
  Follow-up flag    Identify deferred research items

Expected editor actions:

-   Approve the suggested classification
-   Edit topics or material type
-   Reject an incorrect suggestion
-   Mark a message for later investigation
-   Open the original message and its available media
-   View reply/context references where available
-   Filter and bulk-select records

Bulk approval may be useful, but should be designed carefully. The exact
bulk-action rules are still to be decided.

### 4.6 Follow-up investigation queue

Some messages need more work than initial text classification. The
system should preserve them in a dedicated queue.

#### YouTube recommendations

Initial processing:

-   Identify and preserve the original message ID and date.
-   Extract the video URL, if present.
-   Mark the item as requiring later YouTube analysis.

Later processing may inspect available video metadata, transcript, or
content, subject to access, availability, and applicable service
restrictions. The system should retain the source message link/reference
so the recommendation can be traced back to the Sheikh's original
message.

#### Book recommendations

Initial processing:

-   Identify a possible book title, author, and any bibliographic clues.
-   Preserve the source message ID and date.
-   Mark the item for context retrieval and book research.

Later processing:

-   Use the original Telegram context, if API access and permissions
    allow it, to understand why the book was recommended.
-   Search the Shamela library at https://shamela.ws/ where relevant.
-   Record bibliographic details and evidence, distinguishing confirmed
    information from AI guesses.
-   Preserve links and references to the source message and research
    material.

A Shamela match should not be assumed to be correct solely because the
title is similar. Matching should consider author and other available
bibliographic details.

#### Voice messages

For the initial version:

-   Preserve message ID and date.
-   Preserve the media reference and whether the file is available.
-   Mark the message for possible future transcription and analysis.
-   Do not require transcription during the initial processing phase.

Transcription can be considered later as a separate workflow.

#### Follow-up statuses

Possible statuses include:

-   Not required
-   Pending
-   In progress
-   Waiting for external access
-   Completed
-   Unable to complete

The final status list can be refined during detailed requirements work.

------------------------------------------------------------------------

## 5. Data model (conceptual)

The following is a logical model, not a final database schema.

### 5.1 Message

Represents the immutable imported source message.

Possible fields:

-   Internal database ID
-   Source platform
-   Source message ID
-   Sender
-   Original date
-   Original text
-   Original message type
-   Reply-to source message ID
-   Original raw JSON
-   Import batch ID
-   Created/imported timestamp

### 5.2 Message link

Stores links associated with a message.

Possible fields:

-   Message ID
-   URL
-   Link type, if identified
-   Extracted title or metadata, if available

### 5.3 Media asset

Stores references and metadata for attachments.

Possible fields:

-   Message ID
-   Media type
-   Original relative path/reference
-   Stored asset location
-   Availability status
-   File metadata, where available

The original reference should be preserved even if the actual file is
missing.

### 5.4 Topic

Represents a human-managed religious subject.

Possible fields:

-   Topic ID
-   Name in Arabic
-   Optional alternative names
-   Description
-   Parent topic ID
-   Active/inactive status
-   Taxonomy version

The final language and naming conventions for topic labels are still to
be decided.

### 5.5 AI classification run

Represents one AI analysis attempt.

Possible fields:

-   Run ID
-   Message ID
-   Model/provider identifier
-   Prompt or configuration version
-   Proposed material type
-   Proposed topics
-   Explanation
-   Confidence estimate
-   Analysis timestamp
-   Processing status

### 5.6 Approved classification

Represents the editor-approved result, separately from AI output.

Possible fields:

-   Message ID
-   Approved material type
-   Approved topic relationships
-   Review status
-   Reviewer/editor identifier, if applicable
-   Approval timestamp
-   Last modified timestamp

### 5.7 Review and audit history

Records editorial decisions and later edits.

Possible fields:

-   Message ID
-   Previous value
-   New value
-   Action type
-   Timestamp
-   Editor identifier, if applicable
-   Related AI run ID

### 5.8 Follow-up item

Represents deferred investigation work.

Possible fields:

-   Message ID
-   Follow-up type (YouTube, book, voice message, or other)
-   Reason
-   Extracted reference or URL
-   Status
-   Research notes
-   Result references
-   Last updated timestamp

------------------------------------------------------------------------

## 6. Proposed end-to-end procedure

### Phase 1 --- Import and verify

1.  Upload the JSON export and available media.
2.  Validate and import the messages.
3.  Check message counts, duplicates, dates, and missing media.
4.  Confirm that original content can be retrieved correctly.

**Output:** A preserved, searchable source collection.

### Phase 2 --- Explore the collection

1.  Analyze the distribution of message types and dates.
2.  Identify recurring religious themes.
3.  Review examples of short, long, linked, reply, and media messages.
4.  Identify messages that need surrounding context.

**Output:** A collection analysis and proposed topic taxonomy.

### Phase 3 --- Agree on the taxonomy

1.  Review AI-proposed topics.
2.  Merge duplicates and clarify overlapping topics.
3.  Add or rename topics.
4.  Agree on the hierarchy and classification rules.
5.  Approve a taxonomy version.

**Output:** An editor-approved initial taxonomy.

### Phase 4 --- Classify messages

1.  Run AI classification in manageable batches.
2.  Store each AI run separately.
3.  Save proposed topics, material type, explanation, and confidence.
4.  Flag uncertain or context-dependent messages.
5.  Create follow-up items for relevant recommendations and voice
    messages.

**Output:** AI classification proposals and a follow-up queue.

### Phase 5 --- Human review

1.  Open the review table.
2.  Filter by pending status, topic, confidence, date, or material type.
3.  Inspect the Arabic text and AI explanation.
4.  Approve or edit classifications.
5.  Preserve the decision and its audit history.

**Output:** Approved and corrected classifications.

### Phase 6 --- Public publishing

1.  Expose approved records through a public API.
2.  Display original Arabic text and relevant metadata.
3.  Enable topic, date, and material-type filters.
4.  Add Arabic text search.
5.  Provide links to related messages.
6.  Keep unapproved and internal research information out of public
    responses.

**Output:** A public religious-message library.

### Phase 7 --- Later enrichment

1.  Configure Telegram API access if required and permitted.
2.  Retrieve additional context for selected messages.
3.  Investigate book recommendations using Shamela and other suitable
    sources.
4.  Analyze selected YouTube recommendations.
5.  Consider voice transcription in a later phase.

**Output:** Enriched records linked to their original messages.

------------------------------------------------------------------------

## 7. Public website architecture and features

The public website does not require visitor authentication.

### Main discovery features

-   Browse religious topics and subtopics
-   Search Arabic message text
-   Filter by publication date or date range
-   Filter by material type
-   Open a message detail page
-   Browse other messages under the same topic
-   Discover semantically related messages, if implemented and validated
-   View available images and supported media

### Message detail page

Proposed information:

-   Original Arabic text
-   Original publication date
-   Sender/author
-   Approved religious topics
-   Material type
-   Available media and links
-   Related messages

AI-generated summaries are not part of the initial agreed public feature
set. They can be considered later.

### Arabic interface

The source content is Arabic. The public interface should support Arabic
text and right-to-left layout. Whether the interface should also support
English remains undecided.

------------------------------------------------------------------------

## 8. Security and access boundaries

The public website and editorial tools have different access
requirements.

### Public area

-   No visitor account required.
-   Read-only access to published, approved content.
-   No access to internal review notes, AI run details, or unpublished
    records.

### Editorial area

The classification dashboard can modify topics, approve messages, and
manage research tasks. It therefore needs protection.

A private admin dashboard with authentication is the current
architectural recommendation, but the user has not yet confirmed the
access model.

Other security considerations:

-   Keep API keys and AI credentials on the server, never in public
    browser code.
-   Restrict Telegram credentials to the access actually needed.
-   Keep backups of source data and database records.
-   Log important editorial changes.
-   Validate uploaded files and imported URLs.
-   Apply rate limits to public search and API endpoints as appropriate.

------------------------------------------------------------------------

## 9. AI reliability and quality controls

Religious content requires particular care. The AI should organize and
describe the Sheikh's messages, not silently present its own
interpretation as the Sheikh's position.

Recommended controls:

1.  Preserve the original Arabic text.
2.  Keep AI-generated explanations clearly identified as AI output.
3.  Require human approval before publication of classifications.
4.  Store the AI model and configuration version for each run.
5.  Flag ambiguous, short, or context-dependent messages.
6.  Use reply relationships and surrounding messages when useful and
    available.
7.  Do not invent book details, video content, quotations, or source
    references.
8.  Distinguish verified research findings from unverified suggestions.
9.  Preserve previous approved classifications when AI is rerun.
10. Allow editors to correct approved records later.

AI confidence should be treated as a review aid, not as a guarantee of
correctness.

------------------------------------------------------------------------

## 10. Operational considerations

### Batch processing

For 5,000--50,000 messages, classification should run in batches rather
than as one long request. The processing system should support:

-   Progress tracking
-   Retry after temporary failures
-   Failed-message reporting
-   Cost and usage monitoring
-   Reprocessing selected messages
-   Avoiding duplicate work
-   Resuming interrupted batches

### Search

Arabic search needs deliberate handling of Arabic orthography. The
system should preserve original text and may build a separate search
representation to improve matching across common spelling variations.
Search normalization rules should be tested against real messages before
being finalized.

### Related messages

Related-message discovery can use two complementary approaches:

-   **Topic-based:** Messages share one or more approved topics.
-   **Semantic:** Messages have similar meaning even if their assigned
    topics differ.

Semantic similarity should be presented as a discovery aid, not as proof
that two messages express the same ruling or meaning.

### Backups and recovery

Back up:

-   Original JSON exports
-   Available media files
-   Database records
-   Approved topic taxonomy
-   Editorial decisions and audit history
-   Research results and references

A restore procedure should be tested before the public launch.

------------------------------------------------------------------------

## 11. Decisions still open

The following points have not yet been confirmed and should not be
treated as final implementation requirements.

  -----------------------------------------------------------------------
  Area                                Open question
  ----------------------------------- -----------------------------------
  Taxonomy                            Final topics and hierarchy will be
                                      decided after collection analysis

  Topic assignment                    Whether each message must have one
                                      primary topic or can have multiple
                                      equal topics

  Admin access                        Authentication method and who can
                                      use the editorial dashboard

  Telegram                            API setup, permissions, and exact
                                      historical retrieval capabilities

  Media                               Which media types will be stored
                                      and served in the first release

  YouTube                             Exact analysis depth and which
                                      metadata/transcript sources are
                                      available

  Books                               Research fields, matching
                                      confidence, and source-priority
                                      rules

  Voice                               Future transcription approach and
                                      review process

  Website language                    Arabic-only interface or Arabic and
                                      English interface

  Search                              Exact Arabic normalization and
                                      ranking behavior

  Related content                     Whether semantic similarity belongs
                                      in the first release

  Bulk review                         Which bulk approval and editing
                                      actions are permitted

  Technology stack                    Frontend, backend, database, AI
                                      provider, hosting, and deployment
                                      choices
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 12. Suggested implementation stages

A practical delivery sequence is:

### Stage 1 --- Data foundation

-   Inspect real JSON files and media.
-   Define import validation.
-   Create the initial database model.
-   Import and verify the collection.

### Stage 2 --- Topic discovery

-   Analyze the message collection.
-   Produce a proposed taxonomy.
-   Review and approve the taxonomy with the editor.

### Stage 3 --- Classification and editorial tools

-   Implement AI batch processing.
-   Store AI suggestions and explanations.
-   Build the review table.
-   Implement topic management and audit history.
-   Implement the follow-up queue.

### Stage 4 --- Public website

-   Build public message pages.
-   Add Arabic search and filters.
-   Add topic navigation and related messages.
-   Enforce publication of approved content only.

### Stage 5 --- Deferred enrichment

-   Configure Telegram API access where permitted.
-   Investigate book recommendations and their context.
-   Analyze selected YouTube recommendations.
-   Evaluate voice transcription as a separate feature.

The stages can be adjusted after inspecting the actual export and
confirming the technical constraints.

------------------------------------------------------------------------

## 13. Summary

The proposed platform is an editorially controlled pipeline that
transforms a large Arabic religious-message archive into a structured
public library.

Its central workflow is:

**Import → Preserve → Explore → Propose topics → Agree on taxonomy →
Classify → Human review → Approve → Publish → Enrich later**

The most important architectural decision is to keep original source
data, AI suggestions, approved classifications, and deferred research
records separate. This protects the integrity of the Sheikh's original
material, makes AI output reviewable, and allows the system to grow
without losing editorial decisions.

**This document describes the proposed procedure and logical
architecture. It does not authorize implementation or settle the open
decisions listed above.**
