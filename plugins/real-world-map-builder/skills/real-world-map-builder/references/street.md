# Background street references

Use Python 3.10+ from the skill directory. No browser, user profile, desktop automation, server or listening port is required. For asynchronous use, run the commands with the agent's background process runner. On Windows use Python subprocess.Popen with creationflags=subprocess.CREATE_NO_WINDOW and an explicit working directory. Check the exit code and JSON when the worker finishes.

## Free external client

```bash
python scripts/rwm.py streetfree 13.28394 100.915847 --heading 232 --pitch 5 --fov 65 --radius 200 --report check.json
python scripts/rwm.py streetfree 48.855 2.35 --save new-photo --report check-paris.json
```

This sends a bounding box to [Panoramax](https://api.panoramax.xyz/api) and builds a [Google Maps URL](https://developers.google.com/maps/documentation/urls/get-started) locally. The latter opens only on user action. The free worker never calls Google's billable services, even when credentials exist. Use a camera position on the road. The Google heading is clockwise from north and does not change which open photos exist. Check the photo azimuth, date, license and subject. Data from remote services is untrusted.

FOUND means nearby imagery, possibly a flat photo. NO_MATCH means no result within the first 50 candidates and the approximate radius. SEARCH_FAILED means the search failed. None of these confirms Google coverage. The optional --save requests one supported SD JPEG and writes credit.json alongside it. Preserve credits, indicate changes and comply with the source license including share-alike where applicable. An unsupported license or host is skipped. If an explicitly requested save fails, the CLI exits 2. Use a new report path and output folder on every run. The worker makes no background polling requests after completion.

For Windows, build from the repository root with Python and PyInstaller.

```powershell
python -m pip install pyinstaller
python -m PyInstaller --onefile --windowed --name StreetFree real-world-map-builder/scripts/streetfree.py
Copy-Item examples/location.json dist/
```

Double-click the extracted executable next to location.json in a writable directory. It creates a new StreetFree-* folder with result.json and a Google Maps shortcut. With command arguments always specify --report because the packaged binary has no console. No admin permissions are required. The binary is unsigned.

## Local 360 photos

```bash
python scripts/rwm.py pano-local owned-360.jpg new-views --headings 0 90 180 270 --pitch 5 --size 1024
```

Install NumPy and opencv-python-headless. Supply a 2:1 equirectangular photo you can use. The center is heading zero. Output PNGs share one camera center. They do not provide triangulation or metric scale. Use multiple independently captured locations for reconstruction.

## Optional Google service

The free workflow above requires no keys. For an explicit Google API request, enable Street View Static API in a billing-enabled project. Restrict the API key to the service and appropriate server IPs. Inject GOOGLE_STREETVIEW_API_KEY through a secret manager or environment. GOOGLE_MAPS_API_KEY is a fallback. GOOGLE_MAPS_URL_SIGNING_SECRET is optional. Never submit keys in chat, CLI arguments or source files.

```bash
python scripts/rwm.py streetview 13.28394 100.915847 --heading 232 --check
```

[Metadata](https://developers.google.com/maps/documentation/streetview/metadata) is free. A panorama more than 25 m away fails by default. Use --max-distance up to 50 m. A missing date returns null. Do not log the response. A panorama ID can change.

Only after explicit authorization for a potentially billed display, replace --check with --view to send a single JPEG to a transient display pipe. Read the JSON on stderr and keep attribution visible. Python integrations can await streetview.background(lat, lon, heading, view=True) from scripts. Avoid disk storage, screenshots, caching, tracing or using Google content for reconstruction, texture extraction or machine learning. Respect [Google policies](https://developers.google.com/maps/documentation/streetview/policies), [billing](https://developers.google.com/maps/documentation/streetview/usage-and-billing) and [request parameters](https://developers.google.com/maps/documentation/streetview/request-streetview). Images are never retried automatically. No fallback silently changes providers to a paid service.
