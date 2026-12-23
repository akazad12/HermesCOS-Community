# Sanitization and security audit

## Scope and inventory

The export contains the paths in [the explicit allowlist](../tools/export-allowlist.txt). The only extracted production-family source is the standalone barcode validation and decoder slice from `packages/dashboard/src/cos_dashboard/assets/care-media.js`. The extraction retains no photo storage, uploads or product integrations. The remaining source and documents were authored for this export. No production folder was copied wholesale. No binary assets, screenshots, archives, dotfiles from a production installation or prior Git history were included.

The file allowlist excludes personal health records, real calendar events, conversations and memories, credentials, keys, authentication tokens, certificates, device and Tailscale identifiers, environment-specific network settings, absolute personal paths, databases, snapshots, logs, backups, recovery artifacts and service controls. Fixture products, observations and events are fictional. The only literal IP is generic loopback.

## Verification

| Check | Result |
| --- | --- |
| Gitleaks 8.30.1 directory scan, built-in rules and redacted output | Passed |
| Allowlist and UTF-8 checks | Passed, 23 files |
| Personal-information patterns across file contents | Passed for personal paths, email patterns, non-loopback IPv4, Tailscale suffixes, UUIDs and credential markers |
| File metadata | Verified no symlinks or exported extended attributes |
| Dependency manifest and static Python import inventory | Zero third-party runtime dependencies. JavaScript uses browser APIs without downloaded packages |
| Python 3.12.16 synthetic tests | 8 passed, including HTTP routing/authentication, state changes and local model payload shape |
| Node 24 synthetic barcode checks | 6 assertions passed |
| Browser JavaScript syntax check | Passed |

Tests inject HTTP input and capture output in memory. Socket and DNS creation are blocked inside Python tests, local model traffic is mocked, and Node barcode checks use synthetic canvas data. These checks make no requests to live services.

## Remaining limits

Pattern scanning and review cannot prove that no sensitive material exists. The audit covers this local export and does not certify the operating system, Python, browser, optional Ollama service or future additions. There are no third-party runtime packages to check against a package vulnerability database. Runtime patch status remains an installation concern.

Physical-device UI, real camera photos and local model inference remain unverified. The app's responsive layout is included for review. Calendar and HealthBridge are synthetic and have no native permissions or live service connectivity. Production-grade network exposure and encrypted durable storage are outside this release. Apache License 2.0 has been adopted locally. Public redistribution still requires owner approval and a rights review for the extracted decoder.
