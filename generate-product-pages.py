"""Rebuild the public catalogue, navigation targets and sitemap from the category data."""
import json
import os
import re
from html import escape as h
from pathlib import Path
from urllib.parse import quote

import build_search_index as index

ROOT = Path(__file__).resolve().parent
SITE = "https://www.oswalgiftnstationery.co.in/"
SHOP = "OSWAL Gift N Stationery"
BRAND = "colors-stationery.html"
TRADE = "wholesale-files-folders-india.html"
LOGO = "colors logo.png"
GUIDES = {
    "buying-guide-clear-books.html": ("Choosing a COLORS clear book", "Compare display books by document size, pocket capacity and cover type for portfolios, presentations and certificates.", "clear-books"),
    "buying-guide-report-cover-files.html": ("How to choose report cover files", "Compare report cover materials and binding styles for school projects, business proposals and office reports.", "report-cover-files"),
    "comparison-report-cover-vs-clear-books.html": ("Report cover files vs clear books", "Decide when to bind a report and when to use individual clear pockets for presentations, reference sheets and certificates.", "report-cover-files"),
    "guide-office-document-organization.html": ("How to organise office documents", "Plan an office filing system with categories, labels, dividers and expanding files so staff can find and return paperwork.", "document-bags"),
    "complete-guide-to-office-filing-systems.html": ("Office filing systems for paper records", "Choose between files, binders, folders and display books for records your team needs to store, retrieve or present.", "clip-files"),
    "how-to-choose-right-office-stationery.html": ("Office stationery buying guide", "Plan an office stationery order by checking daily use, storage space, materials and quantities before buying in bulk.", "stationery-products"),
}

# Each collection includes a practical selection tip and a next step for buyers.
CATEGORIES = {
    "report-cover-files": ("Report Cover Files", "Compare strip, slide bar and swing grip files. Choose A4 for standard reports or FC for longer sheets, then check the cover thickness.", "buying-guide-report-cover-files"),
    "sheet-protectors": ("Sheet Protectors", "Match A4 or FC paper to the sleeve. Compare the micron ratings for everyday filing or pages that people turn frequently.", "clip-files"),
    "clip-files": ("Clip Files & Ring Binders", "Use a punchless clip file for loose originals or a ring binder for pages you rearrange. Check the paper size before adding sleeves.", "separators"),
    "clear-books": ("Clear Books & Display Files", "Count the pages you want to display and choose a pocket count. Check A4, FC, B4 and A3 formats for reports, certificates and artwork.", "comparison-report-cover-vs-clear-books"),
    "card-holders": ("Visiting Card Holders", "Choose a compact holder for daily use or a business card album to organise contacts from exhibitions and supplier visits.", "stationery-products"),
    "button-files": ("Button Bags", "Compare printed, stitched, envelope and double pocket button bags. Check the FC or A4 size, colours and carton packing for each design.", "zipper-bag-series"),
    "zipper-bag-series": ("Zipper Bags", "Choose mesh, satin, PP or clear PVC zipper bags. Match the pouch size to the stationery, receipts or documents you plan to carry.", "button-files"),
    "document-bags": ("Expanding Files & Document Bags", "Sort bills by month in an expanding file, keep cheque books together or carry loose paperwork in a document case.", "guide-office-document-organization"),
    "separators": ("Index Dividers & Separators", "Choose colour tabs or white index sheets for ring binders. Match the number of sections to your subjects, clients or months.", "clip-files"),
    "paper-board-files": ("Paper Board Files", "Compare lever arch files and ring binders for office records. Check the mechanism, cover finish and spine requirements before ordering.", "complete-guide-to-office-filing-systems"),
    "display-files": ("Display Stands & Sign Holders", "Compare magnetic card cases, information stands and wall units for notices, menus and instructions. Check mounting style and sheet size.", "clear-books"),
    "leatherite-executive-bags": ("Leatherite Executive Bags", "Compare executive display bags and zip portfolios for client meetings. Check the filing mechanism and space for documents.", "conference-folders"),
    "conference-folders": ("Conference Files & Folders", "Compare conference folders by material and size for meetings, training sessions and events. Quote the item code for your preferred design.", "leatherite-executive-bags"),
    "stationery-products": ("Office Stationery", "Organise a desk with tiered trays for incoming papers, magazine racks for upright folders and a desk organiser for small supplies.", "how-to-choose-right-office-stationery"),
}


