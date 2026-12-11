"""Versioned autonomous images and the evidence used to compare them."""
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from arena import DATA, ROOT

CATALOG = Path(__file__).with_suffix(".json")
USB = DATA / "usb"
OBSERVATIONS = DATA / "competition-runs"
GITHUB = "https://github.com/AdithyaWijewickrama/AProbotix-Perabots"
# The two N16R8 factory images use the same partition table and bootstrap sizes.
ESP_REGIONS = {
    "bootloader.bin": (0x0000, 20096),
    "partitions.bin": (0x8000, 3072),
    "boot_app0.bin": (0xE000, 8192),
    "firmware.bin": (0x10000, None),
}
OUTCOMES = {
    "pass": "Clean finish",
    "incorrect": "Reached END with errors or unverified clues",
    "stopped": "Stopped before END",
}


def read_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def package_parts(build):
    if not build.get("image"):
        raise ValueError("This historical build is available as source.")
    image = (ROOT / "offline-release" / build["image"]).read_bytes()
    if len(image) <= 0x10000 or sha256(image).hexdigest() != build["sha256"]:
        raise ValueError("The local factory image does not match the recorded checksum.")
    return {name: image[address:] if size is None else image[address:address + size]
            for name, (address, size) in ESP_REGIONS.items()}


def bundle(ident):
    build = read_catalog()["builds"][ident]
    parts = package_parts(build)
    manifest = {
        "name": build["name"],
        "source_commit": build["commit"],
        "factory_sha256": build["sha256"],
        "chip": "esp32s3",
        "regions": {name: {"address": hex(ESP_REGIONS[name][0]), "sha256": sha256(data).hexdigest()}
                    for name, data in parts.items()},
    }
    contents = BytesIO()
    with ZipFile(contents, "w", ZIP_DEFLATED) as archive:
        for name, data in parts.items():
            archive.writestr(name, data)
        archive.writestr("manifest.json", json.dumps(manifest, indent=2) + "\n")
        archive.writestr("README.txt",
                         "GuardianBot ESP32-S3 N16R8 autonomous USB package.\n"
                         "Use the matching target in Field Kit > USB firmware.\n"
                         "Write only the four regions at the addresses in manifest.json. "
                         "Preserve calibration in NVS by leaving the other regions intact.\n")
    return contents.getvalue()


def local_evidence(run, kind):
    if not run.get("log") or kind not in ("log", "track.csv"):
        raise FileNotFoundError("That run has no local file of this type.")
    return ROOT / "docs" / "runs" / f"{run['log']}.{kind}"


def report():
    catalog = read_catalog()
    manifest_path = USB / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    for build in catalog["builds"].values():
        if build.get("github"):
            build["source_url"] = f"{GITHUB}/commit/{build['commit']}"
        target = build.get("target")
        if target:
            build.update(download=False, staged=False)
            try:
                parts = package_parts(build)
                build["download"] = True
                expected = {name: sha256(data).hexdigest() for name, data in parts.items()}
                build["staged"] = manifest.get(target) == expected and all(
                    (USB / target / name).read_bytes() == contents for name, contents in parts.items())
            except (FileNotFoundError, ValueError):
                pass
    for run in catalog["runs"]:
        if run.get("log"):
            run["local_files"] = [kind for kind in ("log", "track.csv") if local_evidence(run, kind).is_file()]
        evidence = run.get("source_path") or (f"docs/runs/{run['log']}.log" if run.get("log") else None)
        if evidence:
            path = quote(f"Phase 02 - Final Round/{evidence}")
            run["source_url"] = f"{GITHUB}/blob/{run['evidence_commit']}/{path}"
        if run.get("replay") and not (DATA / run["replay"] / "judge.json").is_file():
            del run["replay"]
    attempts = [json.loads(file.read_text(encoding="utf-8")) for file in sorted(OBSERVATIONS.glob("*.json"), reverse=True)]
    for run in attempts:
        build = catalog["builds"].get(run["build"], {})
        run["same_image"] = build.get("sha256") == run["sha256"]
    catalog["runs"] = attempts + catalog["runs"]
    return catalog


def record(form):
    ident = form["build"]
    build = read_catalog()["builds"][ident]
    if not build.get("target") or build["sha256"] != form.get("sha256"):
        raise ValueError("Select the exact 897 CPR build used for this run.")
    package_parts(build)
    layout = str(form["layout"]).strip()
    outcome = form["outcome"]
    elapsed = float(form["elapsed_s"])
    if not layout or len(layout) > 80:
        raise ValueError("Enter a layout name of up to 80 characters.")
    if outcome not in OUTCOMES or not isfinite(elapsed) or elapsed <= 0:
        raise ValueError("Enter the elapsed seconds and the observed outcome.")
    now = datetime.now().astimezone()
    run = {
        "id": f"{now:%Y%m%d-%H%M%S}-{uuid4().hex[:8]}",
        "at": now.isoformat(timespec="seconds"),
        "build": ident,
        "sha256": build["sha256"],
        "build_name": build["name"],
        "setting": "physical",
        "layout": layout,
        "label": layout,
        "scope": "Full attempt",
        "outcome": outcome,
        "result": OUTCOMES[outcome],
        "elapsed_s": elapsed,
        "clock": "To stop" if outcome == "stopped" else "To END",
        "notes": str(form.get("notes", "")).strip()[:500],
    }
    OBSERVATIONS.mkdir(parents=True, exist_ok=True)
    path = OBSERVATIONS / (run["id"] + ".json")
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)
    return run
