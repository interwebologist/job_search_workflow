import json
import html2text
from pathlib import Path
import logging
import os
from datetime import datetime
from urllib.parse import urlsplit, urlunsplit
from typing import Annotated, List, Dict, Any, TypedDict
from ddgs import DDGS

os.environ["OPENAI_API_BASE"] = "http://192.168.1.42:8000/v1"
os.environ["OPENAI_API_KEY"] = "not-needed"
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

logger = logging.getLogger(__name__)

def configure_logging():
    level = logging.DEBUG if DEBUG else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(name)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


if os.environ.get("DEBUG_JOB_AI") == True:
	DEBUG = os.environ.get("DEBUG_JOB_AI")

ats_links = [
             "boards.greenhouse.io",
             "job-boards.greenhouse.io",
             "jobs.lever.co",
             "jobs.ashbyhq.com", 
             "myworkdayjobs.com",
            ]

ats_query_string: str = " ".join(ats_links)

job_skill_keywords: list[str] = [
       "python",
       "kubernetes",
       "terraform",
       "aws"
   ]

skills_query_string: str = " ".join(job_skill_keywords)

def markdown_convertor(html: str) -> str:
       """Convert HTML to markdown."""
       return html2text.html2text(html)

def search_duckduckgo(query: str, max_results: int = 5) -> list[dict]:
    """Raw DuckDuckGo results. Returns list of dicts; no markdown here."""
    with DDGS() as ddgs:
        results = ddgs.text("python programming", max_results=3)

    for r in results:
        print(r["title"])
        print(r["href"])
        print(r["body"])
    print(results)

def fetch_page(url: str) -> str:
    """Fetch a URL with Playwright and return raw HTML."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        html = page.content()
        browser.close()
    return html

def main():
    configure_logging()
    for link in ats_links:
        search_query = f"site:{link} {skills_query_string}"
        markdown = search_duckduckgo(search_query)
        print(f"MARKDOWN\n---\n{markdown}")
        search_links = {"link": link, "page_body": markdown}
    print(search_links)
    # links = []
    # seen_links = {} # this might need to be a file
    # fetch_page() # pull link html
    # markdown_convertor() # converting html to markdown
    # ask_judge() # ask questions about the job and store it in data structure
    # search_duckduckgo()
    # to_markdown()

if __name__ == "__main__":
    main()
#  - Build daily query from ats query string and skills query string
#  - Load seen links from file
#  - Search DuckDuckGo with daily query
#  - Skip links already in seen file
#  - Add new links to alert user of new jobs dict
#  - Fetch page HTML
#  - Convert HTML to markdown
#  - Send markdown to ask judge with question
#  - If True, add to alert user of new jobs true dict
#  - Call alert user of new jobs true
#  - Save seen links to file
