# User guide

This guide covers the farmer app and the operator dashboard.

## Start

1. Install Python 3.12 or 3.14. Python 3.11 and 3.13 also work. Python 3.15 is too new for one required package.
2. Windows: double-click `start.bat`. macOS: double-click `start.command`. Linux: run `./start.sh`.
3. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).
4. Keep the start window open. Close it or press Ctrl+C to stop both services.

## Farmer app

The farmer app is the default page.

### Sign in

- **Open the demo farm** signs in the local demo farmer and loads sample fields. This button appears only when the app is running on the same computer. Sample data is marked once on the home screen.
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

Choose one way to check: use the last saved reading, type a new reading, import a CSV, or take a photo. Then press **Get the answer**.

Readings use farmer units: soil moisture and humidity in %, temperature in °C, rain in mm. The blank CSV uses the same units. Common names such as `temp`, `rh` and `rain` are accepted.

Every check still goes through the existing Edge/Cloud placement engine. The farmer app uses the ML strategy automatically. The answer uses only the workload result. Disease results are suggestions, not diagnoses, and the leaf model covers pepper, potato and tomato only. Ask an agriculture expert before acting on a leaf result.

Sample photos are labelled as sample data. The leaf check is only available for pepper, potato and tomato. For any other crop, the app explains that the leaf check is not available.

Use a clear photo of a single leaf. If the photo is a person, vehicle, document, wall, screenshot, blank image or another object, the app rejects it and asks for a leaf photo. It does not give a disease result for that photo.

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

{"moisture": 17, "temperature": 29.5, "humidity": 60, "rainfall": 0}
```

Moisture is a percent, matching the farmer screens. The API also accepts a fraction such as `0.17` and treats it as 17%. Temperature is °C, humidity is %, and rain is mm. The token is shown once. A device can write only to its own field.

## Operator dashboard

Open [http://127.0.0.1:8000/operator](http://127.0.0.1:8000/operator).

Sign in with the operator account (`operator` / `operator-demo` on a local demo) or with the API token from `.env`. Farmer accounts cannot open this view. After signing in with the operator username, use **Change password** to set a private password. Demo accounts stop working when the app is opened beyond this computer, unless `ALLOW_DEMO_ACCOUNTS=1` is set.

The operator dashboard keeps strategy selection, confirmation, dataset tools, charts and the guided demo for the defence panel.

## Other devices

See the README section **Let other people reach the app**.
