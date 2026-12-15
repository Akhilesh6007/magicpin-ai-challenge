# Development roadmap
1. Requirements and initialization (complete with a Python 3.11 environment blocker).
2. Dataset processing and exact context schemas (complete for organizer dataset).
3. Backend routes and contract validation (foundation slice complete).
4. SQLite persistence and versioned context management (foundation slice complete).
5. Composer, provider abstraction, prompts and structured retrieval.
6. Trigger ranking, consent and engagement.
7. Conversation persistence, auto-replies and intent handoff.
8. Security, grounding validation and reliability.
9. Official judge simulation, evaluation and optimization.
10. Public deployment and final submission after acceptance.

Risks: Python 3.11 availability blocks target-runtime verification; provider latency
requires deadlines and validated fallback; duplicate requests require transactional
unique keys; prompt injection requires data/instruction separation and grounding checks;
SQLite contention requires short transactions and measured concurrency. Deployment
needs persistent storage decisions before using SQLite. No deployment or remote writes
are authorized. AI composition and engagement behavior remain deferred to later phases.
