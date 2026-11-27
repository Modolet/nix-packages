# @file update-sources.py
# @brief 跟踪上游正式发布，固定 x86_64 Linux 发行资产及哈希
# @author modolet <y@xxyx.io>
# @date 2026-11-27
import argparse
import gzip
import json
import re
import subprocess
from pathlib import Path


RELEASES = {
    "t3code": (
        "pingdotgg/t3code", "v",
        {"desktop": "T3-Code-{version}-amd64.deb", "cli": "t3-{version}-linux-x64.tar.gz"},
    ),
    "orca": ("stablyai/orca", "v", {"desktop": "orca-ide_{version}_amd64.deb"}),
    "seafile-client": ("haiwen/seafile-client", "v", {"desktop": "Seafile-x86_64.AppImage"}),
    "siyuan": ("siyuan-note/siyuan", "v", {"desktop": "siyuan-{version}-linux.deb"}),
    "clash-verge-rev": (
        "clash-verge-rev/clash-verge-rev", "v", {"desktop": "Clash.Verge_{version}_amd64.deb"},
    ),
    "fuse3": ("libfuse/libfuse", "fuse-", {"src": "fuse-{version}.tar.gz"}),
    "linux-pam": ("linux-pam/linux-pam", "v", {"src": "Linux-PAM-{version}.tar.xz"}),
}


def fetch(url):
    return subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
         "--max-time", "60", url]
    )


def asset(url, sha256=None):
    if sha256 is None:
        result = subprocess.check_output(
            ["nix", "store", "prefetch-file", "--json", url], text=True
        )
        sha256 = json.loads(result)["hash"]
    return {"url": url, "sha256": sha256}


def github_latest(repo, prefix):
    release = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/releases/latest"]))
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch(
        re.escape(prefix) + r"\d+\.\d+(?:\.\d+)?", tag
    ):
        raise ValueError(f"{repo}: unexpected release {tag}")

    return release, tag.removeprefix(prefix)


def github_release(repo, prefix, filenames):
    release, version = github_latest(repo, prefix)
    tag = release["tag_name"]
    assets = {item["name"]: item for item in release["assets"]}
    source = {"version": version}
    for key, template in filenames.items():
        name = template.format(version=version)
        url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
        item = assets[name]
        digest = item.get("digest") or ""
        if item["browser_download_url"] != url or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
            raise ValueError(f"{repo}: missing URL or SHA-256 digest for {name}")
        source[key] = asset(url, digest.removeprefix("sha256:"))
    return source


def vkd3d_proton(current):
    repo = "HansKristian-Work/vkd3d-proton"
    release, version = github_latest(repo, "v")
    if current.get("version") == version:
        return current
    checkout = json.loads(subprocess.check_output([
        "nix", "run", "--inputs-from", ".", "nixpkgs#nix-prefetch-git", "--",
        "--url", f"https://github.com/{repo}.git",
        "--rev", f"refs/tags/{release['tag_name']}", "--fetch-submodules", "--quiet",
    ]))
    return {
        "version": version,
        "src": {key: checkout[key] for key in ("url", "rev", "hash")},
    }


def feishu(current):
    payload = json.loads(fetch("https://www.feishu.cn/api/package_info?platform=10"))
    link = payload["data"]["download_link"].split("?", 1)[0]
    match = re.fullmatch(
        r"https://lf\d+-ug-sign\.feishucdn\.com(/ee-appcenter/[a-f0-9]+/Feishu-linux_x64-"
        r"(\d+\.\d+\.\d+)\.deb)", link
    )
    if not match:
        raise ValueError("unexpected Feishu Linux download URL")
    url = "https://sf3-cn.feishucdn.com/obj" + match[1]
    if current.get("desktop", {}).get("url") == url:
        return current
    return {"version": match[2], "desktop": asset(url)}


def spotify():
    base = "https://repository.spotify.com/"
    index = gzip.decompress(fetch(base + "dists/stable/non-free/binary-amd64/Packages.gz"))
    packages = [dict(re.findall(r"^([\w-]+): (.+)$", entry, re.MULTILINE))
                for entry in index.decode().split("\n\n")]
    pkg = next(item for item in packages
               if item.get("Package") == "spotify-client" and item.get("Architecture") == "amd64")
    filename, digest = pkg["Filename"], pkg["SHA256"]
    if not re.fullmatch(r"pool/non-free/s/spotify-client/spotify-client_[\w.]+_amd64\.deb", filename):
        raise ValueError("unexpected Spotify package filename")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("missing Spotify package SHA-256")
    return {"version": pkg["Version"].split(":")[-1], "desktop": asset(base + filename, digest)}


def libvirt(current):
    tags = json.loads(fetch(
        "https://gitlab.com/api/v4/projects/192693/repository/tags?order_by=version&sort=desc"
    ))
    version = next(item["name"][1:] for item in tags
                   if re.fullmatch(r"v\d+\.\d+\.\d+", item["name"]))
    if current.get("version") == version:
        return current
    url = f"https://download.libvirt.org/libvirt-{version}.tar.xz"
    return {"version": version, "src": asset(url)}


def save(path, sources):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(sources, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def version_key(version):
    return tuple(int(part) for part in re.match(r"[\d.]+", version).group().rstrip(".").split("."))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="validate each update before keeping it")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    path = root / "pkgs" / "sources.json"
    sources = json.loads(path.read_text())
    getters = {
        name: lambda _current, spec=spec: github_release(*spec) for name, spec in RELEASES.items()
    } | {
        "feishu": feishu,
        "spotify": lambda _: spotify(),
        "vkd3d-proton": vkd3d_proton,
        "libvirt": libvirt,
    }
    failed = []
    for name, getter in getters.items():
        previous = sources.get(name, {})
        try:
            candidate = getter(previous)
            version = candidate["version"]
            if previous and version_key(version) < version_key(previous["version"]):
                print(f"{name}: keeping {previous['version']} instead of {version}", flush=True)
                continue
            print(f"{name}: {version}", flush=True)
            if candidate == previous:
                continue
            updated = sources | {name: candidate}
            save(path, updated)
            if args.build:
                try:
                    subprocess.run(["nix", "build", "--no-link", f".#{name}"], cwd=root, check=True)
                except BaseException:
                    save(path, sources)
                    raise
            sources = updated
        except (KeyError, ValueError, OSError, StopIteration, subprocess.CalledProcessError) as error:
            print(f"{name}: {error}", flush=True)
            failed.append(name)

    if failed:
        raise SystemExit("Failed to update: " + ", ".join(failed))


if __name__ == "__main__":
    main()
