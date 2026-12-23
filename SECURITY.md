# Security

This is a development-oriented, single-owner demo. Keep it on loopback and use fictional input. Avoid proxying it or deploying it as a public service. Its Python HTTP server, ephemeral bearer and in-memory state are sized for local use.

The browser sends authorization explicitly and stores the unlock code only in page memory. The server validates Host, authenticates API access and checks Origin for writes. It disables request logging and caching, restricts executable assets with Content Security Policy, and serves no arbitrary files. Calendar confirmation expires after five minutes and is consumed once. Text responses render as text. The optional model adapter trusts the operator-controlled local Ollama service and sends the submitted prompt only.

Before public release, choose a private vulnerability reporting channel and publish it here. For an issue found during review, send the maintainer a private description and a synthetic reproduction. Keep secrets, health records, addresses and logs out of issue reports.
