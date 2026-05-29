from app import models
from app.config import Config


class CleanupService:
    def cleanup(self, retention_days=None):
        if retention_days is None:
            retention_days = Config.ARTICLE_RETENTION_DAYS
        deleted = models.delete_old_articles(retention_days)
        return {'deleted_articles': deleted}
