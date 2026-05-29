import time
import threading
import datetime
import feedparser
import requests
from app import models
from app.config import Config

# Global collection state
_collection_state = {
    'in_progress': False,
    'current': 0,
    'total': 0,
    'message': '',
    'new_articles': 0,
    'source_results': [],
}


def get_collection_state():
    return dict(_collection_state)


class RSSCollector:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'TrendRadar/1.0 (RSS Reader; Personal Use)'
        })

    def _get_proxies(self, source):
        if source.get('proxy_needed', -1) != 1:
            return None
        http_proxy = Config.PROXY_HTTP or None
        https_proxy = Config.PROXY_HTTPS or None
        if not http_proxy and not https_proxy:
            return None
        return {'http': http_proxy, 'https': https_proxy or http_proxy}

    def detect_proxy_for_source(self, source):
        url = source['url']
        for use_proxy, label in [(False, 'direct'), (True, 'proxy')]:
            proxies = None
            if use_proxy:
                http = Config.PROXY_HTTP or None
                https = Config.PROXY_HTTPS or None
                if not http and not https:
                    continue
                proxies = {'http': http, 'https': https or http}
            try:
                resp = self.session.get(url, proxies=proxies, timeout=15)
                if resp.status_code == 200:
                    return 1 if use_proxy else 0
            except Exception:
                continue
        return -1

    def fetch_feed(self, source):
        proxies = self._get_proxies(source)
        resp = self.session.get(source['url'], proxies=proxies, timeout=30)
        if resp.status_code != 200:
            models.update_source_status(source['id'], f'error: HTTP {resp.status_code}')
            return []
        feed = feedparser.parse(resp.content)
        if feed.bozo and not feed.entries:
            bozo_msg = str(getattr(feed.bozo_exception, 'getMessage', lambda: '')())
            models.update_source_status(source['id'], f'error: {bozo_msg[:200]}')
            return []

        articles = []
        for entry in feed.entries[:50]:
            title = entry.get('title', '').strip()
            if not title:
                continue
            link = entry.get('link', '')
            summary = entry.get('summary', '') or entry.get('description', '')
            published = None
            for date_field in ['published_parsed', 'updated_parsed']:
                tp = entry.get(date_field)
                if tp:
                    try:
                        published = datetime.datetime(*tp[:6]).isoformat()
                    except Exception:
                        pass
                    break
            if not published:
                published = datetime.datetime.now().isoformat()

            articles.append({
                'title': title,
                'url': link,
                'summary': self._clean_html(summary),
                'published_at': published,
            })
        return articles

    def _clean_html(self, text):
        import re
        if not text:
            return ''
        text = re.sub(r'<[^>]+>', '', text)
        text = text.strip()
        return text[:2000]

    def extract_content(self, url, summary):
        try:
            from newspaper import Article
            article = Article(url)
            article.download()
            article.parse()
            if article.text and len(article.text) > 100:
                return article.text[:5000]
        except Exception:
            pass
        return summary

    def collect_from_source(self, source):
        try:
            articles = self.fetch_feed(source)
        except Exception as e:
            models.update_source_status(source['id'], f'error: {str(e)[:200]}')
            return 0

        new_count = 0
        domain = source.get('domain', 'tech')
        for article in articles:
            if not article.get('url'):
                continue
            if models.article_exists_by_url(article['url']):
                continue

            summary = article.get('summary', '')
            content = ''
            if not summary or len(summary) < 100:
                content = self.extract_content(article['url'], summary)

            aid = models.insert_article(
                url=article['url'],
                title=article['title'],
                summary=summary,
                content=content,
                source_id=source['id'],
                domain=domain,
                published_at=article['published_at'],
            )
            if aid:
                new_count += 1

        models.update_source_status(source['id'], 'ok')
        models.update_source_fetch_time(source['id'])
        return new_count

    def collect_all(self, domain=None, progress_callback=None):
        global _collection_state
        _collection_state['in_progress'] = True
        _collection_state['new_articles'] = 0
        _collection_state['source_results'] = []

        sources = models.get_all_sources(domain=domain, enabled_only=True)
        _collection_state['total'] = len(sources)
        _collection_state['current'] = 0

        total_new = 0
        for i, source in enumerate(sources):
            _collection_state['current'] = i + 1
            _collection_state['message'] = f'正在采集: {source["name"]} ({i+1}/{len(sources)})'

            if source['proxy_needed'] == -1 and Config.PROXY_HTTP:
                detected = self.detect_proxy_for_source(source)
                models.update_source(source['id'], proxy_needed=detected)

            new = self.collect_from_source(source)
            total_new += new
            _collection_state['new_articles'] = total_new
            _collection_state['source_results'].append({
                'name': source['name'],
                'new': new,
                'status': source.get('last_status', 'ok'),
            })

            if progress_callback:
                progress_callback(i + 1, len(sources), source['name'], new)

            time.sleep(Config.REQUEST_INTERVAL)

        _collection_state['in_progress'] = False
        _collection_state['message'] = f'采集完成，新增 {total_new} 篇文章'
        return {'total_new': total_new, 'source_results': _collection_state['source_results']}

    def smart_backfill(self, progress_callback=None):
        global _collection_state
        last_ts = models.get_last_article_timestamp()
        if last_ts is None:
            _collection_state['message'] = '首次采集数据，预计需 1-2 分钟...'
        else:
            _collection_state['message'] = '数据更新中，预计需 1-2 分钟...'
        return self.collect_all(progress_callback=progress_callback)
