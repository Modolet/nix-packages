# @file update-sources.py
# @brief 从 GitHub 正式发布更新安装包地址和 SHA-256
# @author modolet <y@xxyx.io>
# @date 2026-11-27
import json
import re
import subprocess
from pathlib import Path

RELEASES = {
    "t3code": (
        "pingdotgg/t3code",
        {
            "desktop": "T3-Code-{version}-amd64.deb",
            "cli": "t3-{version}-linux-x64.tar.gz",
        },
    ),
    "orca": ("stablyai/orca", {"desktop": "orca-ide_{version}_amd64.deb"}),
}


def latest_source(repo, filenames, current):
    response = subprocess.check_output(
        ["gh", "api", f"repos/{repo}/releases/latest"], text=True
    )
    release = json.loads(response)
    tag = release["tag_name"]
    if (
        release["draft"]
        or release["prerelease"]
        or not re.fullmatch(r"v\d+\.\d+\.\d+", tag)
    ):
        raise ValueError(f"{repo}: expected a stable vX.Y.Z release, got {tag}")

    version = tag[1:]
    if current and tuple(map(int, version.split("."))) < tuple(
        map(int, current["version"].split("."))
    ):
        print(f"{repo}: keeping {current['version']}, newer than {tag}")
        return current

    assets = {asset["name"]: asset for asset in release["assets"]}
    source = {"version": version}
    for key, template in filenames.items():
        name = template.format(version=version)
        url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
        asset = assets.get(name, {})
        digest = asset.get("digest") or ""
        if asset.get("browser_download_url") != url or not re.fullmatch(
            r"sha256:[0-9a-f]{64}", digest
        ):
            raise ValueError(f"{repo}: missing asset or SHA-256 digest for {name}")
        source[key] = {"url": url, "sha256": digest.removeprefix("sha256:")}

    print(f"{repo}: {tag}")
    return source


def main():
    path = Path(__file__).resolve().parents[1] / "pkgs" / "sources.json"
    current = json.loads(path.read_text()) if path.exists() else {}
    sources = {
        name: latest_source(repo, filenames, current.get(name))
        for name, (repo, filenames) in RELEASES.items()
    }
    if sources != current:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(sources, indent=2, sort_keys=True) + "\n")
        temporary.replace(path)


if __name__ == "__main__":
    main()
