# Changelog

All notable changes are listed here (Keep a Changelog style).

## Unreleased

### Added
- US-SSA-E01-S03: local model adapter for Ollama on loopback (seeded, JSON output, proxies ignored); settings refuse non-loopback runtimes.
- US-SSA-E05-S01: response schema with every scene field defined (newer SRS names; controlnet, lora and keyframes as objects) and a contract test against img-engine's `GenerateRequest`.
- US-SSA-E02-S01: `ssa analyze` validates the JSON request (SRS-A contract), normalizes the script text, and answers invalid requests with a failed response and one error code per case (`docs/error-codes.md`).
- Phase 0: project plan, skeleton with guide blocks, and test stubs; no behaviour implemented yet.
