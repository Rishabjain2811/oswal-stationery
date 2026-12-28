"""Add stable paths for new products. Preserve all previously published URLs."""
import json
import os
import re
from pathlib import Path

from build_search_index import build_registry_entries


def main():
    os.chdir(Path(__file__).resolve().parent)
    path = Path("url-mapping.json")
    mapping = json.loads(path.read_text(encoding="utf-8"))
    entries = build_registry_entries()
    retired = mapping.keys() - {entry["key"] for entry in entries}
    if retired:
        raise ValueError(f"Plan redirects before removing products: {sorted(retired)}")
    reserved = {item["url"].lower() for item in mapping.values()}
    reserved.update(p.name.lower() for p in Path(".").glob("product-*.html"))
    for entry in entries:
        if entry["key"] in mapping:
            continue
        item = entry["product"]
        codes = item["specs"].get("itemCode", [])
        code = next((c.strip() for c in codes if c.strip()), "")
        slug = re.sub("[^A-Za-z0-9-]+", "-", code or item["name"]).strip("-")
        category = Path(entry["page"]).stem
        for suffix in (slug, f"{category}-{slug}", f"{category}-{slug}-{item['id']}"):
            candidate = f"product-{suffix}.html"
            if suffix and candidate.lower() not in reserved:
                break
        else:
            raise ValueError(f"Assign a unique URL for {entry['key']}")
        mapping[entry["key"]] = dict(url=candidate, item_code=code, category_slug=category, product_id=item["id"])
        reserved.add(candidate.lower())
    path.write_text(json.dumps(mapping, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
