# JOKO AI — Pre-Public Security Audit

This branch is an audit-preparation branch only. It does not change repository visibility, application behavior, or existing development branches.

## Important status

- Keep the repository **Private** until the full-history scan and manual review are complete.
- GitHub Actions is currently blocked by the account spending limit. Do not rely on an Actions workflow for this audit until billing is resolved.
- The initial remote review covered selected files and four branch-head snapshots only. It was not a complete scan of every historical commit.

## 1. Scan every reachable commit and ref locally

Run these commands in PowerShell on a trusted computer. Authenticate to GitHub using Git Credential Manager if prompted; do not paste a PAT into a command or save one in this repository.

```powershell
git clone https://github.com/D400160050/JOKO-AI.git
Set-Location JOKO-AI
git fetch --all --tags --prune

# Install Gitleaks first, then verify the installed version.
gitleaks version

# Scan Git history reachable from all refs. Redaction prevents secret values
# from being printed in the report/terminal.
gitleaks git --log-opts="--all" --redact --report-format=json --report-path="$env:TEMP\joko-gitleaks-history.json" .

# Scan the currently checked-out working tree as a separate pass.
gitleaks dir --redact --report-format=json --report-path="$env:TEMP\joko-gitleaks-working-tree.json" .
```

Install Gitleaks from its official releases: https://github.com/gitleaks/gitleaks/releases

Do not commit either report to this repository. Treat reports as sensitive even when redaction is enabled. If findings appear, share only the rule ID, file path, commit ID, and line number—never the matched value.

## 2. Review likely sensitive material

Check all branches and historical versions for:
- OpenAI, Gemini, Picovoice, Hugging Face, TTS, and other provider credentials.
- GitHub tokens, cloud keys, passwords, private keys, signing keystores, and keystore passwords.
- Personal email addresses, phone numbers, home/work addresses, device identifiers, logs, and screenshots.
- Voice recordings, private datasets, model files, and any personal information in sample data.
- Build logs, workflow artifacts, release assets, and accidentally committed local configuration files.

A credential entered by a user at runtime and encrypted locally with Android Keystore is not the same as a provider secret committed to Git. However, a client-side app cannot safely conceal a shared provider key embedded in its APK.

## 3. If a real credential is found

1. Revoke or rotate it with its provider immediately.
2. Check usage/billing for unexpected activity.
3. Remove the secret from current files and replace it with environment-backed configuration or a backend-held secret.
4. Decide whether history rewriting is required. Rewriting history does not revoke a leaked credential.
5. Coordinate force-pushes with collaborators only after making a backup and obtaining approval.

Do not paste secret values into issues, pull requests, chat, or commit messages.

## 4. Before changing repository visibility

- Complete both Gitleaks scans and investigate every finding.
- Review all branches, tags, releases, Actions artifacts, and Git LFS objects.
- Remove private voice data and personal information from all reachable history, not only the latest commit.
- Review README documentation, license, dependencies, and third-party model/data terms.
- Enable secret scanning and push protection where available.
- Obtain explicit owner approval before changing the repository to Public.

## 5. Current preliminary finding

The inspected Chatterbox bridge reads its bearer token from an environment variable rather than a hard-coded literal. The Android credential-storage classes use Android Keystore. These observations are limited to the inspected revisions and do not establish that the complete Git history is clean.
