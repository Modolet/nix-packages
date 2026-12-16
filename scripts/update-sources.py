# @file update-sources.py
# @brief 跟踪上游正式发布，固定 x86_64 Linux 发行资产及哈希
# @author modolet <y@xxyx.io>
# @date 2026-11-27
import argparse
import contextlib
import gzip
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path


FAKE_HASH = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
SRI_SHA256_RE = re.compile(r"^sha256-[A-Za-z0-9+/]{43}=$")
ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")

RELEASES = {
    "orca": ("stablyai/orca", "v", {"desktop": "orca-ide_{version}_amd64.deb"}),
    "codex": (
        "openai/codex", "rust-v", {"package": "codex-package-x86_64-unknown-linux-musl.tar.gz"},
    ),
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


def is_valid_sri_sha256(value):
    return isinstance(value, str) and bool(SRI_SHA256_RE.fullmatch(value)) and value != FAKE_HASH


def prefetch_github_source(repo, tag):
    owner, name = repo.split("/", 1)
    url = f"https://github.com/{repo}/archive/refs/tags/{tag}.tar.gz"
    result = subprocess.check_output(
        ["nix", "store", "prefetch-file", "--unpack", "--json", url], text=True
    )
    return {
        "owner": owner,
        "repo": name,
        "tag": tag,
        "hash": json.loads(result)["hash"],
    }


@contextlib.contextmanager
def staged_flake(root, sources):
    with tempfile.TemporaryDirectory(prefix="nix-packages-stage-") as tmp:
        stage = Path(tmp)
        shutil.copy2(root / "flake.nix", stage / "flake.nix")
        shutil.copy2(root / "flake.lock", stage / "flake.lock")
        shutil.copytree(root / "pkgs", stage / "pkgs")
        save(stage / "pkgs" / "sources.json", sources)
        yield stage


def extract_fod_hash(stage, attr):
    proc = subprocess.run(
        ["nix", "build", "--no-link", "--no-eval-cache", f"path:{stage}#{attr}"],
        cwd=stage,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    stderr = ANSI_ESCAPE_RE.sub("", proc.stderr or "")
    tail = "\n".join(stderr.splitlines()[-40:])
    if proc.returncode == 0:
        raise ValueError(
            f"expected FOD hash mismatch for {attr}, but nix build unexpectedly succeeded"
        )
    matches = set(
        re.findall(
            r"specified:\s*"
            + re.escape(FAKE_HASH)
            + r"\s+got:\s*(sha256-[A-Za-z0-9+/]{43}=)",
            stderr,
        )
    )
    all_got = set(re.findall(r"\bgot:\s*(sha256-[A-Za-z0-9+/]{43}=)", stderr))
    if len(matches) != 1 or all_got != matches:
        raise ValueError(
            f"failed to extract unique FOD hash for {attr} "
            f"(matched={sorted(matches)}, all_got={sorted(all_got)}):\n{tail}"
        )
    extracted = next(iter(matches))
    if not is_valid_sri_sha256(extracted):
        raise ValueError(f"extracted invalid FOD hash for {attr}: {extracted}\n{tail}")
    return extracted


def t3code(current, root, baseline, refresh_hashes=False):
    repo = "pingdotgg/t3code"
    release, version = github_latest(repo, "v")
    tag = release["tag_name"]
    src = current.get("src") if isinstance(current.get("src"), dict) else {}
    if (
        not refresh_hashes
        and current.get("version") == version
        and src.get("owner") == "pingdotgg"
        and src.get("repo") == "t3code"
        and src.get("tag") == tag
        and is_valid_sri_sha256(src.get("hash"))
        and is_valid_sri_sha256(current.get("pnpmDepsHash"))
        and is_valid_sri_sha256(current.get("cargoHash"))
    ):
        return current
    if current.get("version") and version_key(version) < version_key(current["version"]):
        return {"version": version}

    if (
        not refresh_hashes
        and src.get("owner") == "pingdotgg"
        and src.get("repo") == "t3code"
        and src.get("tag") == tag
        and is_valid_sri_sha256(src.get("hash"))
    ):
        new_src = src
    else:
        new_src = prefetch_github_source(repo, tag)

    candidate = {
        "version": version,
        "src": new_src,
        "cargoHash": FAKE_HASH,
        "pnpmDepsHash": FAKE_HASH,
    }
    with staged_flake(root, baseline | {"t3code": candidate}) as stage:
        candidate["cargoHash"] = extract_fod_hash(
            stage, "t3code.resourceMonitor.cargoDeps.vendorStaging"
        )
        save(stage / "pkgs" / "sources.json", baseline | {"t3code": candidate})
        candidate["pnpmDepsHash"] = extract_fod_hash(stage, "t3code.unwrapped.pnpmDeps")
    return candidate


def vkd3d_proton(current, root):
    repo = "HansKristian-Work/vkd3d-proton"
    release, version = github_latest(repo, "v")
    if current.get("version") == version:
        return current
    checkout = json.loads(
        subprocess.check_output(
            [
                "nix", "run", "--inputs-from", ".", "nixpkgs#nix-prefetch-git", "--",
                "--url", f"https://github.com/{repo}.git",
                "--rev", f"refs/tags/{release['tag_name']}", "--fetch-submodules", "--quiet",
            ],
            cwd=root,
        )
    )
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


def antigravity_cli(current):
    base = "https://storage.googleapis.com/antigravity-public/antigravity-cli"
    version = fetch(f"{base}/latest").decode().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"unexpected Antigravity CLI version {version}")
    if current.get("version") == version:
        return current
    manifest = json.loads(fetch(f"{base}/{version}/manifest.json"))
    url = manifest["platforms"]["linux-x64"]["url"]
    if not re.fullmatch(
        rf"{re.escape(base)}/{re.escape(version)}-\d+/linux-x64/cli_linux_x64\.tar\.gz", url
    ):
        raise ValueError(f"unexpected Antigravity CLI download URL {url}")
    return {"version": version, "cli": asset(url)}


def antigravity_hub_localization(version):
    repo = "antigravity-cn-community/Antigravity-Chinese-Localization"
    releases = json.loads(
        subprocess.check_output(["gh", "api", f"repos/{repo}/releases?per_page=30"])
    )
    pattern = re.compile(rf"^v{re.escape(version)}(?:\.(\d+(?:\.\d+)*))?$")
    candidates = []
    for release in releases:
        if release["draft"] or release["prerelease"]:
            continue
        match = pattern.fullmatch(release["tag_name"])
        if not match:
            continue
        patch = tuple(int(part) for part in match[1].split(".")) if match[1] else ()
        candidates.append((patch, release))
    if not candidates:
        return None
    _, release = max(candidates, key=lambda item: item[0])
    tag = release["tag_name"]
    item = next((entry for entry in release["assets"] if entry["name"] == "app.asar"), None)
    if not item:
        return None
    url = f"https://github.com/{repo}/releases/download/{tag}/app.asar"
    digest = item.get("digest") or ""
    if item["browser_download_url"] != url or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"{repo}: missing URL or SHA-256 digest for {tag}/app.asar")
    return asset(url, digest.removeprefix("sha256:"))


