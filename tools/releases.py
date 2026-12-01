"""Refresh verified GitHub release metadata or render it without network access."""

import argparse
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

SITE = "jiasu1017-beep/ponywork-website"
DATA = Path(__file__).resolve().parents[1] / "data" / "releases.json"
TAG = re.compile(r"v\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?")
HASH = re.compile(r"[0-9a-f]{64}")


def request_bytes(url, limit):
    request = Request(url, headers={"User-Agent": "PonyWork-release-catalog"})
    with urlopen(request, timeout=20) as response:
        value = response.read(limit + 1)
    if len(value) > limit:
        raise ValueError("GitHub response exceeds size limit")
    return value


def api(repo, path):
    return json.loads(request_bytes(f"https://api.github.com/repos/{repo}/{path}", 8_000_000))


def release_page(repo, tag):
    return f"https://github.com/{repo}/releases/tag/{tag}"


def package_url(repo, tag, name):
    return f"https://github.com/{repo}/releases/download/{tag}/{name}"


def asset_record(raw, repo, tag, name):
    found = [asset for asset in raw["assets"] if asset["name"] == name]
    if len(found) != 1:
        raise ValueError(f"{tag}: expected one {name}")
    asset = found[0]
    digest_field = str(asset.get("digest", ""))
    digest = digest_field.removeprefix("sha256:")
    if (asset["browser_download_url"] != package_url(repo, tag, name)
            or asset.get("state") != "uploaded" or type(asset["size"]) is not int
            or asset["size"] <= 0 or not digest_field.startswith("sha256:") or not HASH.fullmatch(digest)):
        raise ValueError(f"{tag}: invalid metadata for {name}")
    return asset["size"], digest


def excerpts(body):
    """Keep human-readable bullets from public notes. All text is escaped on output."""
    changes, issues = [], []
    section = ""
    for line in body.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- ") and section in ("本次更新", "更新内容", "已知问题", "同版本修订：自动更新修复"):
            item = line[2:].replace("**", "").replace("`", "").strip()
            if not item or "://" in item:
                continue
            (issues if section == "已知问题" else changes).append(item)
    return changes, issues


