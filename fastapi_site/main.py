"""FastAPI server for the profile site."""
from __future__ import annotations

import functools
import os
from pathlib import Path
from typing import Any

import markdown as md
import yaml
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from charts import build_all
from resume_builder import build_pdf, build_txt

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
SETUP = PROJECT_ROOT / "setup"
YAML_PATH = SETUP / "yaml" / "profile_data.yaml"
IMAGES_DIR = SETUP / "images"
RESUME_DIR = SETUP / "resume"

# Public site URL — set PUBLIC_SITE_URL env var after deployment so social
# previews use the live domain instead of the request host.
PUBLIC_SITE_URL = os.environ.get("PUBLIC_SITE_URL", "https://ramanaambore.me").rstrip("/")

app = FastAPI(title="Ramana Ambore — Portfolio")

app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")
app.mount("/resume", StaticFiles(directory=RESUME_DIR), name="resume")

templates = Jinja2Templates(directory=ROOT / "templates")


def _md(text: str | None) -> str:
    if not text:
        return ""
    return md.markdown(text.strip(), extensions=["extra", "nl2br"])


templates.env.filters["md"] = _md

# Cache-bust static assets on every service start. The nginx static
# location is served with Cache-Control "immutable", so plain URLs
# never get re-fetched. Appending ?v={startup timestamp} forces a
# fresh fetch whenever systemctl restart streamlit_profile_builder
# runs (i.e. on every deploy).
import time as _time
templates.env.globals["asset_version"] = str(int(_time.time()))


@functools.lru_cache(maxsize=1)
def load_profile() -> dict[str, Any]:
    with YAML_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_seo(data: dict[str, Any]) -> dict[str, str]:
    name = str(data.get("name", "")).title()
    designation = str(data.get("designation", "")).title()
    title = f"{name} — {designation}"
    description = (
        f"{name} — FRM & CCAP-certified Principal FinTech Engineer & Quant Developer with 25+ years "
        f"modernizing mission-critical financial systems, building live AI-assisted derivatives "
        f"trading platforms with Claude Code, and delivering cloud-native AWS/Snowflake solutions at "
        f"Fidelity Investments and NTT DATA. CFA Level 3 Candidate. Open to senior engineering, "
        f"FinTech, and AI-driven software architecture leadership roles."
    )
    keywords = (
        "Ramana Ambore, FRM certified, CCAP certified, Claude Certified Architect, CFA Level 3 Candidate, "
        "Principal FinTech Engineer, Quant Developer, algorithmic trading, derivatives, options pricing, "
        "Black-Scholes, legacy modernization, COBOL modernization, mainframe to cloud, Java Spring Boot, "
        "Python, AWS Lambda, Snowflake, Spark, Gen AI engineer, LLM, Claude Code, AI-assisted software "
        "architecture, agentic coding, Fidelity Investments, NTT DATA, fee calculation engine, "
        "event-driven architecture, fintech jobs, senior software engineer, Merrimack NH, "
        "U.S. work authorized, no visa sponsorship, open to work"
    )
    return {
        "title": title,
        "description": description,
        "keywords": keywords,
        "image": f"{PUBLIC_SITE_URL}/images/profile_photo.png",
        "url": PUBLIC_SITE_URL + "/",
    }


@functools.lru_cache(maxsize=1)
def cached_charts() -> dict[str, Any]:
    return build_all(load_profile())


@functools.lru_cache(maxsize=1)
def cached_seo() -> dict[str, str]:
    return build_seo(load_profile())


@functools.lru_cache(maxsize=1)
def cached_stats() -> dict[str, int]:
    data = load_profile()
    return {
        "years": sum(p.get("duration", 0) for p in data.get("projects", {}).values()),
        "skills": len(data.get("technical skills", {})),
        "certs": len(data.get("certifications", {})),
        "projects": sum(len(p.get("clients", {})) for p in data.get("projects", {}).values()),
    }


@functools.lru_cache(maxsize=1)
def cached_resume_pdf() -> bytes:
    return build_pdf(load_profile())


@functools.lru_cache(maxsize=1)
def cached_resume_txt() -> str:
    return build_txt(load_profile())


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    data = load_profile()
    charts = cached_charts()
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "d": data,
            "charts": charts,
            "stats": cached_stats(),
            "seo": cached_seo(),
        },
        headers={"Cache-Control": "public, max-age=300, s-maxage=300"},
    )


@app.get("/resume.pdf")
def resume_pdf():
    filename = "ramana-ambore-resume.pdf"
    return Response(
        content=cached_resume_pdf(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "public, max-age=300",
        },
    )


@app.get("/resume.txt", response_class=PlainTextResponse)
def resume_txt():
    return PlainTextResponse(
        cached_resume_txt(),
        headers={"Cache-Control": "public, max-age=300"},
    )


@app.get("/google2d2adbc6c5055985.html", response_class=PlainTextResponse)
def google_site_verification():
    return PlainTextResponse(
        "google-site-verification: google2d2adbc6c5055985.html",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    return PlainTextResponse(
        f"User-agent: *\nAllow: /\nSitemap: {PUBLIC_SITE_URL}/sitemap.xml\n",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/sitemap.xml")
def sitemap():
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{PUBLIC_SITE_URL}/</loc><changefreq>monthly</changefreq><priority>1.0</priority></url>\n'
        '</urlset>\n'
    )
    from fastapi.responses import Response
    return Response(
        content=xml,
        media_type="application/xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