def antigravity_hub(current):
    manifest = fetch(
        "https://antigravity-hub-auto-updater-974169037036.us-central1.run.app"
        "/manifest/latest-x64-linux.yml"
    ).decode()
    version_match = re.search(r"^version:\s*(\d+\.\d+\.\d+)\s*$", manifest, re.MULTILINE)
    url_match = re.search(
        r"https://storage\.googleapis\.com/antigravity-public/antigravity-hub/"
        r"(\d+\.\d+\.\d+-\d+/linux-x64)/Antigravity\.AppImage",
        manifest,
    )
    if not version_match or not url_match:
        raise ValueError("unexpected Antigravity Hub manifest")
    version = version_match[1]
    if not url_match[1].startswith(version + "-"):
        raise ValueError(f"mismatched Antigravity Hub version {version} and URL {url_match[0]}")
    url = (
        "https://storage.googleapis.com/antigravity-public/antigravity-hub/"
        f"{url_match[1]}/Antigravity.tar.gz"
    )
    desktop = (
        current["desktop"]
        if current.get("desktop", {}).get("url") == url
        else asset(url)
    )
    source = {"version": version, "desktop": desktop}
    localization = antigravity_hub_localization(version)
    if localization is not None:
        source["localization"] = localization
    return source


def antigravity_ide():
    info = json.loads(fetch(
        "https://antigravity-ide-auto-updater-974169037036.us-central1.run.app"
        "/api/update/linux-x64/stable/latest"
    ))
    url = info["url"].replace(" ", "%20")
    match = re.fullmatch(
        r"https://edgedl\.me\.gvt1\.com/edgedl/release2/j0qc3/antigravity/stable/"
        r"(\d+\.\d+\.\d+)-\d+/linux-x64/Antigravity%20IDE\.tar\.gz",
        url,
    )
    digest = info.get("sha256hash") or ""
    vscode_version = info.get("productVersion") or ""
    if not match or not re.fullmatch(r"[0-9a-f]{64}", digest) or not re.fullmatch(
        r"\d+\.\d+\.\d+", vscode_version
    ):
        raise ValueError("unexpected Antigravity IDE update payload")
    return {
        "version": match[1],
        "vscodeVersion": vscode_version,
        "desktop": asset(url, digest),
    }


