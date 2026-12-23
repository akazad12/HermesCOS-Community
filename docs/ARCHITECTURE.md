# Architecture

```mermaid
flowchart LR
  B[Browser] -->|Same-origin requests with session bearer| D[Loopback Dashboard]
  B -->|Selected photo in browser memory| C[Barcode decoder]
  D --> S[In-memory demo services]
  S --> F[Synthetic fixture file]
  D -->|Explicit prompt only| M[Optional local Ollama]
```

The Dashboard serves a fixed allowlist of assets. API requests use a randomly generated session bearer. Writes also check the exact origin. There are no cookies, accounts, automatic jobs or disk-backed application state.

- **Assistant** uses deterministic queries by default. An explicitly selected model call accepts one prompt and returns text. Model output has no connection to tools or calendar mutations.
- **Calendar** stores a proposed before-and-after change with a one-use approval value, expiry and revision. Applying it requires a separate authenticated request. The mock adapter only touches in-process events.
- **HealthBridge** demonstrates the source boundary with a stable fixture source and observation IDs. Consent precedes ingestion, duplicate observations are suppressed by source and ID, and units and provenance remain on the record. Revoking clears observations. A real adapter would still need native HealthKit authorization, secure device pairing, encrypted retry storage, per-type anchors, acknowledgement and deletion propagation, an isolated encrypted store, and its own acceptance.
- **Knowledge and memory** use explicit save, lookup and deletion in an isolated session collection. The same demo Assistant can search it. There is no import, embedding service or persistence layer.
- **Beauty Center** checks a local image or a typed number. The selected photo is decoded in the browser without an upload route. Lookup uses a fictional catalog.

The HTTP handler and domain operations can be exercised with in-memory test doubles. The fixture file is read-only to the app and contains the only bundled data.
