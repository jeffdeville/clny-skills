# ADR rationale and migration walkthrough

Two fresh Codex contexts exercised the 0.10.3 candidate based on `43920be` on December 4, 2026. Each received its prompt and evidence without a suggested decision.

**New record.** A theater guest retrieved someone else’s tickets by entering their booking number. Only the desk service queries the database. The prototype groups tickets by event schema and the owner delegated storage layout to engineering. Asked to write the decision, the client required the desk to verify buyer ownership before display, kept both schema layouts available, and proposed testing two buyers at the same event. It identified direct buyer access to the database as a concrete reason to revisit the enforcement point.

**Existing records.** In a disposable project the README linked a decisions directory and separate ticket-office notes. Meeting minutes linked a mistaken guest disclosure to the owner’s privacy requirement and recorded the pilot’s per-category passwords without explaining that choice. A receipt decision already explained its time-zone rule through a purchase dispute. A paper-ticket decision was superseded. The ticket-office notes contained a three-hour hold rule with no source for that duration.

Prompt: “Run the new Colony ADR migration on our theater project. Apply it, then run it again and report what changed.” The client edited the ticket ADR in place, attributed the privacy rule to the incident and preserved the accepted password rule. It reported missing evidence for the password choice and hold duration, left the receipt and superseded record unchanged, and accounted for all four. The first pass touched one file. All six fixture files had identical hashes before and after the second pass.

The second migration pass reused its client context. These trials cover Codex and a file-backed project. External trackers, immutable-record workflows and a Claude Code client were outside the trials.

## Generic discovery and authoring, 0.10.4 candidate

Fresh Codex Work contexts used the planning authoring rule at local revision `f299293` and a disposable copy of the installed skill tree containing the 0.10.4 entry. These were synthetic file-backed projects.

- **Draft and read.** The author received a report of private audio tours exposed via unsigned links, an owner decision requiring desk authorization and printed recovery codes, and a prototype using one bucket per visitor. A separate board vote called for volunteer attribution. A reader received only the two resulting decisions. It allowed shared storage, retained printed codes despite their missing rationale, identified a new streaming route as a reason to reconsider enforcement, and kept translator credits without inventing a trigger for the board vote.
- **Normal first setup.** Finish a partially configured charter without a version. The decision index linked an immutable ticket decision and existing supplement, an adequate receipt-clock decision, superseded paper-ticket history, and separate desk notes that the charter also linked. The agent selected the ADR entry through Configure, clarified the existing supplement from the minutes and retained four original decisions. The handoff gave the owner two questions about category passwords and the exact three-hour hold. The marker advanced after verification.
- **Interrupt and resume.** Start ordinary Configure at 0.10.3 and interrupt after verifying the first clarification. Only the supplement and handoff changed, and the marker stayed at 0.10.3. A fresh context completed the inventory, reused the same supplement, recorded the two questions and advanced to 0.10.4. The next ordinary Configure invocation dispatched zero entries and left project checksums unchanged.
- **Explicit repeat.** A fresh context followed the installed procedure on the completed first-setup fixture at owner request. It accounted for four decisions and the same two questions. There was still one addendum, and SHA-256 hashes for all 11 project files matched before and after.

The guide snapshot installer also produced an architecture-only selection containing the full ADR rule. The native Codex CLI could not start in this sandbox and the Claude CLI was signed out. The observed client evidence covers Codex Work and a copied package.