def read(path):
    return Path(path).read_text(encoding="utf-8")


def write(path, value):
    Path(path).write_text(value, encoding="utf-8")


def absolute(path):
    return SITE + quote(path)


def link(path, label):
    return f'<a href="{h(path)}">{h(label)}</a>'


def schema(kind, **fields):
    return {"@type": kind, **fields}


def collection(items):
    return schema("ItemList", itemListElement=[
        schema("ListItem", position=i, name=name, url=absolute(url))
        for i, (url, name) in enumerate(items, 1)
    ])


def page(path, source, title, description, image, entity, crumbs=()):
    url = absolute(path)
    graph = [dict(entity, url=url, description=description, image=absolute(image))]
    if crumbs:
        graph.append(schema("BreadcrumbList", itemListElement=[
            schema("ListItem", position=i, name=name, item=absolute(target))
            for i, (target, name) in enumerate([("", "Home"), *crumbs], 1)
        ]))
    if not path:
        graph.append(schema("WebSite", name=SHOP, alternateName="COLORS Stationery", url=SITE,
                            publisher={"@id": SITE + "#business"}))
    data = json.dumps({"@context": "https://schema.org", "@graph": graph},
                      ensure_ascii=False, indent=2).replace("<", "\\u003c")
    head = f"""<title>{h(title)}</title>
  <meta name="description" content="{h(description)}">
  <meta name="robots" content="max-image-preview:large">
  <link rel="canonical" href="{url}">
  <meta property="og:site_name" content="{SHOP}">
  <meta property="og:locale" content="en_IN">
  <meta property="og:type" content="{'article' if entity['@type'] == 'Article' else 'website'}">
  <meta property="og:title" content="{h(title)}">
  <meta property="og:description" content="{h(description)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{absolute(image)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{h(title)}">
  <meta name="twitter:description" content="{h(description)}">
  <meta name="twitter:image" content="{absolute(image)}">
  <script type="application/ld+json">{data}</script>
"""
    start, end = source.index("<title>"), source.index('<link rel="icon"')
    write(path or "index.html", source[:start] + head + source[end:])


def clean(value):
    return " ".join(re.sub(r"<br\s*/?>", " ", str(value), flags=re.I).split())


def values(spec, key):
    raw = spec.get(key) or []
    return [clean(v) for v in (raw if isinstance(raw, list) else [raw])]


def unique(items):
    return list(dict.fromkeys(v for v in items if v and v != "-"))


def product_info(entry):
    product = entry["product"]
    specs = product["specs"]
    codes = unique(values(specs, "itemCode"))
    sizes = unique(values(specs, "size"))
    colours = unique(values(specs, "colours") or values(specs, "colour"))
    name = clean(product["name"])
    if name.isupper():
        name = name.title()
    for old, new in [("Pp", "PP"), ("Pvc", "PVC"), ("Buisness", "Business"),
                     ("Albumn", "Album"), ("Level Arch", "Lever Arch"),
                     ("Full Scape", "FC"), ("Seperators", "Separators"),
                     ("button Bags", "Button Bags"), ("PP Colors", "PP Colour")]:
        name = name.replace(old, new)
    code = codes[0] if codes and re.search(r"\d", codes[0]) and "Folder" not in codes[0] else ""
    branded = not any(re.search(r"\bI[CK]ON\b", c, re.I) for c in codes)
    size = " / ".join(sizes) if len(sizes) <= 2 and all(s not in name for s in sizes) else ""
    feature = unique(values(specs, "thickness"))
    if code == "CL556F":
        name += " • " + feature[0]
    if code and (code in name or any(part in code for part in (" A3", " A4"))):
        size = ""
    if code == "CP131":
        name = "Executive Zip Portfolio with 4 Rings"
    if code in ("CL308A", "CL309A"):
        name = "Laminated Board " + ("Long Lever Clip File" if code == "CL308A" else "Ring Binder")
    if code in ("CL556F", "CL1556F"):
        name = name.replace("Double Side PP Coated ", "")
    label = " ".join(filter(None, [name, code, size]))
    title = ("COLORS " if branded else "") + label
    return title, label, code, branded, sizes, colours, feature


