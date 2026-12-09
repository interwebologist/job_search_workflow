import os
import json
import time
import logging
from ddgs import DDGS
from pathlib import Path
from dotenv import load_dotenv
from tavily import TavilyClient
from datetime import datetime, timezone
from ddgs.exceptions import DDGSException
from urllib.parse import urlsplit, urlunsplit
from typing import Annotated, List, Dict, Any, TypedDict

load_dotenv()
tavily_api_key = os.getenv("TAVILY_API_KEY")
if not tavily_api_key:
    raise RuntimeError("TAVILY_API_KEY not set in environment")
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
#             "jobs.lever.co",
             "jobs.ashbyhq.com"
#             "myworkdayjobs.com",
            ]

ats_query_string: str = " ".join(ats_links)

job_skill_keywords: list[str] = [
       "python",
       "kubernetes",
       "terraform",
       "aws",

   ]

skills_query_string: str = " ".join(job_skill_keywords)

def markdown_convertor(html: str) -> str:
       """Convert HTML to markdown."""
       return html2text.html2text(html)

def web_search(query: str, max_results: int = 20) -> list[dict]:
    """Raw DuckDuckGo results. Returns list of dicts; no markdown here."""
    # To install: pip install tavily-python
    try:
        response = client.search(
        query=query,
        search_depth="advanced",
        include_favicon=True,
        include_usage=True
        )
        print(response)
        return(response)
    except Exception as e:
        print(f"ERROR: {e} ")


    # try:     
    #     with DDGS() as ddgs:
    #         # results = ddgs.text(query, timelimit="w", backend="duckduckgo", max_results=max_results)
    #         results = ddgs.text(query, backend="auto", timeout = 15, max_results=max_results)
    #
    #     print(results)
    # except DDGSException as e:
    #     print(f"ERROR: {e}")
    #     return False
    
def fetch_page(url: str) -> str:
    """Fetch a page as markdown using Tavily Extract (renders JavaScript)."""
    response = client.extract(urls=[url])
    results = response.get("results", [])
    if not results:
        return ""
    return results[0].get("raw_content", "") or results[0].get("content", "")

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
    seen['href'] = datetime.now(timezone.utc).isoformat()

# --- example usage ---

def main():
    alert_links = []
    seen = load_seen()
    configure_logging()
    for link in ats_links:
        search_query = f"site:{link} {skills_query_string}"
        print(f"SEARCH QUERY: {search_query}")
        results = web_search(search_query)
        if results:
            print(f"\n---\nRESULTS:\n---\n{search_query}")
            for result in results['results']:
                if is_seen(result['url'], seen):
                    print("Already seen:", is_seen(result['url'], seen))
                else:
                    alert_links.append({"link" : result['url'], "time" : datetime.now(timezone.utc).isoformat()})
                    mark_seen(result, seen)
                    save_seen(seen)
                result["markdown"] = fetch_page(result['url'])
                print(f"\nMARKDOWN:\n---\n{result["markdown"]}")
        print(results)
        time.sleep(10)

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
