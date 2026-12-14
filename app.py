## todo: check the jobs storing process is working right and feed to the email def after setting up the gmail
import os
import json
import time
import logging
import requests
import html2text
from ddgs import DDGS
from pathlib import Path
from dotenv import load_dotenv
from tavily import TavilyClient
from email.message import EmailMessage
from datetime import datetime, timezone
from ddgs.exceptions import DDGSException
from markdownify import markdownify as md
from urllib.parse import urlsplit, urlunsplit
from typing import Annotated, List, Dict, Any, TypedDict

load_dotenv(Path(__file__).with_name(".env"))
tavily_api_key = os.getenv("TAVILY_API_KEY")
work_email = os.getenv("WORK_EMAIL")

if not tavily_api_key or not work_email:
    raise RuntimeError("missing dotenv env vars")
client = TavilyClient(tavily_api_key)

os.environ["OPENAI_API_BASE"] = "http://192.168.1.42:8000/v1"
os.environ["OPENAI_API_KEY"] = "not-needed"
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

DATA_FILE = Path(__file__).with_name("seen_links.json")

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
#             "job-boards.greenhouse.io",
             "jobs.lever.co",
             "jobs.ashbyhq.com",
#             "myworkdayjobs.com",
            ]

ats_query_string: str = " ".join(ats_links)

job_skill_keywords: list[str] = [
       "python",
       "kubernetes",
       "terraform",
       "aws",
       "denver",

   ]

skills_query_string: str = " ".join(job_skill_keywords)

def markdown_convertor(html: str) -> str:
       """Convert HTML to markdown."""
       return html2text.html2text(html)

def web_search(query: str, max_results: int = 20) -> list[dict]:
    """Raw DuckDuckGo results. Returns list of dicts; no markdown here."""
    try:
        response = client.search(
        query=query,
        search_depth="advanced",
        include_favicon=True,
        include_usage=True
        )
        # print(response)
        return(response)
    except Exception as e:
        print(f"ERROR: {e} ")

def fetch_page(url: str) -> str:

    headers = {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Referer": "https://www.google.com/",
                }

    html = requests.get(url, headers=headers, timeout=15).text
    markdown = md(html)
    return markdown

def load_seen() -> dict[str, str]:
    """Return {} if file missing or empty/corrupt."""
    if not DATA_FILE.exists():
        return {}
    try:
        return json.loads(DATA_FILE.read_text())
    except (json.JSONDecodeError, ValueError):
        return {}


def save_seen(seen: dict[str, str]) -> None:
    DATA_FILE.write_text(json.dumps(seen, indent=2))


def is_seen(url: str, seen: dict[str, str]) -> bool:
    return url in seen


def mark_seen(url: str, seen: dict[str, str]) -> None:
    seen[url] = datetime.now(timezone.utc).isoformat()

import os, smtplib, ssl

def send_email(alert_list: str, query: str, work_email: str):
   msg = EmailMessage()
   msg["From"] = "Daily Job Search Script"
   msg["To"] = f"{work_email}"
   msg["Subject"] = "New jobs today {datetime.now(timzeone.utc).isoformat()}"
   msg.set_content(f"Here are today's net-new job links for {query}\n")

   with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as server:
       server.login(os.environ["GMAIL_USER"], os.environ["GMAIL_APP_PASSWORD"])
       server.send_message(msg)


def main():
    alert_links = []
    seen = load_seen()
    configure_logging()
    for link in ats_links:
        search_query = f"site:{link} {skills_query_string}"
        # print(f"SEARCH QUERY: {search_query}")
        results = web_search(search_query)
        if results:
            # print(f"\n---\nRESULTS:\n---\n{search_query}")
            for result in results['results']:
                url = result['url']
                if is_seen(url, seen):
                    # print("Already seen:", url)
                    continue

                alert_links.append({"link": url, "time": datetime.now(timezone.utc).isoformat()})
                mark_seen(url, seen)
                save_seen(seen)
                print(alert_links[-1]["link"])

                result["markdown"] = fetch_page(url)
                # print(f"\nMARKDOWN:\n---\n{result['markdown']}")
        else:
            print(f"No Results for search query: {search_query}")
        # print(results)
        time.sleep(10)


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