def product_page(template, entry, related):
    product, path = entry["product"], entry["staticUrl"]
    title, label, code, branded, sizes, colours, features = product_info(entry)
    spec = product["specs"]
    fields = [values(spec, key) for key in ("itemCode", "size", "thickness", "packing")]
    rows = []
    for i in range(max(map(len, fields))):
        cells = "".join(f"<td>{h(column[i]) if i < len(column) else ''}</td>" for column in fields)
        rows.append(f"<tr>{cells}</tr>")
    images = product.get("images") or [product["image"]]
    thumbs = ""
    if len(images) > 1:
        thumbs = '<div class="product-detail-thumbs">' + "".join(
            f'<button type="button" class="product-detail-thumb{" active" if i == 1 else ""}" '
            f'data-src="{h(src)}"><img loading="lazy" src="{h(src)}" alt="{h(title)} view {i}"></button>'
            for i, src in enumerate(images, 1)) + "</div>"
    category = entry["page"]
    group = CATEGORIES[category[:-5]][0]
    colour_line = f'<p>Colours available in the range: {h(", ".join(colours))}</p>' if colours else ""
    detail = clean(product.get("description", ""))
    if category == "button-files.html":
        tips = {
            "Printed": "To reorder this design, quote the item code and confirm the current assortment.",
            "Stitched": "Check the document size and gusset style before ordering stitched bags for thicker sets of papers.",
            "Double": "Keep two sets of documents separate, such as invoices and their receipts.",
            "Envelope": "Compare the closure and gusset before choosing an envelope for loose paperwork.",
            "Premium": "Compare the finish and closure with the other button bags in this range.",
        }
        detail = tips.get(product["name"].split()[0], detail)
    if code == "CL805F":
        detail = "This FC button bag comes in pastel colours. Quote CL805F when asking about colour combinations and wholesale packing."
    if code == "CL820A":
        detail = "Choose CL820A for A4 sheets or CL820F for longer FC documents. Both ring binders are listed at 1 mm."

    if detail:
        detail = f'<p class="product-detail-long-desc">{h(detail)}</p>'
    offer = "https://wa.me/919841137922?text=" + quote(f"Please quote for {title}. Quantity and delivery PIN code: ")
    more = " · ".join(link(e["staticUrl"], product_info(e)[1]) for e in related)
    if more:
        more = "<p>Compare " + more + "</p>"
    content = f"""<section class="product-detail">
      <a href="{category}" class="product-detail-back">← Back to {h(group)}</a>
      <div class="product-detail-layout">
        <div class="product-detail-gallery">
          <div class="product-detail-image-stage" id="product-image-stage">
            <img class="product-detail-image" id="product-detail-image" fetchpriority="high" src="{h(images[0])}" alt="{h(title)}">
            <span class="product-detail-zoom-hint">Click image to zoom</span>
          </div>
          {thumbs}
        </div>
        <div class="product-detail-info">
          <p class="product-detail-category">{h(group)}</p>
          <h1 class="product-detail-title">{h(title)}</h1>
          {detail}
          <div class="product-spec-card"><div class="product-spec-table-wrap">
            <table class="product-spec-table">
              <thead><tr><th>Item code</th><th>Size</th><th>Specifications</th><th>Packing (pcs.)</th></tr></thead>
              <tbody>{''.join(rows)}</tbody>
            </table>
          </div></div>
          {colour_line}
          <div class="product-detail-options"></div>
          <div class="product-detail-actions"></div>
          <div class="buyer-notes">
            <p>{link(offer, "Ask for wholesale pricing on WhatsApp")} or see {link(TRADE, "bulk ordering across India")}.</p>
            {more}
          </div>
        </div>
      </div>
    </section>"""
    html = re.sub(r'<p class="product-detail-loading">.*?</p>', lambda _: content, template)
    entity = schema("Product", name=title, category=group)
    if branded:
        entity["brand"] = schema("Brand", name="COLORS", url=absolute(BRAND))
    if code:
        entity["sku"] = code
    if sizes:
        entity["size"] = sizes
    if colours:
        entity["color"] = colours
    props = [schema("PropertyValue", name=name, value=", ".join(data))
             for name, data in [("Item codes", unique(fields[0])), ("Specifications", features),
                                ("Packing (pcs.)", unique(fields[3]))] if data]
    if props:
        entity["additionalProperty"] = props
    highlight = features[0] if len(features) == 1 and len(features[0]) < 46 else "Check sizes and packing"
    if len(unique(fields[0])) == 2:
        highlight = "Compare " + " and ".join(unique(fields[0]))
    desc = f"{title}. {highlight}. Ask OSWAL in Chennai for wholesale rates and availability."
    page(path, html, title + " | OSWAL", desc, images[0], entity, [(category, group), (path, label)])


