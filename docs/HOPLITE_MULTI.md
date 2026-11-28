# Multi-Hoplite transport (owner-operated)

One Hoplite session has one private GitHub workspace. The official public BTC-Lab repository is the source of reviewed code, not a shared writable agent workspace. The local Windows machine is the transfer hub. The old single-repository launchers continue to work.

## Start
After the reviewed bridge has been merged into official main, run update.bat and hoplite_multi.bat. No new Python dependencies. Register each intended **private** repository once with a unique alias (e.g. math-01, data-01). Enter an HTTPS URL without tokens. Git Credential Manager handles each account locally; the registry contains URLs only, under ignored data/hoplite_review/targets.json. Run only one local bridge instance at a time. Use accounts and services only in accordance with their terms.

Menu:
1. Register a new workspace. Type PRIVATE after checking the destination visibility yourself. The script cannot verify whether a repository is private.
2. Status: see remote branch names and SHAs.
3. Sync selected idle workspaces (or all): fetch official main once, print its exact SHA, and push that same SHA to each selected private main. Never sync a workspace while its agent relies on a changing main. Existing dev branches remain untouched. An unrelated or divergent remote main must be resolved manually; no force push.
4. Collect: paste one alias:branch:sha per line, then blank line. Use the exact branch and SHA reported by the agent. The branch is fetched, checked, retained in a local refs/hoplite/staged namespace and a full incoming-history patch is saved locally. **Nothing is published.** Multiple collections can be batched. A subsequent checkpoint can fast-forward the staged ref.
5. Publish: select source alias, branch and exact SHA. Inspect the complete incoming-history patch locally for credentials, private data, protected outcomes and unsafe changes. The official repo is public. Type PUBLISH only after review. The exact commit is pushed to review/hoplite/<alias>/<branch>, never main. Send the resulting review branch and SHA to the coordinator.
6. Transfer: select the source alias, branch and exact SHA already collected; enter one or more destination aliases. After local review and explicit TRANSFER, the same commit is pushed into shared/<source-alias>/<branch> at the selected private destinations. Their main and development branches are unchanged. Tell each recipient the exact shared branch and SHA; do not assume the agent sees the new branch in an existing checkout.
0. Exit.

For automation by a trusted local operator (still requires confirmations for writes):
```
python hoplite_multi.py sync math-01 data-01
python hoplite_multi.py collect math-01:dev/math-task:<40-hex-SHA>
python hoplite_multi.py transfer math-01 dev/math-task <40-hex-SHA> data-01
python hoplite_multi.py publish math-01 dev/math-task <40-hex-SHA>
```

No arbitrary remote shell, checkout, merge, automatic execution, force push or public publication without an explicit local confirmation. Network operations are serial; each failure is reported and successful targets are not rolled back. Keep staged refs and agent workspaces until review and integration are complete. A new private repository receives a new alias, even for a continuation of the same task. Workspace aliases are independent of durable task IDs.

## Safety and limitations
- Full incoming commit history can contain sensitive material even when the final diff does not. The path guard is intentionally incomplete and cannot detect secrets in source or prose, or determine whether a result is protected. Review the complete patch and destination before publication or transfer. Blocked paths need separate manual review. No tokens, local datasets, ledger vaults or owner-key files in agent repositories. Do not upload a local worktree, Git credential storage, or a private mailbox.
- The transport does not itself merge scientific components, resolve dependencies, grant workspace access, create accounts, or coordinate simultaneous edits. Shared branches are explicit immutable SHA inputs; no automatic fan-out of unreviewed work.
- Keep the existing scientific restrictions. Independent verification must not see another agent's conclusions unless the assignment specifically requires a non-blind review. Transfer only what the receiving task needs.
- Tests exercise local Git histories and mocked network operations on Linux/Windows; real GitHub authentication and the actual user's Windows launcher require an owner smoke check.
