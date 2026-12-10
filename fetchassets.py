import sys
import requests
from bs4 import BeautifulSoup
import os
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
from difflib import SequenceMatcher
os.makedirs("site", exist_ok=True)

def getassets(url):
    assets = []
    # Fetching a junk endpoint to test the other endpoints
    junkres = requests.get(urljoin(url, "/junkendpoint123"))

    with sync_playwright() as p:

        # Setting up browser context and page
        browser = p.chromium.launch()
        browser_context = browser.new_context()
        page = browser_context.new_page()
        page.on("request", lambda request: assets.append({
            "url": request.url,
            "type": request.resource_type
        }) if request.resource_type in ["script", "stylesheet"] else None)
        try:
            page.goto(url, wait_until="domcontentloaded")
        except sync_playwright._impl._errors.Error as e:
            print("URL is blocking playwright and automated access. Please try a different URL.")
        # Fetching the initial assets
        for req in assets:
            try:
                res = requests.get(req["url"])
                res.raise_for_status()
                with open(os.path.join("site", os.path.basename(req["url"])), "wb") as f:
                    f.write(res.content)
            except requests.RequestException as e:
                print(f"Error fetching {req['url']}: {e}")

        # Testing difference endpoints
        endpoints = ["/robots.txt", "/sitemap.xml", "/favicon.ico", "/manifest.json", "/swagger.json"]
        for endpoint in endpoints:
            try:
                res = requests.get(urljoin(url, endpoint))
                res.raise_for_status()
                with open(os.path.join("site", os.path.basename(endpoint.strip("/"))), "wb") as f:
                    f.write(res.content)
            except requests.RequestException as e:
                print(f"Error fetching {endpoint}: {e}")

        # Iterating through the downloaded HTML files to fetch additional assets
        for file in os.listdir("site"):
            if file.endswith(".html"):
                soup = BeautifulSoup(open(os.path.join("site", file), "r", encoding="utf-8"), "html.parser")
                for tag in soup.find_all(["script", "link"]):
                    if tag.name == "script" and tag.get("src") or tag.name == "link" and tag.get("href") or tag.name == "a" and tag.get("href"):
                        try:
                            try:
                                res = requests.get(urljoin(url, tag["src"]))
                                res.raise_for_status()
                                if SequenceMatcher(None, res.text, junkres.text).ratio() > 0.9:
                                    continue
                                with open(os.path.join("site", os.path.basename(tag["src"])), "wb") as f:
                                    f.write(res.content)
                            except Exception as e:
                                print(f"Error fetching {tag['src']}: {e}")
                        except KeyError as e:
                            try:
                                res = requests.get(urljoin(url, tag["href"]))
                                res.raise_for_status()
                                if SequenceMatcher(None, res.text, junkres.text).ratio() > 0.9:
                                    continue
                                with open(os.path.join("site", os.path.basename(tag["href"])), "wb") as f:
                                    f.write(res.content)
                            except Exception as e:
                                print(f"Error fetching {tag['href']}: {e}")

        print(page.title())
        print(assets)
        print(page.locator("link, textarea, input"))
        print(page.get_by_role("link"))
        browser.close()
getassets(sys.argv[1])
