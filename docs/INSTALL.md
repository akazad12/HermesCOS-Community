# Install and configure

1. Open a terminal in the repository root. Check `python3 --version` for Python 3.12 or newer. If it is older, substitute `python3.12` or your installed compatible interpreter in the commands below.
2. Run `python3 -m hermes_community`. Add `--port 8766` if the default port is occupied.
3. Open the loopback URL on the same computer. Enter the temporary code printed beside it. Keep the code in your terminal.
4. Stop with Control+C. Starting again restores the fictional fixtures and generates a new code.

The layout adapts to smaller screens. The development server binds to loopback and is intended for same-device use. Use browser responsive view to inspect a phone-sized layout. Physical iPhone access would require a separately designed and reviewed private transport.

## Optional local model

The default Assistant handles calendar and knowledge queries without a model. If you already operate Ollama locally, configure that runtime for local inference only and pick an installed local model. Example invocation using your own model name follows.

```sh
python3 -m hermes_community --ollama-model YOUR_LOCAL_MODEL
```

Check **Send this prompt to local Ollama** for each intended model request. The app sends the entered prompt only. Calendar, health, notes and conversation history are excluded from that payload. The app connects to loopback port 11434. A trusted local model service is required since Community cannot enforce its downstream behavior. Use synthetic input. Cloud model routing and OpenAI API access are outside this export.

## Offline tests

Run in the repository root. No service needs to be running.

```sh
python3 -B -m unittest discover -s tests -v
node --permission --allow-fs-read=. tests/barcode.cjs
node --check hermes_community/web/app.js
python3 -B tools/audit_export.py
```

The barcode test uses Node 22 or newer for permission flags. Changing the unlock code, creating a service or loading environment files is unnecessary.
