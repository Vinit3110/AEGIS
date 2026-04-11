"""
AICS Ingestors: Fetchers — RSS, Reddit, GDELT API, GNews, Telegram
"""
import feedparser
import praw
import asyncio
import aiohttp
from typing import List, Dict, Any
from config import settings

RSS_FEEDS = [
    "http://feeds.reuters.com/reuters/worldNews",
    "http://feeds.bbci.co.uk/news/world/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"
]

async def fetch_rss() -> List[Dict[str, Any]]:
    """Fetch recent articles from world news RSS feeds."""
    articles = []
    loop = asyncio.get_event_loop()
    
    def _parse(url):
        return feedparser.parse(url)

    for url in RSS_FEEDS:
        try:
            feed = await asyncio.wait_for(loop.run_in_executor(None, _parse, url), timeout=10.0)
            for entry in feed.entries[:20]:  # Limit to 20
                articles.append({
                    "source": "rss",
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", ""),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", "")
                })
        except Exception as e:
            print(f"[Fetchers] RSSError on {url}: {e}")
    return articles


async def fetch_reddit() -> List[Dict[str, Any]]:
    """Fetch recent geopolitics posts from Reddit."""
    posts = []
    if not settings.REDDIT_CLIENT_ID or not settings.REDDIT_CLIENT_SECRET:
        print("[Fetchers] Reddit credentials missing, skipping Reddit.")
        return posts

    loop = asyncio.get_event_loop()
    
    def _fetch():
        reddit_posts = []
        reddit = praw.Reddit(
            client_id=settings.REDDIT_CLIENT_ID,
            client_secret=settings.REDDIT_CLIENT_SECRET,
            user_agent="aics-intel-app/1.0"
        )
        subreddits = ["worldnews", "geopolitics", "UkraineRussiaReport"]
        for subreddit in subreddits:
            for post in reddit.subreddit(subreddit).new(limit=25): # Limit to 25
                if post.score < 2:
                    continue
                reddit_posts.append({
                    "source": "reddit",
                    "title": post.title,
                    "text": post.selftext,
                    "url": post.url,
                    "score": post.score,
                    "created": post.created_utc
                })
        return reddit_posts

    try:
        posts = await asyncio.wait_for(loop.run_in_executor(None, _fetch), timeout=15.0)
    except Exception as e:
        print(f"[Fetchers] RedditError: {e}")
    
    return posts


async def fetch_gnews() -> List[Dict[str, Any]]:
    """Fetch recent geopolitics posts from GNews."""
    articles = []
    if not settings.GNEWS_API_KEY:
        print("[Fetchers] GNews API key missing, skipping GNews.")
        return articles

    try:
        url = f"https://gnews.io/api/v4/search?q=geopolitics+OR+conflict+OR+war&lang=en&max=20&apikey={settings.GNEWS_API_KEY}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=10) as r:
                if r.status == 200:
                    data = await r.json()
                    for item in data.get("articles", []):
                        articles.append({
                            "source": "gnews",
                            "title": item.get("title", ""),
                            "content": item.get("description", ""),
                            "url": item.get("url", ""),
                            "published": item.get("publishedAt", "")
                        })
    except Exception as e:
        print(f"[Fetchers] GNewsError: {e}")
    return articles


async def fetch_gdelt() -> List[Dict[str, Any]]:
    """Fetch recent structured events from GDELT v2 Events TSV."""
    articles = []
    
    import zipfile
    import io
    import json
    import pandas as pd
    from io import StringIO
    from datetime import datetime
    
    CAMEO_FILTER = {"14", "18", "19", "20"}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("http://data.gdeltproject.org/gdeltv2/lastupdate.txt", timeout=10) as r:
                lines = (await r.text()).strip().split("\n")
                csv_url = lines[0].split()[-1]

            async with session.get(csv_url, timeout=15) as r:
                raw_bytes = await r.read()

        if csv_url.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                csv_name = zf.namelist()[0]
                content = zf.read(csv_name).decode("utf-8", errors="replace")
        else:
            content = raw_bytes.decode("utf-8", errors="replace")

        df = pd.read_csv(
            StringIO(content), sep="\t", header=None, low_memory=False
        )

        for _, row in df.iterrows():
            if len(articles) >= 20:
                break
            try:
                code = str(row[28])[:2]
                if code not in CAMEO_FILTER:
                    continue

                actor1 = str(row[5]) if pd.notna(row[5]) else ""
                actor2 = str(row[15]) if pd.notna(row[15]) else ""
                location = str(row[53]) if pd.notna(row[53]) else ""
                
                # Encode metadata to JSON so analyst can extract structured fields
                metadata = {
                    "cameo": code,
                    "actor1": actor1,
                    "actor2": actor2,
                    "location": location
                }
                text = json.dumps(metadata)
                url = str(row[57]) if pd.notna(row[57]) else ""

                articles.append({
                    "source": "gdelt",
                    "title": text,
                    "url": url,
                    "seendate": datetime.utcnow().isoformat()
                })
            except Exception:
                continue

    except Exception as e:
        print(f"[Fetchers] GDELTError TSV: {e}")
        
    return articles
