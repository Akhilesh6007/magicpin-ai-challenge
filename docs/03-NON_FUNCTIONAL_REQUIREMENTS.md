# Non-functional requirements
Target Python 3.11, modular single-service FastAPI and SQLite; deterministic tests,
provider abstraction and no network calls during import. Request deadline configuration
defaults to 25 seconds and provider timeout to 8 seconds; enforcement is planned.
Keep payloads and credentials out of logs. Validate isolation and atomicity in Phase 4.
Testing strategy: foundation integration tests now; schema contracts Phase 2/3,
concurrency and persistence Phase 4, grounding Phase 5, policy tests Phase 8,
judge simulation and latency evaluation Phase 9. No performance claims yet.
