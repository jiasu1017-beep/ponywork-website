"""Offline contract tests. Run with python -m unittest discover -s tools."""
import json
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import build
import releases


class Elements(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class WebsiteTest(unittest.TestCase):
    def test_checked_in_outputs_match_sources(self):
        for path, expected in build.outputs().items():
            self.assertEqual((build.ROOT / path).read_text("utf-8"), expected, path)

    def test_local_destinations_and_fragments(self):
        docs = {page + ".html": Elements((build.ROOT / (page + ".html")).read_text("utf-8"))
                for page in build.PAGES}
        for name, doc in docs.items():
            self.assertEqual(sum(tag == "h1" for tag, _ in doc.tags), 1, name)
            ids = [attrs["id"] for _, attrs in doc.tags if "id" in attrs]
            self.assertEqual(len(ids), len(set(ids)), name)
            for tag, attrs in doc.tags:
                if tag == "img":
                    self.assertIn("alt", attrs)
                    self.assertIn("width", attrs)
                    self.assertIn("height", attrs)
                url = urlsplit(attrs.get("href", attrs.get("src", "")))
                if url.scheme or not (url.path or url.fragment) or tag == "base":
                    continue
                target = url.path or name
                self.assertTrue((build.ROOT / target).is_file(), (name, target))
                if url.fragment:
                    self.assertIn(url.fragment, [a.get("id") for _, a in docs[target].tags])

    def test_snapshot_rejects_unknown_download_origin(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "releases.json"
            data = releases.load_catalog()
            data["releases"][0]["url"] = "https://example.invalid/file.zip"
            path.write_text(json.dumps(data), "utf-8")
            with patch.object(releases, "DATA", path), self.assertRaises(ValueError):
                releases.load_catalog()

    def test_release_asset_must_be_unique_uploaded_and_sha256(self):
        item = releases.latest()
        asset = {"name": item["name"], "browser_download_url": item["url"],
                 "state": "uploaded", "size": item["size"], "digest": "sha256:" + item["sha256"]}
        for assets in ([asset, asset], [{**asset, "state": "new"}],
                       [{**asset, "digest": item["sha256"]}], [{**asset, "size": 0}]):
            with self.subTest(assets=assets), self.assertRaises(ValueError):
                releases.asset_record({"assets": assets}, releases.SITE, item["tag"], item["name"])

    def test_refresh_failure_preserves_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "releases.json"
            path.write_text("previous snapshot", "utf-8")
            with patch.object(releases, "fetch_catalog", side_effect=ValueError("bad metadata")):
                with self.assertRaises(ValueError):
                    releases.refresh(path)
            self.assertEqual(path.read_text("utf-8"), "previous snapshot")

    def test_latest_is_the_primary_download(self):
        item = releases.latest()
        self.assertFalse(item["prerelease"])
        self.assertIn(item["url"], build.render("index", item))
        download = releases.render_download()
        for key in ("sha256", "url", "checksum_url", "name", "size_label", "date"):
            self.assertIn(item[key], download)
