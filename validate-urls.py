"""Run after generate-product-pages.py. Checks the static site without a server."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from build_search_index import build_registry_entries, CATEGORY_FILES


SITE = "https://www.oswalgiftnstationery.co.in/"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = set()
        self.ids = set()
        self.meta = {}
        self.counts = {}
        self.canonicals = []
        self.source = Path(path or "index.html").read_text(encoding="utf-8")
        self.feed(self.source)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        self.counts[tag] = self.counts.get(tag, 0) + 1
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "meta":
            self.meta[attrs.get("name") or attrs.get("property")] = attrs.get("content")
        if attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])
        for key in ("src", "href", "srcset"):
            if key in attrs:
                self.links.add(attrs[key])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", help="Optional JSON list of remote paths for a sparse checkout")
    args = parser.parse_args()
    remote = set(json.loads(Path(args.manifest).read_text())) if args.manifest else set()
    paths = ET.parse("sitemap.xml").getroot()
    pages, titles, descriptions = {}, set(), set()
    for node in paths:
        url = node.findtext("{*}loc")
        assert url.startswith(SITE), url
        path = unquote(url[len(SITE):])
        assert path not in pages and path not in ("index.html", "cart.html", "product.html"), path
        page = pages[path] = Page(path)
        assert page.canonicals == [url] and page.meta["og:url"] == url, url
        assert "noindex" not in page.meta.get("robots", ""), url
        assert page.counts["title"] == page.counts["h1"] == 1, url
        title = re.search(r"<title>(.+)</title>", page.source)[1]
        assert title.strip() and title not in titles, title
        titles.add(title)
        desc = page.meta["description"]
        assert desc.strip() and desc not in descriptions, desc
        descriptions.add(desc)
        data = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page.source, re.S)
        assert len(data) == 1, url
        page.graph = json.loads(data[0])["@graph"]
        assert page.graph[0]["url"] == url, url
        page.links.update((page.meta["og:image"], page.meta["twitter:image"]))
        for img in node.findall("{*}image"):
            page.links.add(img.findtext("{*}loc"))

    reached, pending = set(), [""]
    while pending:
        path = pending.pop()
        if path in reached:
            continue
        reached.add(path)
        for link in pages[path].links:
            assert link, path
            target = urlsplit(link)
            if target.scheme and not link.startswith(SITE):
                continue
            dest = unquote(target.path.lstrip("/")) if target.path else path
            if dest in pages:
                pending.append(dest)
                if target.fragment:
                    assert target.fragment in pages[dest].ids, (path, link)
            else:
                assert dest == "cart.html" or not dest.endswith(".html"), (path, link)
                assert Path(dest).is_file() or dest in remote, (path, link)
    assert reached == pages.keys(), pages.keys() - reached
    for path in ("cart.html", "product.html"):
        assert "noindex" in Page(path).meta["robots"], path
    robots = Path("robots.txt").read_text()
    assert SITE + "sitemap.xml" in robots and "Disallow: /js" not in robots

    entries = build_registry_entries()
    rules = json.loads(Path("vercel.json").read_text())["redirects"]
    for rule in rules:
        assert rule["destination"][1:] in pages, rule
        assert rule["source"][1:] not in pages, rule
    for entry in entries:
        dest = entry["staticUrl"]
        category = entry["page"]
        product = pages[dest]
        assert dest in pages[category].links and category in product.links, dest
        assert product.graph[0]["@type"] == "Product", dest
        assert product.counts["table"] == 1 and "product-detail-actions" in product.source, dest
        assert "product-detail-options" in product.source and "js/product-page.js" in product.links, dest
        params = {"page": category, "id": str(entry["product"]["id"])}
        matches = [r["destination"] for r in rules if r["source"] == "/product.html"
                   and all(re.fullmatch(c["value"], params[c["key"]]) for c in r["has"])]
        assert matches == ["/" + dest], (dest, matches)
    for category, _ in CATEGORY_FILES.values():
        items = pages[category].graph[0]["mainEntity"]["itemListElement"]
        assert {p["url"] for p in items} == {SITE + e["staticUrl"] for e in entries if e["page"] == category}
    print(f"Verified {len(pages)} linked pages, {len(entries)} products, {len(CATEGORY_FILES)} categories and {len(rules)} redirects.")


if __name__ == "__main__":
    main()