def shell(template, slug, heading, content):
    layout = template.replace(' class="product-detail-page"', '')
    layout = re.sub(r'  <script src="js/(?:category-cart|product-variants|product-page)\.js"></script>', '\n', layout)
    return layout[:layout.index("  <main")] + f"""  <header class="hero-section" id="{slug}-hero">
    <div class="hero-content"><h1 class="hero-title">{h(heading)}</h1></div>
  </header>
  <main>
    {content}
  </main>
""" + layout[layout.index('  <a href="https://wa.me/'):]


def category_page(template, slug, entries):
    name, tip, related = CATEGORIES[slug]
    heading = "COLORS " + name
    other = related + ".html"
    label = GUIDES[other][0] if other in GUIDES else CATEGORIES[related][0]
    items, cards = [], []
    for i, entry in enumerate(entries):
        product = entry["product"]
        title, short = product_info(entry)[:2]
        path = entry["staticUrl"]
        items.append((path, title))
        cards.append(f"""<div class="product-card" id="product-{product['id']}">
          <a href="{path}" class="product-image-link"><img class="product-image {h(product.get('imageClass', ''))}" src="{h(product['image'])}" alt="{h(title)}" loading="{'lazy' if i >= 3 else 'eager'}" decoding="async"></a>
          <a href="{path}" class="product-title product-title-link">{h(short)}</a>
          <a href="{path}" class="view-details-text" aria-label="View {h(title)}">View Details</a>
        </div>""")
    content = f"""<section class="products-section" id="{slug}-products-section">
      <div class="buyer-notes">
        <p>{h(tip)}</p>
        <p>{link(BRAND, 'COLORS catalogue')} · {link(TRADE, 'Wholesale orders from Chennai')} · {link(other, label)}</p>
      </div>
      <div id="{slug}-products" class="products-grid">
        {chr(10).join(cards)}
      </div>
    </section>"""
    path = slug + ".html"
    page(path, shell(template, slug, heading, content), heading + " Wholesale | OSWAL Chennai",
         tip + " Order in bulk from Chennai.", entries[0]["product"]["image"],
         schema("CollectionPage", name=heading, mainEntity=collection(items)),
         [(BRAND, "COLORS"), (path, name)])


