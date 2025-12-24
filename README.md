# RAGBOT

> A lightweight, portable RAG Agent designed to run everywhere.

**RAGBOT** is an autonomous agent optimized for extreme portability. It is designed to function on low-resource devices and non-standard architectures.
* **Tested Environment:** Xiaomi Redmi Note 7 running [postmarketOS](https://postmarketos.org/).
* **Compatibility:** Successfully overcomes limitations related to **musl libc** and **aarch64** architectures.

## Core

* **LLM API:** Uses [Pollinations.ai](https://gen.pollinations.ai/api/docs) natively (free, no-login), but is built to support any OpenAI-compatible API format.
* **Vectorization:** Uses [embeddings.cpp](https://github.com/xyzhang626/embeddings.cpp) for efficient, local text embedding generation without heavy Python dependencies like PyTorch.
* **Vector Store:** Uses [sqlite-vec](https://github.com/asg017/sqlite-vec) for lightweight, single-file vector storage.

## Memory Architecture

The agent utilizes a multi-layered memory system to balance context relevance and storage efficiency:

### 1. Immediate Context (Short-term)
* Contains the **last 10 messages** of the conversation.
* Passed directly to the LLM as the active context window.

### 2. L0 Memory (Raw History)
* **Storage:** Complete history stored in SQLite.
* **Retrieval:** Compares the embedding of the current user message with past messages.
* **Output:** Retains the **3 best matches** to inject into the context.

### 3. L1 Memory (Rolling Summary)
* **Mechanism:** Triggered every 10 messages.
* **Process:** The oldest block of context is removed and summarized by a small model (merged with the previous summary).
* **Storage:** Stored in a separate table and vectorized.
* **Output:** Only the **single best match** from these summaries is retrieved for context.

### 4. Episodic Memory (Long-term Specific)
* **Trigger:** Explicitly triggered by the LLM when it decides a piece of information is critical.
* **Purpose:** Stores specific facts or "souvenirs" sparsely.
* **Benefit:** Designed to be smaller and **less prone to context poisoning** compared to raw history.



flowchart TD
    Input[User Message] --> Embed[Vectorization]
    Embed --> L0_Search[Search L0: Raw History]
    Embed --> L1_Search[Search L1: Summaries]
    
    L0_Search -->|Top 3 Matches| Context
    L1_Search -->|Top 1 Match| Context
    Immediate[Last 10 msgs] --> Context
    
    Context --> LLM
    LLM -->|Decides to save?| Ep[Long Term Specific DB]
    
    subgraph Maintenance
    Immediate -->|Overflow > 10| Summarizer
    Summarizer -->|Save Summary| L1_DB[(L1 Database)]
    end





Copyright (c) 2025 PancakeAuSucre. Licensed under the GNU GPLv3.