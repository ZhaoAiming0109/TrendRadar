import datetime
from app.database import get_db


# ─── Sources ────────────────────────────────────────────────────

def get_all_sources(domain=None, enabled_only=True):
    db = get_db()
    query = "SELECT * FROM sources WHERE 1=1"
    params = []
    if domain:
        query += " AND domain = ?"
        params.append(domain)
    if enabled_only:
        query += " AND enabled = 1"
    query += " ORDER BY domain, id"
    return [dict(row) for row in db.execute(query, params).fetchall()]


def get_source_by_id(source_id):
    db = get_db()
    row = db.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
    return dict(row) if row else None


def add_source(name, url, domain, proxy_needed=-1):
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO sources (name, url, domain, proxy_needed) VALUES (?, ?, ?, ?)",
            (name, url, domain, proxy_needed)
        )
        db.commit()
        return cursor.lastrowid
    except Exception:
        return None


def update_source(source_id, **kwargs):
    db = get_db()
    allowed = {'name', 'url', 'domain', 'enabled', 'proxy_needed', 'last_status', 'last_fetched_at'}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [source_id]
    db.execute(f"UPDATE sources SET {set_clause} WHERE id = ?", values)
    db.commit()
    return True


def delete_source(source_id):
    db = get_db()
    db.execute("DELETE FROM sources WHERE id = ?", (source_id,))
    db.commit()
    return True


def seed_default_sources():
    """Insert built-in RSS sources if the sources table is empty."""
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
    if count > 0:
        return

    defaults = [
        # News domain
        ("FT中文网", "https://www.ftchinese.com/rss/feed", "news"),
        ("环球时报", "http://www.globaltimes.cn/rss/outbrain.xml", "news"),
        ("人民网", "http://www.people.com.cn/rss/politics.xml", "news"),
        ("中国日报中文", "https://www.chinadaily.com.cn/rss/china_rss.xml", "news"),
        ("端传媒", "https://theinitium.com/feed/", "news"),
        ("BBC中文网", "https://www.bbc.com/zhongwen/simp/index.xml", "news"),
        ("德国之声", "https://rss.dw.com/rdf/rss-chi-all", "news"),
        # Tech/AI domain
        ("OpenAI Blog", "https://openai.com/blog/rss.xml", "tech"),
        ("Google AI Blog", "https://blog.research.google/feeds/posts/default?alt=rss", "tech"),
        ("Google DeepMind", "https://deepmind.google/blog/rss.xml", "tech"),
        ("HuggingFace Blog", "https://huggingface.co/blog/feed.xml", "tech"),
        ("arXiv cs.AI", "https://rss.arxiv.org/rss/cs.AI", "tech"),
        ("MIT Technology Review", "https://www.technologyreview.com/feed/", "tech"),
        ("TechCrunch", "https://techcrunch.com/feed/", "tech"),
        ("Wired", "https://www.wired.com/feed/rss", "tech"),
        ("The Verge", "https://www.theverge.com/rss/index.xml", "tech"),
        ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "tech"),
        ("Hacker News", "https://hnrss.org/frontpage", "tech"),
        ("NVIDIA AI Blog", "https://blogs.nvidia.com/feed/", "tech"),
        ("Apple ML Research", "https://machinelearning.apple.com/rss.xml", "tech"),
        ("VentureBeat AI", "https://venturebeat.com/category/ai/feed/", "tech"),
        ("HackerNoon AI", "https://hackernoon.com/tagged/artificial-intelligence/feed", "tech"),
        ("机器之心 Synced", "https://syncedreview.com/feed/", "tech"),
        ("V2EX 创意", "https://www.v2ex.com/feed/tab/creative.xml", "tech"),
        ("V2EX 技术", "https://www.v2ex.com/feed/tab/tech.xml", "tech"),
        ("爱范儿", "https://www.ifanr.com/feed", "tech"),
        ("少数派", "https://sspai.com/feed", "tech"),
        ("美团技术团队", "https://tech.meituan.com/feed/", "tech"),
        ("Microsoft Dev Blog", "https://devblogs.microsoft.com/feed/", "tech"),
        ("Cloudflare Blog", "https://blog.cloudflare.com/rss/", "tech"),
        ("阮一峰的网络日志", "http://www.ruanyifeng.com/blog/atom.xml", "tech"),
    ]
    db.executemany(
        "INSERT INTO sources (name, url, domain) VALUES (?, ?, ?)",
        defaults
    )
    db.commit()


