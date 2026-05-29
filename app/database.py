import sqlite3
import threading
from contextlib import contextmanager
from app.config import Config


_local = threading.local()


def get_db() -> sqlite3.Connection:
    if not hasattr(_local, 'conn') or _local.conn is None:
        _local.conn = sqlite3.connect(str(Config.DATABASE_PATH))
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA foreign_keys=ON")
    return _local.conn


def close_db():
    if hasattr(_local, 'conn') and _local.conn is not None:
        _local.conn.close()
        _local.conn = None


@contextmanager
def transaction():
    db = get_db()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS sources (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            url             TEXT    NOT NULL UNIQUE,
            domain          TEXT    NOT NULL CHECK(domain IN ('news', 'tech')),
            enabled         INTEGER NOT NULL DEFAULT 1,
            proxy_needed    INTEGER NOT NULL DEFAULT -1,
            last_status     TEXT    DEFAULT NULL,
            last_fetched_at TIMESTAMP DEFAULT NULL,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS articles (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            url             TEXT    NOT NULL UNIQUE,
            title           TEXT    NOT NULL,
            summary         TEXT    DEFAULT '',
            content         TEXT    DEFAULT '',
            source_id       INTEGER REFERENCES sources(id) ON DELETE SET NULL,
            domain          TEXT    NOT NULL,
            published_at    TIMESTAMP DEFAULT NULL,
            fetched_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            processed       INTEGER NOT NULL DEFAULT 0
        );

        CREATE INDEX IF NOT EXISTS idx_articles_domain ON articles(domain);
        CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at);
        CREATE INDEX IF NOT EXISTS idx_articles_processed ON articles(processed);
        CREATE INDEX IF NOT EXISTS idx_articles_fetched ON articles(fetched_at);

        CREATE TABLE IF NOT EXISTS word_stats (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            word            TEXT    NOT NULL,
            frequency       INTEGER NOT NULL DEFAULT 1,
            date            DATE    NOT NULL,
            domain          TEXT    NOT NULL,
            UNIQUE(word, date, domain)
        );

        CREATE INDEX IF NOT EXISTS idx_word_stats_domain_date ON word_stats(domain, date);
        CREATE INDEX IF NOT EXISTS idx_word_stats_word ON word_stats(word);

        CREATE TABLE IF NOT EXISTS article_words (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            article_id      INTEGER NOT NULL REFERENCES articles(id) ON DELETE CASCADE,
            word            TEXT    NOT NULL,
            count           INTEGER NOT NULL DEFAULT 1
        );

        CREATE INDEX IF NOT EXISTS idx_article_words_word ON article_words(word);
        CREATE INDEX IF NOT EXISTS idx_article_words_article ON article_words(article_id);

        CREATE TABLE IF NOT EXISTS settings (
            key             TEXT    PRIMARY KEY,
            value           TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reports (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            content         TEXT    NOT NULL,
            word_count      INTEGER NOT NULL DEFAULT 0,
            generated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    db.commit()
