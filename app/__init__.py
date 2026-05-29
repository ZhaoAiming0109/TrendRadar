import sys
from pathlib import Path
from flask import Flask
from app.config import Config
from app.database import init_db, close_db


def create_app():
    Config.init()

    # Determine correct paths for templates and static (handle PyInstaller bundle)
    if getattr(sys, 'frozen', False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).parent

    app = Flask(
        __name__,
        template_folder=str(base / 'templates'),
        static_folder=str(base / 'static'),
        static_url_path='/static'
    )
    app.config['JSON_AS_ASCII'] = False
    app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False

    # Initialize database
    init_db()

    # Load user settings from DB into Config
    from app import models
    from app.config import Config as Cfg
    models.init_default_settings()
    Cfg.load_from_db(models)

    # Initialize jieba
    from app.services.tokenizer import Tokenizer
    tokenizer = Tokenizer(Config.DICT_PATH, Config.STOPWORDS_PATH)
    app.tokenizer = tokenizer

    # Seed default RSS sources on first run
    models.seed_default_sources()

    # Register routes
    from app.routes.pages import pages_bp
    from app.routes.api import api_bp
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    # Setup cleanup scheduler
    from apscheduler.schedulers.background import BackgroundScheduler
    from app.services.cleanup import CleanupService
    scheduler = BackgroundScheduler()
    cleanup = CleanupService()
    scheduler.add_job(
        lambda: cleanup.cleanup(Config.ARTICLE_RETENTION_DAYS),
        'cron', hour=3, minute=0
    )
    scheduler.start()
    app.scheduler = scheduler

    # Teardown
    app.teardown_appcontext(lambda exc: close_db())

    return app