def parse_release(raw, repo=SITE):
    tag = raw["tag_name"]
    if (not TAG.fullmatch(tag) or raw["html_url"] != release_page(repo, tag)
            or raw["draft"] or type(raw["prerelease"]) is not bool):
        raise ValueError("Invalid release identity")
    stamp = datetime.fromisoformat(raw["published_at"].replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError(f"{tag}: missing publication timezone")
    name = f"PonyWork-{tag}-win64.zip"
    size, digest = asset_record(raw, repo, tag, name)
    checksum = ""
    if any(asset["name"] == "SHA256SUMS.txt" for asset in raw["assets"]):
        asset_record(raw, repo, tag, "SHA256SUMS.txt")
        checksum = package_url(repo, tag, "SHA256SUMS.txt")
    notes, issues = excerpts(raw.get("body") or "")
    return {
        "tag": tag, "date": stamp.astimezone(timezone(timedelta(hours=8))).date().isoformat(),
        "name": name, "size": size, "size_label": f"{size / 1048576:.1f} MiB",
        "sha256": digest, "url": package_url(repo, tag, name), "checksum_url": checksum,
        "prerelease": raw["prerelease"], "notes": notes, "issues": issues,
    }


def fetch_catalog():
    current_raw = api(SITE, "releases/latest")
    current = parse_release(current_raw)
    if current["prerelease"] or not current["checksum_url"]:
        raise ValueError("Latest stable release needs a checksum attachment")
    _, checksum_hash = asset_record(current_raw, SITE, current["tag"], "SHA256SUMS.txt")
    content = request_bytes(current["checksum_url"], 4096)
    if hashlib.sha256(content).hexdigest() != checksum_hash:
        raise ValueError("Checksum attachment digest mismatch")
    entries = [line.split(maxsplit=1) for line in content.decode("utf-8-sig").splitlines()]
    if [current["sha256"], current["name"]] not in entries:
        raise ValueError("Package digest missing from checksum attachment")
    releases = []
    for page in range(1, 21):
        items = api(SITE, f"releases?per_page=100&page={page}")
        if not isinstance(items, list):
            raise ValueError("Unexpected release list")
        releases.extend(parse_release(item) for item in items if not item["draft"])
        if len(items) < 100:
            break
    else:
        raise ValueError("Release history exceeds limit")
    if current not in releases or len({r["tag"] for r in releases}) != len(releases):
        raise ValueError("Release list changed while checking latest")
    return {"latest": current["tag"], "releases": releases}


def refresh(path=DATA):
    # Finish all network checks before replacing a complete snapshot.
    catalog = fetch_catalog()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                     encoding="utf-8", newline="\n") as output:
        temp_path = Path(output.name)
        try:
            json.dump(catalog, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        except BaseException:
            output.close()
            temp_path.unlink(missing_ok=True)
            raise
    try:
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def load_catalog():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    tags = [item["tag"] for item in data["releases"]]
    if data["latest"] not in tags or len(tags) != len(set(tags)):
        raise ValueError("Missing latest release or duplicate release tag")
    for item in data["releases"]:
        tag, name = item["tag"], item["name"]
        if (not TAG.fullmatch(tag) or name != f"PonyWork-{tag}-win64.zip"
                or item["url"] != package_url(SITE, tag, name)
                or item["checksum_url"] not in ("", package_url(SITE, tag, "SHA256SUMS.txt"))
                or not HASH.fullmatch(item["sha256"])
                or item["date"] != datetime.fromisoformat(item["date"]).date().isoformat()
                or type(item["size"]) is not int or item["size"] <= 0
                or type(item["prerelease"]) is not bool
                or (tag == data["latest"] and (item["prerelease"] or not item["checksum_url"]))
                or item["size_label"] != f"{item['size'] / 1048576:.1f} MiB"):
            raise ValueError("Invalid local release snapshot")
    return data


def latest():
    data = load_catalog()
    item, = [r for r in data["releases"] if r["tag"] == data["latest"] and not r["prerelease"]]
    return {**item, "mirror_url": release_page(SITE, item["tag"])}


def render_download():
    r = latest()
    command = f"Get-FileHash -Algorithm SHA256 .\\{r['name']}"
    return f"""
<section class="wrap section intro">
  <h1>下载小马办公</h1>
  <p>Windows 64 位桌面应用。完整解压后，打开 PonyWork.exe 即可开始使用。</p>
  <p><strong>{r['tag']} 正式版</strong> · {r['date']} 发布 · ZIP · {r['size_label']}</p>
  <div class="actions"><a class="button" href="{r['url']}" download>下载 Windows 64 位完整包</a>
  <a class="button secondary" href="{r['mirror_url']}">打开官方发布页</a></div>
  <p data-count="{r['tag']}" class="meta" aria-live="polite"></p>
  <p>下载未开始？请在官方发布页的 Assets 列表中选择 <code>{r['name']}</code>。</p>
</section>
<section class="wrap section prose" id="install">
  <h2>安装与升级</h2>
  <ol><li>保存 ZIP 文件。可在下载目录用 PowerShell 核对下方 SHA-256。</li>
  <li>手动升级前先备份数据，并通过托盘退出旧实例。将完整包解压到有写入权限的新文件夹。</li>
  <li>保留同目录的 DLL、插件和 Updater，双击 PonyWork.exe 启动。</li></ol>
  <p>已安装的用户也可在客户端设置页检查更新。<a href="help.html">阅读使用帮助</a></p>
  <details><summary>校验下载文件</summary>
    <p>在 ZIP 所在目录运行以下命令，将输出的 Hash 与下方值逐位核对。若有差异，请重新下载。</p>
    <pre><code id="hash-command">{command}</code></pre><button class="button secondary" type="button" data-copy="hash-command" hidden>复制校验命令</button><p role="status" data-copy-status></p>
    <p><strong>SHA-256</strong><br><code class="digest">{r['sha256']}</code></p>
    <a href="{r['checksum_url']}">下载 SHA-256 校验文件</a>
  </details>
</section>
<section class="wrap section prose">
  <h2>查找历史版本</h2>
  <p>按发布日期浏览更新内容与对应安装包。旧版可能缺少后续的兼容性和安全修复。</p>
  <a href="changelog.html">查看版本记录与历史下载</a>
</section>"""


def render_changelog():
    data = load_catalog()
    rows = []
    for r in data["releases"]:
        tag = r["tag"]
        current = tag == data["latest"]
        label = "推荐正式版" if current else ("测试版" if r["prerelease"] else "历史正式版")
        notes = "".join(f"<li>{escape(note)}</li>" for note in r["notes"])
        notes_html = f"<ul>{notes}</ul>" if notes else "<p>本次变更详见原始发布说明。</p>"
        issues = "".join(f"<li>{escape(issue)}</li>" for issue in r["issues"])
        issues_html = f"<h3>已知问题与提示</h3><ul>{issues}</ul>" if issues else ""
        rows.append(f'''<details data-search-item id="{tag}"{" open" if current else ""}>
  <summary><strong>{tag}</strong> · <time datetime="{r['date']}">{r['date']}</time> · {label}</summary>
  {notes_html}{issues_html}
  <p><a href="{r['url']}">下载 {tag} 完整包（{r['size_label']}）</a> · <a href="{release_page(SITE,tag)}">原始发布说明</a></p></details>''')
    return f'''
<section class="wrap section intro"><h1>更新日志</h1>
  <p>查看 Windows 客户端的功能变化、修复记录和各版本完整包。</p></section>
<section class="wrap section prose"><h2>版本记录</h2>
  <label class="search">搜索版本或更新内容<input type="search" data-search placeholder="输入版本号或功能名称"></label>
  <p data-search-status role="status" aria-live="polite"></p>
  {"".join(rows)}
  <p><a href="https://github.com/{SITE}/releases">在 GitHub 查看公开发布档案</a></p>
</section>'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["refresh"])
    parser.parse_args()
    refresh()
    print(f"Verified {latest()['tag']} and saved {DATA.name}")
