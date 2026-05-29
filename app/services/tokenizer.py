import re
import jieba
from pathlib import Path
from collections import Counter
from opencc import OpenCC
from app import models


class Tokenizer:
    def __init__(self, dict_path, stopwords_path):
        self.stopwords = self._load_stopwords(stopwords_path)
        self._load_user_dict(dict_path)
        self._t2s = OpenCC('t2s')

    def _load_stopwords(self, path):
        path = Path(path)
        if not path.exists():
            return set()
        with open(path, 'r', encoding='utf-8') as f:
            return set(line.strip() for line in f if line.strip())

    def _load_user_dict(self, path):
        path = Path(path)
        if not path.exists():
            return
        try:
            jieba.load_userdict(str(path))
        except Exception:
            pass

    def _clean_text(self, text):
        text = re.sub(r'https?://\S+', '', text)
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'[^一-鿿\w]', ' ', text)
        return text

    def _normalize_en(self, w):
        """Normalize English word: case + de-pluralize acronyms."""
        if w == w.upper():
            # De-pluralize: LLMs -> LLM, APIs -> API (but keep single-char+before-S like AS, OS)
            if w.endswith('S') and len(w) > 3 and not w.endswith('SS'):
                return w[:-1]
            return w
        if w == w.lower():
            return w.upper()
        return w

    def tokenize(self, text):
        if not text:
            return []
        text = self._clean_text(text)
        text = self._t2s.convert(text)
        words = jieba.cut(text)
        result = []
        for w in words:
            w_orig = w.strip()
            if len(w_orig) < 2:
                continue
            w_lower = w_orig.lower()
            if w_lower in self.stopwords:
                continue
            if re.match(r'^\d+$', w_lower):
                continue
            # Reject all-lowercase English words (3+ chars)
            if re.match(r'^[a-z]+$', w_orig) and len(w_orig) > 2:
                continue
            # Reject capitalized English words (4+ chars): "Abstract", "Comments"
            if re.match(r'^[A-Z][a-z]+$', w_orig) and len(w_orig) > 3:
                continue

            # Normalize English case for display, keep Chinese/ch mixed as-is
            if re.match(r'^[a-zA-Z]+$', w_orig):
                result.append(self._normalize_en(w_orig))
            else:
                result.append(w_lower)
        return result

    def compute_word_frequencies(self, words):
        return dict(Counter(words))

    def process_article(self, article_id):
        article = dict(models.get_db().execute(
            "SELECT * FROM articles WHERE id = ?", (article_id,)
        ).fetchone())
        if not article:
            return

        text = f"{article.get('title', '')} {article.get('summary', '')} {article.get('content', '')}"
        words = self.tokenize(text)
        if not words:
            models.mark_article_processed(article_id)
            return

        word_counts = self.compute_word_frequencies(words)
        try:
            models.insert_article_words(article_id, word_counts)
        except Exception:
            models.delete_article_words_for_article(article_id)
            models.insert_article_words(article_id, word_counts)

        from datetime import date
        today = date.today().isoformat()
        domain = article.get('domain', 'tech')
        for word, count in word_counts.items():
            models.upsert_word_stats(word, count, today, domain)

        models.mark_article_processed(article_id)

    def process_all_unprocessed(self):
        articles = models.get_unprocessed_articles()
        count = 0
        for article in articles:
            try:
                self.process_article(article['id'])
                count += 1
            except Exception:
                pass
        return count
