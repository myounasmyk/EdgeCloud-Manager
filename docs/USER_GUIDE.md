# User guide

This guide covers the farmer app and the operator dashboard.

## Start

1. Install Python 3.11 or newer.
2. Windows: double-click `start.bat`. macOS: double-click `start.command`. Linux: run `./start.sh`.
3. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).
4. Keep the start window open. Close it or press Ctrl+C to stop both services.

## Farmer app

The farmer app is the default page.

### Sign in

- **Open demo farm** signs in the local demo farmer and loads sample fields. Sample data is marked on screen.
- **Create account** makes a private farm for that username.
- **Sign in** opens an existing farmer account.

Demo farmer for a presentation: username `demo`, password `demo-farm`.

### First setup

A new farmer adds a farm name, location, first field and crop. Fields can be added, edited or removed later.

### Home

Home shows the farm, each field’s latest reading, and alerts that still need attention. Mark an alert handled when it has been dealt with.

### Checks

Choose a field, then ask a farm question:

- Do I need to water my field?
- What's the weather on my farm?
- Is my crop sick?
- How is my field from above?
- How is my farm doing?

You can type readings, import a CSV, or take/upload a photo. A template CSV is available from the check screen. Common names such as `temp`, `rh` and `rain` are accepted.

Every check still goes through the existing Edge/Cloud placement engine. The farmer app uses the ML strategy automatically. The answer uses only the workload result. Disease results are suggestions, not diagnoses, and the leaf model covers pepper, potato and tomato only. Ask an agriculture expert before acting on a leaf result.

If you tick **Use sample data**, the app uses the shipped public samples and labels them as sample data.

### History and report

History lists past checks. Open the printable report for a field to print it or save it as a PDF from the browser.

### Settings

Change language (English or Urdu), units, and display name. Urdu uses a right-to-left layout.

### Sensor readings

In Settings, create a sensor token for a field. A device can then send:

```http
POST /api/sensor/readings
X-Device-Token: <token>
Content-Type: application/json

{"moisture": 0.17, "temperature": 29.5, "humidity": 60, "rainfall": 0}
```

The token is shown once. A device can write only to its own field.

## Operator dashboard

Open [http://127.0.0.1:8000/operator](http://127.0.0.1:8000/operator).

Sign in with the operator account (`operator` / `operator-demo` on a local demo) or with the API token from `.env`. Farmer accounts cannot open this view.

The operator dashboard keeps strategy selection, confirmation, dataset tools, charts and the guided demo for the defence panel.

## Other devices

See the README section **Let other people reach the app**.