def landing_pages(template, groups):
    business = schema("LocalBusiness", name=SHOP, **{"@id": SITE + "#business"},
                      telephone="+919841137768", email="oswalgift00@gmail.com",
                      logo=absolute("OGS LOGO F.png"), foundingDate="2000", areaServed="India",
                      brand=schema("Brand", name="COLORS", url=absolute(BRAND)),
                      sameAs=["https://www.instagram.com/oswalgiftnstationery/"],
                      address=schema("PostalAddress", streetAddress="No. 76, Tirupalli Street, Sowcarpet",
                                     addressLocality="Chennai", addressRegion="Tamil Nadu",
                                     postalCode="600079", addressCountry="IN"))
    page("", read("index.html"), "Files & Folders Wholesaler in Chennai | OSWAL Gift N Stationery",
         "OSWAL is a stationery wholesaler and distributor in Sowcarpet, Chennai. Browse COLORS files, folders and button bags for bulk orders across India.",
         "catalogue-cover.png", business)
    page("links.html", read("links.html"), "Contact OSWAL Gift N Stationery | Sowcarpet, Chennai",
         "Find OSWAL Gift N Stationery on Tirupalli Street in Sowcarpet, Chennai. Call or WhatsApp us for COLORS stationery prices, packing and availability.",
         LOGO, schema("ContactPage", name="Contact " + SHOP, mainEntity={"@id": SITE + "#business"}),
         [("links.html", "Contact")])

    pairs = [(slug + ".html", name) for slug, (name, *_) in CATEGORIES.items()]
    categories = "".join(f"<li>{link(path, name)}</li>" for path, name in pairs)
    guides = "".join(f"<li>{link(path, name)}</li>" for path, (name, *_) in GUIDES.items())
    body = f"""<article class="buying-page buyer-notes">
      <p>COLORS is the stationery brand of OSWAL Gift N Stationery in Chennai. Browse files and folders by use or look up the code printed on your pack.</p>
      <h2>Browse by category</h2>
      <ul>{categories}</ul>
      <h2>Which file suits your documents?</h2>
      <p>For loose FC papers, try the <a href="product-CL805F.html">COLORS CL805F printed button bag</a>.
      A double pocket bag keeps two sets of papers separate. For larger collections, use an expanding file with sections.</p>
      <p>For records you update regularly, compare the <a href="product-CL820A.html">CL820A and CL820F ring binders</a>.
      Choose A4 or FC to match your paper. Add <a href="sheet-protectors.html">sheet protectors</a> to file originals without punching them.</p>
      <h2>Buying guides</h2>
      <ul>{guides}</ul>
      <p><a href="E-CATALOGUE.pdf">View the PDF catalogue</a> · {link(TRADE, "Request wholesale rates")}</p>
    </article>"""
    name = "COLORS Stationery"
    page(BRAND, shell(template, BRAND[:-5], name, body), "COLORS Stationery | Files, Folders & Button Bags",
         "Explore the COLORS brand from OSWAL Gift N Stationery. Find button bags, clip files, ring binders, clear books and office supplies by category and item code.",
         LOGO, schema("CollectionPage", name=name, about=schema("Brand", name="COLORS", logo=absolute(LOGO)),
                      mainEntity=collection(pairs)), [(BRAND, name)])

    body = """<article class="buying-page buyer-notes">
      <p>OSWAL Gift N Stationery imports and distributes files and folders from Sowcarpet, Chennai. We supply stationery dealers, retailers and offices across India.</p>
      <h2>Build a bulk order</h2>
      <ol>
        <li>Choose an item from the <a href="colors-stationery.html">COLORS catalogue</a>. Note the item code, size and preferred colours.</li>
        <li>Check the packing table for that code. For instance, the <a href="product-CL805F.html">CL805F printed button bag</a> is FC size and lists 360/720 per carton. Confirm the order multiple with us.</li>
        <li>Specify pieces or cartons for each line. Include your business name, delivery city and PIN code so we can check stock, rates and transport options.</li>
      </ol>
      <h2>Comparing suppliers and quotes</h2>
      <p>Compare the same size, material, thickness and pack quantity. For <a href="clear-books.html">clear books</a>, match pocket counts too. Ask whether the quote includes freight and taxes before comparing the cost per piece.</p>
      <h2>Ask for a price list or quotation</h2>
      <p>For multiple items, add your selections to the <a href="cart.html">enquiry cart</a> and review the list before sending it on WhatsApp. For a repeat order, send the previous codes and new quantities.</p>
      <p><a href="https://wa.me/919841137922?text=Please%20quote%20for%20a%20wholesale%20stationery%20order.">WhatsApp OSWAL</a> · <a href="tel:+919841137768">Call +91 98411 37768</a> · <a href="mailto:oswalgift00@gmail.com">Email your list</a></p>
      <p>Buying locally? <a href="links.html">Find us at No. 76, Tirupalli Street, Sowcarpet, Chennai 600079</a>. Please check availability before visiting.</p>
    </article>"""
    name = "Wholesale Files & Folders in India"
    page(TRADE, shell(template, TRADE[:-5], name, body), "Files & Folders Wholesale in India | COLORS by OSWAL",
         "Source wholesale files, folders and office stationery from Chennai for your shop or office in India. Check carton packing and request a quote by item code.",
         "buttonbagcover.jpeg", schema("WebPage", name=name, about={"@id": SITE + "#business"}), [(TRADE, name)])
    for path, (name, desc, slug) in GUIDES.items():
        image = groups[slug][0]["product"]["image"]
        page(path, read(path), name + " | OSWAL", desc, image,
             schema("Article", headline=name, author=schema("Organization", name=SHOP, url=SITE)),
             [(BRAND, "COLORS"), (path, name)])


