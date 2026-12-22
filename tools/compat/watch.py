"""Check published Overwolf versions against the SDK and record the results.

Only the standard library, git, CMake and 7-Zip are needed. Overwolf's installer
is unpacked, never executed. See README.md in this directory.
"""
from argparse import ArgumentParser
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import Request, urlopen

UPDATE_URL = "https://updates.overwolf.com/install/update"
SETUP_PREFIX = "https://setup.overwolf.com/"
SIGNER = "O=Overwolf Ltd"
DLLS = ("OWAgent.dll", "OWGameEventsConsumer.dll", "OWServer.dll")
VERSION = re.compile(r"\d+(?:\.\d+){3}")
RELEASE_TAG = re.compile(r"v\d+\.\d+\.\d+")
TOOL = "tools/compat_check.cpp"
KEPT_VERSIONS = 20


class CheckError(Exception):
    """The check itself could not be completed. This is never a result."""


def run(*command, **options):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **options)
    return done


def require(*command, **options):
    done = run(*command, **options)
    if done.returncode:
        raise CheckError(f"{command[0]} failed ({done.returncode}):\n{done.stdout}{done.stderr}")
    return done.stdout.strip()


def published_versions(info):
    """Return the versions to check from Overwolf's update response."""
    found = []
    for channel, key in (("current", "updateVersionInfo64"), ("rollout", "updatePhasedVersionInfo64")):
        entry = info.get(key)
        if not entry:
            if channel == "current":
                raise CheckError("The update response has no current 64-bit version")
            continue
        setup = entry.get("fullSetup") or {}
        version, url, md5 = entry.get("version", ""), setup.get("url", ""), setup.get("md5", "")
        if not VERSION.fullmatch(version) or not url.startswith(SETUP_PREFIX) or \
                not re.fullmatch(r"[0-9a-fA-F]{32}", md5):
            raise CheckError(f"Unexpected {channel} entry in the update response")
        if any(item["version"] == version for item in found):
            continue
        found.append({"channel": channel, "version": version, "url": url, "md5": md5.lower(),
                      "percent": 100 if channel == "current" else info.get("phasedPercent")})
    return found


def sdk_targets(repo):
    """Return main and the latest release, if that release contains the check."""
    def fingerprint(ref):
        done = run("git", "-C", repo, "rev-parse", f"{ref}:modules", f"{ref}:{TOOL}")
        return hashlib.sha256(done.stdout.encode()).hexdigest()[:16] if not done.returncode else None

    targets = [{"name": "main", "ref": "HEAD", "fingerprint": fingerprint("HEAD")}]
    if not targets[0]["fingerprint"]:
        raise CheckError(f"{TOOL} is not committed at HEAD")
    tags = [tag for tag in require("git", "-C", repo, "tag", "--sort=-v:refname").splitlines()
            if RELEASE_TAG.fullmatch(tag)]
    if tags and (known := fingerprint(tags[0])):
        targets.insert(0, {"name": tags[0], "ref": tags[0], "fingerprint": known})
    return targets


def pending(state, versions, targets):
    """Return each (version, target) without a result, one per distinct SDK code."""
    missing, seen = [], set()
    for version in versions:
        for target in targets:
            key = (version["version"], target["fingerprint"])
            if key not in seen and key[1] not in state["results"].get(key[0], {}):
                seen.add(key)
                missing.append((version, target))
    return missing


def build_tool(repo, target, work, preset):
    source, build = work / "src" / target["fingerprint"], work / "build" / target["fingerprint"]
    if not source.exists():
        require("git", "-C", repo, "worktree", "add", "--detach", source, target["ref"])
    require("cmake", "--preset", preset, "-B", build, "-DBUILD_TESTING=OFF", "-DOWH_BUILD_TOOLS=ON",
            cwd=source)
    require("cmake", "--build", build, "--config", "Release", "--target", "owh_compat_check")
    tools = list(build.rglob("owh_compat_check.exe"))
    if len(tools) != 1:
        raise CheckError("The build did not produce exactly one owh_compat_check.exe")
    return tools[0]


def fetch_version(version, work, seven_zip):
    """Download, verify and unpack one version. Returns its DLL directory."""
    folder = work / "overwolf" / version["version"]
    folder.mkdir(parents=True)
    archive = folder / "OverwolfSetup.7z"
    with urlopen(Request(version["url"], headers={"User-Agent": "compat-check"}), timeout=60) as reply, \
            archive.open("wb") as output:
        shutil.copyfileobj(reply, output)
    require(seven_zip, "e", "-y", archive, f"-o{folder}", "OverwolfSetup.exe")
    setup = folder / "OverwolfSetup.exe"
    # The published MD5 belongs to the unpacked installer, not to the archive.
    with setup.open("rb") as stream:
        if hashlib.file_digest(stream, "md5").hexdigest() != version["md5"]:
            raise CheckError(f"Checksum mismatch for {version['version']}")
    signature = require("powershell", "-NoProfile", "-Command",
                        "$s = Get-AuthenticodeSignature -LiteralPath $args[0]; "
                        "\"$($s.Status)|$($s.SignerCertificate.Subject)\"".replace("$args[0]", f"'{setup}'"))
    if not signature.startswith("Valid|") or SIGNER not in signature:
        raise CheckError(f"Unexpected installer signature: {signature}")
    # Some versions also ship 32-bit copies elsewhere, so paths must be kept.
    require(seven_zip, "x", "-y", "-r", setup, f"-o{folder / 'files'}", *DLLS)
    matches = [path.parent for path in (folder / "files").rglob(DLLS[0])
               if path.parent.name == version["version"]]
    if len(matches) != 1:
        raise CheckError(f"Cannot locate the 64-bit DLLs of {version['version']}")
    return matches[0]


