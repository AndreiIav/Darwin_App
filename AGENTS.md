# Working agreement for Codex

## Collaboration
- Follow the approved workflow and its approval checkpoints.
- Explain significant design decisions in understandable language.
- Prefer simple, maintainable solutions; avoid unnecessary abstractions.
- Do not assume prior chat threads are available.

## Planning and scope
- Exploration and planning are read-only unless explicitly approved.
- Present trade-offs and risks for significant decisions.
- Break larger changes into independently testable tasks.
- Wait for explicit approval before implementation.
- Implement only the approved task; do not advance automatically.

## Implementation and verification
- Follow repository conventions and approved architecture.
- Do not change unrelated files or add dependencies without approval.
- Add or update appropriate tests; run relevant checks.
- Report what passed, failed, or could not be run and why.
- Explain how the user can manually verify the behavior.

## Python environment
- Read README.md before Python setup, execution or testing.
- Reuse the project's virtual environment if it exists.
- Never install project dependencies into global Python.
- If .venv is missing, ask before creating it or installing dependencies.
- Use the virtual environment's interpreter for scripts and tests.
- Do not add, upgrade or remove dependencies without approval.

## Context and documentation
- Read README.md and docs/PROJECT_CONTEXT.md when they exist.
- Read [docs/plans/IMPROVEMENTS.md](docs/plans/IMPROVEMENTS.md) for review findings and progress; refer to its stable improvement IDs when planning or reporting work.
- For ongoing work, read the relevant approved plan in docs/plans/.
- Verify documentation against the current source and Git status.
- Propose material updates to context documents for review.

## Git, security and safety
- Never stage, commit, push, merge, rebase or tag without permission.
- Never modify a remote repository or use destructive Git commands
without explicit approval.
- Never access or modify secrets unless expressly authorized.
- Ask before migrations, destructive operations or dependency changes.
- Stop after implementation for human review.