def get_sources_needing_proxy_detection():
    db = get_db()
    rows = db.execute("SELECT * FROM sources WHERE enabled = 1 AND proxy_needed = -1").fetchall()
    return [dict(row) for row in rows]


def update_source_status(source_id, status):
    update_source(source_id, last_status=status)


def update_source_fetch_time(source_id):
    update_source(source_id, last_fetched_at=datetime.datetime.now().isoformat())


# ─── Articles ───────────────────────────────────────────────────

def article_exists_by_url(url):
    db = get_db()
    row = db.execute("SELECT id FROM articles WHERE url = ?", (url,)).fetchone()
    return row is not None


def insert_article(url, title, summary, content, source_id, domain, published_at):
    db = get_db()
    try:
        cursor = db.execute(
            """INSERT INTO articles (url, title, summary, content, source_id, domain, published_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (url, title, summary or '', content or '', source_id, domain, published_at)
        )
        db.commit()
        return cursor.lastrowid
    except Exception:
        return None


def get_last_article_timestamp():
    db = get_db()
    row = db.execute("SELECT MAX(fetched_at) as ts FROM articles").fetchone()
    return row['ts'] if row else None


def get_unprocessed_articles(limit=None):
    db = get_db()
    query = "SELECT * FROM articles WHERE processed = 0 ORDER BY fetched_at"
    rows = db.execute(query).fetchall() if limit is None else db.execute(
        query + " LIMIT ?", (limit,)
    ).fetchall()
    return [dict(row) for row in rows]


def mark_article_processed(article_id):
    db = get_db()
    db.execute("UPDATE articles SET processed = 1 WHERE id = ?", (article_id,))
    db.commit()


def get_articles_by_word(word, domain=None, days=7, limit=50, offset=0):
    db = get_db()
    query = """
        SELECT DISTINCT a.*, s.name as source_name
        FROM articles a
        JOIN article_words aw ON a.id = aw.article_id
        LEFT JOIN sources s ON a.source_id = s.id
        WHERE aw.word = ?
          AND a.fetched_at >= datetime('now', ?)
    """
    params = [word, f'-{days} days']
    if domain:
        query += " AND a.domain = ?"
        params.append(domain)
    query += " ORDER BY a.fetched_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    rows = db.execute(query, params).fetchall()

    total_query = "SELECT COUNT(DISTINCT a.id) FROM articles a JOIN article_words aw ON a.id = aw.article_id WHERE aw.word = ? AND a.fetched_at >= datetime('now', ?)"
    total_params = [word, f'-{days} days']
    if domain:
        total_query += " AND a.domain = ?"
        total_params.append(domain)
    total = db.execute(total_query, total_params).fetchone()[0]
    return [dict(row) for row in rows], total


def delete_old_articles(retention_days=30):
    db = get_db()
    cursor = db.execute(
        "DELETE FROM articles WHERE fetched_at < datetime('now', ?)",
        (f'-{retention_days} days',)
    )
    db.commit()
    return cursor.rowcount


def get_article_count():
    db = get_db()
    return db.execute("SELECT COUNT(*) FROM articles").fetchone()[0]


# ─── Word Stats ─────────────────────────────────────────────────

def upsert_word_stats(word, frequency, date, domain):
    db = get_db()
    db.execute(
        """INSERT INTO word_stats (word, frequency, date, domain) VALUES (?, ?, ?, ?)
           ON CONFLICT(word, date, domain) DO UPDATE SET frequency = frequency + ?""",
        (word, frequency, date, domain, frequency)
    )
    db.commit()


def get_wordcloud_data(domain=None, hours=24, limit=100):
    db = get_db()
    query = """
        SELECT word, SUM(frequency) as value
        FROM word_stats
        WHERE datetime(date) >= datetime('now', ?)
    """
    params = [f'-{hours} hours']
    if domain:
        query += " AND domain = ?"
        params.append(domain)
    query += " GROUP BY word ORDER BY value DESC LIMIT ?"
    params.append(limit)
    rows = db.execute(query, params).fetchall()
    return [{'name': row['word'], 'value': row['value']} for row in rows]


def get_leaderboard(domain=None, hours=24, limit=20):
    db = get_db()
    query = """
        SELECT aw.word, COUNT(DISTINCT aw.article_id) as article_count
        FROM article_words aw
        JOIN articles a ON aw.article_id = a.id
        WHERE a.fetched_at >= datetime('now', ?)
    """
    params = [f'-{hours} hours']
    if domain:
        query += " AND a.domain = ?"
        params.append(domain)
    query += " GROUP BY aw.word ORDER BY article_count DESC LIMIT ?"
    params.append(limit)
    rows = db.execute(query, params).fetchall()
    return [
        {'rank': i + 1, 'word': row['word'], 'article_count': row['article_count']}
        for i, row in enumerate(rows)
    ]


def get_top_words_for_report(days=7, limit=30):
    db = get_db()
    rows = db.execute(
        """SELECT word, SUM(frequency) as total
           FROM word_stats
           WHERE datetime(date) >= datetime('now', ?)
           GROUP BY word ORDER BY total DESC LIMIT ?""",
        (f'-{days} days', limit)
    ).fetchall()
    return [{'word': row['word'], 'total': row['total']} for row in rows]


def get_article_summaries_for_words(words, days=7, max_per_word=3):
    db = get_db()
    result = {}
    for word in words:
        rows = db.execute(
            """SELECT a.title, a.summary, a.url, s.name as source_name
               FROM articles a
               JOIN article_words aw ON a.id = aw.article_id
               LEFT JOIN sources s ON a.source_id = s.id
               WHERE aw.word = ? AND a.fetched_at >= datetime('now', ?)
               ORDER BY a.fetched_at DESC LIMIT ?""",
            (word, f'-{days} days', max_per_word)
        ).fetchall()
        result[word] = [dict(row) for row in rows]
    return result


# ─── Article Words ──────────────────────────────────────────────

def insert_article_words(article_id, word_counts):
    db = get_db()
    db.executemany(
        "INSERT INTO article_words (article_id, word, count) VALUES (?, ?, ?)",
        [(article_id, word, count) for word, count in word_counts.items()]
    )
    db.commit()


def delete_article_words_for_article(article_id):
    db = get_db()
    db.execute("DELETE FROM article_words WHERE article_id = ?", (article_id,))
    db.commit()


# ─── Settings ───────────────────────────────────────────────────

def get_setting(key, default=None):
    db = get_db()
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row['value'] if row else default


def set_setting(key, value):
    db = get_db()
    db.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = ?",
        (key, str(value), str(value))
    )
    db.commit()


def get_all_settings():
    db = get_db()
    rows = db.execute("SELECT * FROM settings").fetchall()
    return {row['key']: row['value'] for row in rows}


def init_default_settings():
    defaults = {
        'wordcloud_hours': '24',
        'wordcloud_max_words': '100',
        'leaderboard_limit': '20',
        'proxy_http': '',
        'proxy_https': '',
        'request_interval': '2.5',
    }
    for key, value in defaults.items():
        if get_setting(key) is None:
            set_setting(key, value)


# ─── Reports ────────────────────────────────────────────────────

def save_report(content):
    db = get_db()
    word_count = len(content)
    cursor = db.execute(
        "INSERT INTO reports (content, word_count) VALUES (?, ?)",
        (content, word_count)
    )
    db.commit()
    return cursor.lastrowid


def get_latest_report():
    db = get_db()
    row = db.execute("SELECT * FROM reports ORDER BY generated_at DESC LIMIT 1").fetchone()
    return dict(row) if row else None