def inspect(tool, directory):
    done = run(tool, directory)
    if done.returncode not in (0, 1):
        raise CheckError(done.stderr.strip() or f"owh_compat_check exited with {done.returncode}")
    report = json.loads(done.stdout)
    if report["passed"] != (done.returncode == 0) or report["passed"] != all(report["checks"].values()):
        raise CheckError("owh_compat_check returned a contradictory report")
    return report


def load_state(path):
    if not path.exists():
        return {"schema": 1, "results": {}}
    state = json.loads(path.read_text(encoding="utf-8"))
    if state.get("schema") != 1:
        raise CheckError("Unsupported status.json schema")
    return state


def update_state(state, versions, targets, now):
    order = sorted(state["results"], key=lambda item: tuple(map(int, item.split("."))))
    for old in order[:-KEPT_VERSIONS]:
        del state["results"][old]
    state["last_checked"] = now
    state["overwolf"] = [{key: item[key] for key in ("channel", "version", "percent")} for item in versions]
    state["sdk"] = [{key: item[key] for key in ("name", "fingerprint")} for item in targets]


def result_for(state, version, target):
    return state["results"].get(version["version"], {}).get(target["fingerprint"])


def write_text(path, text):
    path.write_bytes(text.encode())  # Keep LF on Windows; these files are committed.


def describe(result):
    if not result:
        return "not checked"
    return "no problems found" if result["passed"] else "problems found"


def write_outputs(state, output):
    """Write status.json, the Shields endpoint files and a readable table."""
    current, sdk = state["overwolf"][0], state["sdk"][0]
    result = result_for(state, current, sdk)
    color = "lightgrey" if not result else "brightgreen" if result["passed"] else "red"
    badges = {
        "badge-compat.json": (f"Overwolf {current['version']}", describe(result), color),
        "badge-checked.json": ("last checked", state["last_checked"][:16].replace("T", " ") + " UTC", "blue"),
    }
    output.mkdir(parents=True, exist_ok=True)
    for name, (label, message, shade) in badges.items():
        write_text(output / name, json.dumps({"schemaVersion": 1, "label": label, "message": message,
                                              "color": shade}) + "\n")
    write_text(output / "status.json", json.dumps(state, indent=2) + "\n")
    lines = ["# Overwolf compatibility status", "",
             "Generated by the compatibility workflow. The check inspects Overwolf's files without",
             "running them. \"No problems found\" is a quick overview, not a guarantee.", "",
             f"Last checked: {state['last_checked']}", "",
             "| Overwolf | Rollout | SDK | Result | Failed checks |", "|---|---|---|---|---|"]
    for version in state["overwolf"]:
        for target in state["sdk"]:
            entry = result_for(state, version, target)
            failed = ", ".join(k for k, ok in entry["checks"].items() if not ok) if entry else ""
            lines.append(f"| {version['version']} | {version['percent']}% | {target['name']} | "
                         f"{describe(entry)} | {failed or '-'} |")
    write_text(output / "README.md", "\n".join(lines) + "\n")


def write_problems(problems, path):
    """Write one issue per Overwolf version with newly found problems."""
    issues = {}
    for version, target, checks in problems:
        issues.setdefault(version, []).append(
            f"- SDK `{target}`: " + ", ".join(f"`{name}`" for name, ok in checks.items() if not ok))
    write_text(path, json.dumps([
        {"title": f"Overwolf {version}: compatibility check found problems",
         "body": "The automatic check could not find these integration points:\n\n" + "\n".join(lines)}
        for version, lines in issues.items()]))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--state", type=Path, required=True, help="existing status.json, if any")
    parser.add_argument("--output", type=Path, required=True, help="directory for the status files")
    parser.add_argument("--problems", type=Path, required=True, help="JSON file for new problems")
    parser.add_argument("--seven-zip", default="7z")
    parser.add_argument("--preset", default="windows-x64")
    options = parser.parse_args()

    state = load_state(options.state)
    with urlopen(Request(UPDATE_URL, headers={"User-Agent": "compat-check"}), timeout=60) as reply:
        versions = published_versions(json.load(reply))
    targets = sdk_targets(options.repo)
    problems, directories, tools = [], {}, {}
    with tempfile.TemporaryDirectory(prefix="owh-compat-", ignore_cleanup_errors=True) as temporary:
        work = Path(temporary)
        try:
            for version, target in pending(state, versions, targets):
                name, fingerprint = version["version"], target["fingerprint"]
                print(f"Checking Overwolf {name} against {target['name']}", flush=True)
                if fingerprint not in tools:
                    tools[fingerprint] = build_tool(options.repo, target, work, options.preset)
                if name not in directories:
                    directories[name] = fetch_version(version, work, options.seven_zip)
                report = inspect(tools[fingerprint], directories[name])
                print(json.dumps(report), flush=True)
                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                state["results"].setdefault(name, {})[fingerprint] = {
                    "sdk": target["name"], "checked_at": now, **report}
                if not report["passed"]:
                    problems.append((name, target["name"], report["checks"]))
        finally:
            for source in (work / "src").glob("*"):
                run("git", "-C", options.repo, "worktree", "remove", "--force", source)
    update_state(state, versions, targets, datetime.now(timezone.utc).isoformat(timespec="seconds"))
    write_outputs(state, options.output)
    write_problems(problems, options.problems)
    print((options.output / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    try:
        main()
    except CheckError as error:
        raise SystemExit(f"Check incomplete, no status recorded: {error}")
