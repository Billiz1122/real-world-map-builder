"""Check source sidecars before a reconstruction and carry credit into the result."""
import hashlib
import json


def carry(files, out, uses):
    credits = []
    for source in files:
        sidecar = source.parent / "CREDITS.json"
        if not sidecar.is_file():
            continue
        doc = json.loads(sidecar.read_text(encoding="utf8"))
        if isinstance(doc, dict) and "permissions" in doc:
            if not doc.get("complete") or not all(doc["permissions"].get(k) for k in uses):
                raise ValueError("Incomplete capture or unsupported use")
        rows = doc if isinstance(doc, list) else doc["photos"]
        matches = [row for row in rows if row["file"] == source.name]
        if len(matches) != 1:
            raise ValueError("Check source credits for " + source.name)
        row = matches[0]
        if "sha256" in row and row["sha256"] != hashlib.sha256(source.read_bytes()).hexdigest():
            raise ValueError("Source changed since review")
        credits.append(row)
    if credits:
        (out / "CREDITS.json").write_text(json.dumps(credits, indent=2), encoding="utf8")
