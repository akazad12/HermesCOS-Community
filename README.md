# HermesCOS Community Edition

HermesCOS Community is a local, single-user dashboard for planning, questions, product lookup and notes. It ships with a fictional dataset. The server holds session changes in memory and starts with a new unlock code each time.

Run from this directory with Python 3.12 or newer. If the system Python is older, use the matching versioned command such as `python3.12`.

```sh
python3 -m hermes_community
```

Open the loopback address printed in your terminal and enter that session's unlock code. See [installation and configuration](docs/INSTALL.md) for local Ollama and the test commands.

| Feature | What ships |
| --- | --- |
| Dashboard | Responsive pages for Assistant, Calendar, Beauty, HealthBridge and Knowledge |
| Hermes Assistant | Deterministic answers and search over demo state. Optional prompt-only requests to local Ollama |
| Beauty Center | Demo catalog, manual lookup and browser-side barcode decoding from an image |
| HealthBridge | Synthetic source with consent, provenance, duplicate suppression and purge |
| Calendar | Synthetic add, edit and cancellation with before-and-after review and one-time approval |
| Knowledge and memory | Explicit note saving, keyword lookup and deletion during the session |

The export models integration boundaries without a production receiver, Apple Health or EventKit access, durable personal storage, cloud inference or an OpenAI API connector. The Ollama request contract and barcode decoder were tested with fixtures. Actual local model responses, browser image decoding and physical-device use remain unverified.

See [architecture](docs/ARCHITECTURE.md), [security](SECURITY.md) and the [export audit](docs/AUDIT.md). This repository is prepared for local review in GitHub Desktop. Licensed under [Apache License 2.0](LICENSE). Publication is pending owner approval.
