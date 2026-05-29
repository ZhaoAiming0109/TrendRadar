import os
import sys
from pathlib import Path
from dotenv import load_dotenv


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).parent.parent


def get_data_dir():
    data_dir = get_base_dir() / 'data'
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


class Config:
    BASE_DIR = get_base_dir()
    DATA_DIR = BASE_DIR / 'data'
    DATABASE_PATH = DATA_DIR / 'trendradar.db'
    STOPWORDS_PATH = DATA_DIR / 'stopwords.txt'
    DICT_PATH = DATA_DIR / 'industry_dict.txt'

    DEEPSEEK_API_KEY: str = ''
    DEEPSEEK_BASE_URL: str = 'https://api.deepseek.com/v1'
    PROXY_HTTP: str = ''
    PROXY_HTTPS: str = ''
    WORDCLOUD_HOURS: int = 24
    WORDCLOUD_MAX_WORDS: int = 100
    LEADERBOARD_LIMIT: int = 20
    REQUEST_INTERVAL: float = 2.5
    ARTICLE_RETENTION_DAYS: int = 30
    HEARTBEAT_TIMEOUT: int = 10

    @classmethod
    def init(cls):
        env_path = cls.BASE_DIR / '.env'
        if env_path.exists():
            load_dotenv(env_path)
        cls.DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', '')
        cls.DEEPSEEK_BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com/v1')

        # Ensure data directory exists
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)

    @classmethod
    def load_from_db(cls, db):
        """Load user preferences from the settings table."""
        for key in ['wordcloud_hours', 'wordcloud_max_words', 'leaderboard_limit',
                     'proxy_http', 'proxy_https', 'request_interval']:
            value = db.get_setting(key)
            if value is not None:
                if key == 'wordcloud_hours':
                    cls.WORDCLOUD_HOURS = int(value)
                elif key == 'wordcloud_max_words':
                    cls.WORDCLOUD_MAX_WORDS = int(value)
                elif key == 'leaderboard_limit':
                    cls.LEADERBOARD_LIMIT = int(value)
                elif key == 'proxy_http':
                    cls.PROXY_HTTP = value
                elif key == 'proxy_https':
                    cls.PROXY_HTTPS = value
                elif key == 'request_interval':
                    cls.REQUEST_INTERVAL = float(value)