def save(path, sources):
    payload = json.dumps(sources, indent=2, sort_keys=True) + "\n"
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp_path, mode)
        os.replace(temp_path, path)
    except BaseException:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        raise


def version_key(version):
    return tuple(int(part) for part in re.match(r"[\d.]+", version).group().rstrip(".").split("."))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="validate each update before keeping it")
    parser.add_argument(
        "--refresh-hashes",
        action="store_true",
        help="force recomputation of t3code source and FOD hashes even if version is unchanged",
    )
    parser.add_argument("packages", nargs="*", help="optional subset of packages to update")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    path = root / "pkgs" / "sources.json"
    sources = json.loads(path.read_text())
    getters = {
        name: lambda _current, spec=spec: github_release(*spec) for name, spec in RELEASES.items()
    } | {
        "antigravity-cli": antigravity_cli,
        "antigravity-hub": antigravity_hub,
        "antigravity-ide": lambda _: antigravity_ide(),
        "feishu": feishu,
        "spotify": lambda _: spotify(),
        "t3code": lambda current: t3code(current, root, sources, refresh_hashes=args.refresh_hashes),
        "vkd3d-proton": lambda current: vkd3d_proton(current, root),
        "libvirt": libvirt,
    }
    if args.packages:
        unknown = [name for name in args.packages if name not in getters]
        if unknown:
            raise SystemExit("Unknown packages: " + ", ".join(unknown))
        getters = {name: getters[name] for name in args.packages}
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
            if candidate == previous and not args.refresh_hashes:
                continue
            updated = sources | {name: candidate}
            if args.build:
                with staged_flake(root, updated) as stage:
                    subprocess.run(
                        ["nix", "build", "--no-link", "--no-eval-cache", f"path:{stage}#{name}"],
                        cwd=root,
                        check=True,
                    )
            if candidate != previous:
                save(path, updated)
                sources = updated
        except (KeyError, ValueError, OSError, StopIteration, subprocess.CalledProcessError) as error:
            print(f"{name}: {error}", flush=True)
            failed.append(name)

    if failed:
        raise SystemExit("Failed to update: " + ", ".join(failed))


if __name__ == "__main__":
    main()