def discovery(entries):
    paths = ["", BRAND, TRADE, "links.html", *GUIDES, *(s + ".html" for s in CATEGORIES)]
    images = {e["staticUrl"]: e["product"].get("images") or [e["product"]["image"]] for e in entries}
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for path in paths + sorted(images):
        xml.append(f"  <url><loc>{absolute(path)}</loc>")
        for image in images.get(path, []):
            xml.append(f"    <image:image><image:loc>{absolute(image)}</image:loc></image:image>")
        xml.append("  </url>")
    write("sitemap.xml", "\n".join(xml + ["</urlset>", ""]))
    write("robots.txt", "User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /server/\n"
          "Disallow: /.git/\nDisallow: /*.py$\n\nSitemap: " + SITE + "sitemap.xml\n")

    aliases = {
        "index.html": "",
        "product-.html": "product-mesh-zipper-bags.html",
        "product-zipper-bag-series-.html": "product-satin-zipper-bags.html",
        "product-CL1556F.html": "product-paper-board-files-CL556F.html",
        **{f"product-{i}.html": f"product-{code}.html" for i, code in enumerate(
            ["CL-RF102", "CL320A", "CL331A", "CL341A", "CL220", "SP50"], 3)},
        **{"p/" + path: path for path in GUIDES},
    }
    redirects = []
    apache = ["RewriteEngine On", "RewriteCond %{THE_REQUEST} \\s/+index\\.html[?\\s]"]
    for old, target in aliases.items():
        if target not in paths and target not in images:
            raise ValueError("Redirect destination missing: " + target)
        redirects.append(dict(source="/" + old, destination="/" + target, permanent=True))
        apache.append(f"RewriteRule ^{re.escape(old)}$ /{target} [R=301,L]")
        if old.startswith("product-"):
            write(old, f'<!doctype html><html lang="en"><head><meta charset="utf-8">\n'
                  f'<title>Product moved | OSWAL</title><link rel="canonical" href="{absolute(target)}">\n'
                  f'<meta http-equiv="refresh" content="0;url=/{target}"></head>'
                  f'<body>{link(target, "View product")}</body></html>\n')
    for entry in entries:
        category = re.escape(entry["page"])
        number = str(entry["product"]["id"])
        dest = "/" + entry["staticUrl"]
        redirects.append(dict(source="/product.html", destination=dest, permanent=True,
                              has=[dict(type="query", key="page", value=category),
                                   dict(type="query", key="id", value=number)]))
        apache.extend([r"RewriteCond %{QUERY_STRING} (^|&)page=" + category + "(&|$)",
                       r"RewriteCond %{QUERY_STRING} (^|&)id=" + number + "(&|$)",
                       r"RewriteRule ^product\.html$ " + dest + " [R=301,L]"])
    config = json.loads(read("vercel.json"))
    config["redirects"] = redirects
    config["rewrites"] = [r for r in config["rewrites"] if r["source"] != "/product.html"]
    write("vercel.json", json.dumps(config, indent=2) + "\n")
    write(".htaccess", "\n".join(apache) + "\n")


def main():
    os.chdir(ROOT)
    template = read("product.html")
    entries = index.build_registry_entries()
    urls = {e["staticUrl"] for e in entries}
    if len(entries) != len(urls) or "" in urls or len(entries) != len(json.loads(read("url-mapping.json"))):
        raise ValueError("Each catalogue item needs one unique URL in url-mapping.json")
    groups = {}
    for source, (path, _) in index.CATEGORY_FILES.items():
        order = [p["id"] for p in index.parse_products(read(source))]
        group = sorted((e for e in entries if e["page"] == path), key=lambda e: order.index(e["product"]["id"]))
        groups[path[:-5]] = group
        category_page(template, path[:-5], group)
        for i, entry in enumerate(group):
            product_page(template, entry, (group[i+1:] + group[:i])[:3])
    landing_pages(template, groups)
    discovery(entries)
    index.main()


if __name__ == "__main__":
    main()
