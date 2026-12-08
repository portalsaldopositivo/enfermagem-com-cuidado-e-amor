#!/usr/bin/env python3
"""Generate one static, crawler-readable HTML page and JPG social image per CMS article."""
import html
import json
import re
from pathlib import Path
from urllib.parse import quote
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ARTICLES_DIR = ROOT / "artigos"
SITE_URL = "https://enfermagem-com-cuidado-e-amor.portalsaldopositivo.workers.dev"
PREFIX = "/enfermagem-com-cuidado-e-amor"

def clean_image_path(value):
    value = (value or "").strip()
    if value.startswith(PREFIX + "/"):
        value = value[len(PREFIX):]
    return value

def make_social_image(source_path, target_path):
    with Image.open(source_path) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
        image.thumbnail((1200, 630), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (1200, 630), (239, 248, 248))
        x = (1200 - image.width) // 2
        y = (630 - image.height) // 2
        canvas.paste(image, (x, y))
        target_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(target_path, "JPEG", quality=88, optimize=True, progressive=True)

def meta(name, content, property_name=False):
    attr = "property" if property_name else "name"
    return f'<meta {attr}="{html.escape(name, quote=True)}" content="{html.escape(content, quote=True)}">'

data = json.loads((ARTICLES_DIR / "articles.json").read_text(encoding="utf-8"))
template = (ARTICLES_DIR / "ler.html").read_text(encoding="utf-8")
articles = data.get("articles", [])
generated = []

for article in articles:
    slug = (article.get("slug") or "").strip()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"Slug inválido: {slug!r}")
    title = (article.get("title") or "Artigo educativo").strip()
    description = (article.get("description") or "Artigo educativo de enfermagem e saúde.").strip()
    page_url = f"{SITE_URL}/artigos/{quote(slug)}.html"

    stored_image = clean_image_path(article.get("image"))
    if not stored_image:
        raise ValueError(f"O artigo {slug} não tem imagem de capa.")
    source_image = ROOT / stored_image.lstrip("/")
    if not source_image.is_file():
        raise FileNotFoundError(f"Imagem não encontrada para {slug}: {source_image}")
    social_relative = f"/imagens/og-artigos/{slug}.jpg"
    social_image_url = SITE_URL + social_relative
    make_social_image(source_image, ROOT / social_relative.lstrip("/"))

    alt = (article.get("image_alt") or title).strip()
    tags = [
        meta("og:type", "article", True),
        meta("og:site_name", "Enfermagem com Cuidado e Amor", True),
        meta("og:title", title, True),
        meta("og:description", description, True),
        meta("og:url", page_url, True),
        meta("og:image", social_image_url, True),
        meta("og:image:secure_url", social_image_url, True),
        meta("og:image:type", "image/jpeg", True),
        meta("og:image:width", "1200", True),
        meta("og:image:height", "630", True),
        meta("og:image:alt", alt, True),
        meta("twitter:card", "summary_large_image"),
        meta("twitter:title", title),
        meta("twitter:description", description),
        meta("twitter:image", social_image_url),
        meta("robots", "index,follow"),
        f'<link rel="canonical" href="{html.escape(page_url, quote=True)}">'
    ]
    page = template
    page = re.sub(r'<meta name="description" content="[^"]*">', meta("description", description), page, count=1)
    page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + "\n" + "\n".join(tags), 1)
    page = page.replace(
        '<title>Artigo | Enfermagem com Cuidado e Amor</title>',
        f'<title>{html.escape(title)} | Enfermagem com Cuidado e Amor</title>',
        1
    )
    old_slug = "const slug=new URLSearchParams(location.search).get('slug');"
    if old_slug not in page:
        raise ValueError("Não foi possível localizar o carregamento do slug em artigos/ler.html.")
    page = page.replace(old_slug, f"const slug={json.dumps(slug, ensure_ascii=False)};", 1)

    output = ARTICLES_DIR / f"{slug}.html"
    output.write_text(page, encoding="utf-8")
    generated.append(f"artigos/{slug}.html")

manifest = ARTICLES_DIR / ".generated-article-pages.json"
manifest.write_text(json.dumps({"pages": generated}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Geradas {len(generated)} páginas com metadados Open Graph.")
