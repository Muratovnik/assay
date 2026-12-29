# Find missing reviews of changed plans

Use this local diagnostic in a project that assigns a review to each new
or revised Markdown plan. The receiving project chooses the folder, commits,
jobs and session independently. Run the check even if the author reports no
reviews. It does not infer a review requirement from a chat message.

1. [Enable local observations](hooks.md#track-a-local-review) for both the
   hook and the check. Give each plan a fresh job ID. Use a fresh assignment
   after a revision, a gap in observation or a change of trust.
2. Save the receiver's inputs outside the candidate. Replace both example
   commit IDs with full IDs from the local repository.

   ```json
   {
     "repository": "/work/project",
     "plans": "docs/plans",
     "base": "1234567890123456789012345678901234567890",
     "candidate": "abcdef1234567890abcdef1234567890abcdef12",
     "session_id": "session-7",
     "job_id": {"docs/plans/example.md": "job1"}
   }
   ```

3. From a trusted Assay installation run
   `python -I -B hooks/runtime/cli.py review-status --client codex --input /work/receiver.json`.
   Use `--client claude` for Claude Code. A single plan also accepts a
   string for `job_id`. An empty map exposes assignments that were missed.
4. Read each path and reason. The check compares the exact UTF-8 bytes
   in the candidate commit with the document sent in the launch. Moving
   a file into the folder or renaming one creates a new expectation.
   The working copy, deleted files and author-supplied verdicts cannot
   supply a review. Keep the receiver's rule current if the folder moves.

| Result | Meaning |
| --- | --- |
| `not_applicable` (0) | No matching change. |
| `observed` (0) | A local return matched every assignment. Read each `open` list, including questions. |
| `unknown` (2) | At least one record or input could not be established. A null list means the notices are unknown. |

Exit codes describe delivery diagnostics only. The local store is writable.
No status here certifies an independent review or approves a change.
Do not upload the store or make this command a required remote check.
Read the original report by job and notice ID. Check each qualification
against the evidence and the actual revised answer. A corrected caption
can still leave an unsupported generalization in place. Retain the issue
until the receiving project can verify a correction, a narrower claim,
an applicable exception or the owner's change of requirement.
