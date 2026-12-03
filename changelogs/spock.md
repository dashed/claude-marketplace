# Changelog - spock

All notable changes to the spock skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.0] - 2026-12-02

### Added
- Initial addition of the `spock` companion plugin adapted from [leostera/spock](https://github.com/leostera/spock) (`crates/spock/SKILL.md`, MIT `LICENSE` at plugin root, commit `afda2d8`).
- Documents writing, explicit-state and bounded symbolic checking (`spock check`, `--symbolic --depth N`), unbounded inductive proofs (`spock prove`), `expect`-driven suites (`spock test`), and JSONL / Rust runtime trace checking (`spock trace`, `spock_trace`).
- Adds `## When to use spock vs statechart` to route Mermaid statechart + TLA+ diagrams to `statechart` and interactive HTML explainers to `code-walkthrough`.
