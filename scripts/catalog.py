#!/usr/bin/env python3
"""Validate the small catalog; register only source-identical Release readbacks."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

REPOSITORY = "uedakazushi/as4-data"
ROOT = Path(__file__).resolve().parents[1]
ASSET_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
PREFIXES = ("certificates/", "research_inputs/", "research/experiments/", "work/")
LIMIT = 2 ** 31
BLOCKED_INPUT = 20


class CatalogError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise CatalogError(message)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def safe_name(value):
    return (isinstance(value, str) and value not in ("", ".", "..")
            and not any(c in value for c in "/\\")
            and not any(ord(c) < 32 or ord(c) == 127 for c in value))


def safe_path(value):
    if not isinstance(value, str) or len(value) > 4096 or not value.startswith(PREFIXES):
        return False
    path = PurePosixPath(value)
    return (not path.is_absolute() and path.as_posix() == value
            and not {"..", ".git", ".hg", ".svn"}.intersection(path.parts) and "\\" not in value
            and not any(ord(c) < 32 or ord(c) == 127 for c in value))


def validate(catalog):
    require(isinstance(catalog, dict), "catalog must be an object")
    require(set(catalog) == {"schema_version", "repository", "assets"}, "unexpected catalog fields")
    require(type(catalog["schema_version"]) is int and catalog["schema_version"] == 1, "unsupported schema_version")
    require(catalog["repository"] == REPOSITORY, "unexpected data repository")
    require(isinstance(catalog["assets"], dict), "assets must be an object")
    for key, item in catalog["assets"].items():
        require(isinstance(key, str) and ASSET_ID.fullmatch(key), "invalid logical asset ID")
        require(isinstance(item, dict) and set(item) == {"release_id", "asset_id", "name", "size", "sha256", "format", "members"}, f"invalid fields: {key}")
        require(integer(item["release_id"], 1) and integer(item["asset_id"], 1), f"invalid remote IDs: {key}")
        require(safe_name(item["name"]), f"invalid attachment name: {key}")
        require(integer(item["size"]) and item["size"] < LIMIT, f"asset must be under 2 GiB: {key}")
        require(isinstance(item["sha256"], str) and HASH.fullmatch(item["sha256"]), f"invalid SHA-256: {key}")
        require(item["format"] in ("file", "tar"), f"invalid format: {key}")
        require(isinstance(item["members"], list) and item["members"], f"missing members: {key}")
        seen = set()
        for member in item["members"]:
            require(isinstance(member, dict) and set(member) == {"path", "size", "sha256"}, f"invalid member fields: {key}")
            require(safe_path(member["path"]), f"unsafe member path: {key}")
            require(member["path"] not in seen, f"duplicate member path: {key}")
            seen.add(member["path"])
            require(integer(member["size"]), f"invalid member size: {key}")
            require(isinstance(member["sha256"], str) and HASH.fullmatch(member["sha256"]), f"invalid member SHA-256: {key}")
        if item["format"] == "file":
            require(len(item["members"]) == 1, f"file requires one member: {key}")
            member = item["members"][0]
            require((member["size"], member["sha256"]) == (item["size"], item["sha256"]), f"file/member hash or size mismatch: {key}")
    return catalog


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def load_catalog(raw):
    return validate(json.loads(raw, object_pairs_hook=no_duplicate_keys))


def stream_digest(stream):
    total, digest = 0, hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        total += len(block)
        digest.update(block)
    return total, digest.hexdigest()


def file_digest(path):
    with Path(path).open("rb") as stream:
        return stream_digest(stream)


def tar_members(path):
    result, seen = [], set()
    with tarfile.open(path, "r:*") as archive:
        for member in archive:
            require(member.isfile() and not member.issym() and not member.islnk() and member.sparse is None,
                    "tar may contain only regular non-sparse files")
            require(safe_path(member.name) and member.name not in seen, "unsafe or duplicate tar member")
            seen.add(member.name)
            stream = archive.extractfile(member)
            require(stream is not None, "unreadable tar member")
            with stream:
                size, digest = stream_digest(stream)
            require(size == member.size, "tar member size mismatch")
            result.append({"path": member.name, "size": size, "sha256": digest})
    require(result, "empty tar is not an asset")
    return sorted(result, key=lambda member: member["path"])


def gh_api(endpoint, timeout, output=None):
    require(shutil.which("gh") is not None, "gh is unavailable; run the as4 Cloud setup first")
    accept = "application/octet-stream" if output is not None else "application/vnd.github+json"
    command = ["gh", "api", "--hostname", "github.com", "--method", "GET", endpoint,
               "--header", f"Accept: {accept}", "--header", "X-GitHub-Api-Version: 2022-11-28"]
    environment = dict(os.environ, GH_PROMPT_DISABLED="1", GH_PAGER="cat")
    # gh owns authentication and cross-host redirects. Do not log its stderr,
    # which can contain credential-related diagnostics or a signed URL.
    try:
        completed = subprocess.run(command, stdout=output if output is not None else subprocess.PIPE,
                                   stderr=subprocess.PIPE, env=environment, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise CatalogError("GitHub readback timed out; catalog was not changed") from exc
    require(completed.returncode == 0, f"GitHub read failed (gh exit {completed.returncode}); check existing authentication and repository access")
    if output is None:
        return json.loads(completed.stdout)
    return None


def verified_upload(args, require_immutable=False):
    require(ASSET_ID.fullmatch(args.id) is not None, "invalid logical asset ID")
    require(integer(args.release_id, 1) and integer(args.asset_id, 1), "positive remote IDs are required")
    require(args.timeout > 0, "timeout must be positive")
    require(args.source_file.is_file(), "source file does not exist")
    require(args.source_file.stat().st_size < LIMIT, "asset must be under 2 GiB")
    if args.format == "file":
        require(safe_path(args.path), "file requires --path with an allowed canonical relative path")
    else:
        require(args.path is None, "tar member names supply the paths; omit --path")
    size, digest = file_digest(args.source_file)
    require(size < LIMIT, "source grew beyond the asset size limit")
    prefix = f"repos/{REPOSITORY}/releases"
    release = gh_api(f"{prefix}/{args.release_id}", args.timeout)
    require(isinstance(release, dict) and release.get("id") == args.release_id, "invalid Release metadata")
    if require_immutable:
        require(release.get("draft") is False and release.get("immutable") is True,
                "register requires a published Release with immutable=true; enable immutable releases before creating its draft")
    assets = release.get("assets", [])
    require(isinstance(assets, list) and all(isinstance(item, dict) for item in assets), "invalid Release assets")
    member_ids = {item.get("id") for item in assets}
    # Fall back to pagination if the release response did not include the asset.
    if args.asset_id not in member_ids:
        for page in range(1, 11):
            items = gh_api(f"{prefix}/{args.release_id}/assets?per_page=100&page={page}", args.timeout)
            require(isinstance(items, list) and all(isinstance(item, dict) for item in items), "invalid release asset listing")
            member_ids.update(item.get("id") for item in items)
            if args.asset_id in member_ids or len(items) < 100:
                break
    require(args.asset_id in member_ids, "asset does not belong to the specified Release")
    asset = gh_api(f"{prefix}/assets/{args.asset_id}", args.timeout)
    require(isinstance(asset, dict) and asset.get("id") == args.asset_id and asset.get("state") == "uploaded", "asset upload is not complete")
    require(safe_name(asset.get("name")) and integer(asset.get("size")) and asset.get("size") == size, "remote name or size does not match source")
    remote_digest = asset.get("digest")
    require(remote_digest is None or remote_digest == "sha256:" + digest, "remote digest does not match source")
    with tempfile.TemporaryDirectory(prefix="as4-release-readback-") as temporary:
        downloaded = Path(temporary) / "asset"
        with downloaded.open("wb") as output:
            gh_api(f"{prefix}/assets/{args.asset_id}", args.timeout, output=output)
        require(file_digest(downloaded) == (size, digest), "readback bytes differ from the source; catalog was not changed")
        members = ([{"path": args.path, "size": size, "sha256": digest}]
                   if args.format == "file" else tar_members(downloaded))
    item = {"release_id": args.release_id, "asset_id": args.asset_id, "name": asset["name"],
            "size": size, "sha256": digest, "format": args.format, "members": members}
    validate({"schema_version": 1, "repository": REPOSITORY, "assets": {args.id: item}})
    return item


def register(args):
    path = args.catalog.resolve()
    before = path.read_bytes()
    catalog = load_catalog(before)
    item = verified_upload(args, require_immutable=True)
    old = catalog["assets"].get(args.id)
    require(old is None or old == item, "registered ID is immutable; choose a new ID")
    require(path.read_bytes() == before, "catalog changed during readback; retry without overwriting parallel edits")
    if old == item:
        print(f"UNCHANGED {args.id}: verified Release readback")
        return
    catalog["assets"][args.id] = item
    validate(catalog)
    payload = json.dumps(catalog, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with tempfile.NamedTemporaryFile("w", dir=path.parent, prefix=".catalog-", suffix=".tmp", encoding="utf-8", delete=False) as output:
        temporary_path = Path(output.name)
        output.write(payload)
        output.flush()
        os.fsync(output.fileno())
    try:
        require(path.read_bytes() == before, "catalog changed before save; retry")
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)
    print(f"REGISTERED {args.id}: {item['size']} bytes; sha256 {item['sha256']}; immutable Release verified; local catalog only")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "catalog.json")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="validate catalog offline without API access")
    for name, help_text in (
        ("verify-upload", "verify draft/published attachment readback; do not change the catalog"),
        ("register", "verify immutable published attachment and register metadata locally"),
    ):
        add = commands.add_parser(name, help=help_text)
        add.add_argument("id")
        add.add_argument("--release-id", type=int, required=True)
        add.add_argument("--asset-id", type=int, required=True)
        add.add_argument("--source-file", type=Path, required=True)
        add.add_argument("--format", choices=("file", "tar"), default="file")
        add.add_argument("--path")
        add.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args(argv)
    try:
        if args.command == "register":
            register(args)
        elif args.command == "verify-upload":
            item = verified_upload(args)
            print(f"VERIFIED_UPLOAD {args.id}: {item['size']} bytes; sha256 {item['sha256']}; readback only, catalog unchanged")
        else:
            catalog = load_catalog(args.catalog.read_bytes())
            count = sum(len(item["members"]) for item in catalog["assets"].values())
            print(f"VALID catalog: {len(catalog['assets'])} assets, {count} members")
        return 0
    except (CatalogError, OSError, json.JSONDecodeError, UnicodeError, tarfile.TarError) as exc:
        print(f"BLOCKED_INPUT: {exc}", file=sys.stderr)
        return BLOCKED_INPUT


if __name__ == "__main__":
    raise SystemExit(main())
