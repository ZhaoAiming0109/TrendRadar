import os
import time
import threading
from datetime import date
from flask import Blueprint, request, jsonify, current_app
from app import models
from app.config import Config
from app.services.collector import RSSCollector, get_collection_state, _collection_state

api_bp = Blueprint('api', __name__, url_prefix='/api')

# Global heartbeat tracker
_last_heartbeat = time.time()


def record_heartbeat():
    global _last_heartbeat
    _last_heartbeat = time.time()


def get_last_heartbeat():
    return _last_heartbeat


# ─── System ─────────────────────────────────────────────────────

@api_bp.route('/status')
def status():
    sources = models.get_all_sources(enabled_only=False)
    enabled = [s for s in sources if s['enabled']]
    ok_count = sum(1 for s in enabled if s.get('last_status') == 'ok')

    source_stats = [{
        'id': s['id'],
        'name': s['name'],
        'status': s.get('last_status', '-'),
        'last_fetch': s.get('last_fetched_at'),
    } for s in enabled]

    return jsonify({
        'article_count': models.get_article_count(),
        'source_stats': source_stats,
        'sources_total': len(enabled),
        'sources_ok': ok_count,
        'collection_in_progress': _collection_state.get('in_progress', False),
    })


@api_bp.route('/heartbeat')
def heartbeat():
    record_heartbeat()
    return jsonify({'alive': True, 'server_time': time.time()})


@api_bp.route('/shutdown', methods=['POST'])
def shutdown():
    def delayed_exit():
        time.sleep(0.5)
        os._exit(0)
    threading.Thread(target=delayed_exit, daemon=True).start()
    return jsonify({'ok': True})


# ─── Collection ─────────────────────────────────────────────────

def _run_collection(domain=None):
    try:
        collector = RSSCollector()
        collector.smart_backfill(domain=domain)
        tokenizer = current_app.tokenizer
        processed = tokenizer.process_all_unprocessed()
        _collection_state['message'] += f'，分词处理 {processed} 篇'
    except Exception as e:
        _collection_state['in_progress'] = False
        _collection_state['message'] = f'采集出错: {str(e)[:200]}'


@api_bp.route('/collect', methods=['POST'])
def collect():
    global _collection_state
    if _collection_state.get('in_progress'):
        return jsonify({'task_id': 'busy', 'message': '采集正在进行中，请稍候...'})

    data = request.get_json(silent=True) or {}
    domain = data.get('domain', None)
    _collection_state = {
        'in_progress': True,
        'current': 0,
        'total': 0,
        'message': '启动采集...',
        'new_articles': 0,
        'source_results': [],
    }
    threading.Thread(target=_run_collection, args=(domain,), daemon=True).start()
    return jsonify({'task_id': 'started', 'message': '采集已启动'})


@api_bp.route('/collect/progress')
def collect_progress():
    return jsonify(get_collection_state())


# ─── Word Cloud ─────────────────────────────────────────────────

@api_bp.route('/wordcloud')
def wordcloud():
    domain = request.args.get('domain', None)
    hours = request.args.get('hours', 24, type=int)
    limit = request.args.get('limit', 100, type=int)
    words = models.get_wordcloud_data(domain=domain, hours=hours, limit=limit)
    return jsonify({'words': words})


@api_bp.route('/leaderboard')
def leaderboard():
    domain = request.args.get('domain', None)
    hours = request.args.get('hours', 24, type=int)
    limit = request.args.get('limit', 20, type=int)
    leaderboard = models.get_leaderboard(domain=domain, hours=hours, limit=limit)
    return jsonify({'leaderboard': leaderboard})


# ─── Articles ───────────────────────────────────────────────────

@api_bp.route('/articles')
def articles():
    word = request.args.get('word', '').strip()
    if not word:
        return jsonify({'articles': [], 'total': 0})

    domain = request.args.get('domain', None)
    days = request.args.get('days', 7, type=int)
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)

    arts, total = models.get_articles_by_word(word, domain=domain, days=days, limit=limit, offset=offset)
    return jsonify({'articles': arts, 'total': total})


# ─── AI Report ──────────────────────────────────────────────────

@api_bp.route('/report/generate', methods=['POST'])
def generate_report():
    data = request.get_json(silent=True) or {}
    tier = data.get('tier', 'brief')
    from app.services.reporter import WeeklyReporter
    reporter = WeeklyReporter()
    result = reporter.generate_report(tier=tier)
    return jsonify(result)


@api_bp.route('/report/latest')
def latest_report():
    report = models.get_latest_report()
    if report:
        return jsonify({'report': {
            'content': report['content'],
            'generated_at': report['generated_at'],
        }})
    return jsonify({'report': None})


# ─── Sources Management ─────────────────────────────────────────

@api_bp.route('/sources', methods=['GET'])
def list_sources():
    domain = request.args.get('domain', None)
    sources = models.get_all_sources(domain=domain, enabled_only=False)
    return jsonify({'sources': sources})


@api_bp.route('/sources', methods=['POST'])
def add_source():
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    url = data.get('url', '').strip()
    domain = data.get('domain', 'tech').strip()
    if not name or not url:
        return jsonify({'error': '名称和 URL 不能为空'}), 400
    if domain not in ('news', 'tech'):
        return jsonify({'error': '领域必须为 news 或 tech'}), 400

    source_id = models.add_source(name, url, domain)
    if source_id is None:
        return jsonify({'error': '添加失败，URL 可能已存在'}), 409
    source = models.get_source_by_id(source_id)
    return jsonify({'source': source}), 201


@api_bp.route('/sources/<int:source_id>', methods=['PUT'])
def update_source(source_id):
    data = request.get_json(silent=True) or {}
    allowed = {'name', 'url', 'domain', 'enabled', 'proxy_needed'}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return jsonify({'error': '无可更新的字段'}), 400
    models.update_source(source_id, **updates)
    source = models.get_source_by_id(source_id)
    return jsonify({'source': source})


@api_bp.route('/sources/<int:source_id>', methods=['DELETE'])
def delete_source(source_id):
    models.delete_source(source_id)
    return jsonify({'ok': True})


@api_bp.route('/sources/<int:source_id>/test', methods=['POST'])
def test_source(source_id):
    source = models.get_source_by_id(source_id)
    if not source:
        return jsonify({'success': False, 'error': '数据源不存在'}), 404
    collector = RSSCollector()
    try:
        new_count = collector.collect_from_source(source)
        return jsonify({'success': True, 'article_count': new_count})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)[:200]})


# ─── Settings ───────────────────────────────────────────────────

@api_bp.route('/settings', methods=['GET'])
def get_settings():
    settings = models.get_all_settings()
    settings['deepseek_api_key'] = Config.DEEPSEEK_API_KEY or ''
    return jsonify({'settings': settings})


@api_bp.route('/settings', methods=['PUT'])
def update_settings():
    data = request.get_json(silent=True) or {}

    if 'deepseek_api_key' in data:
        env_path = Config.BASE_DIR / '.env'
        existing = {}
        if env_path.exists():
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if '=' in line:
                        k, v = line.strip().split('=', 1)
                        existing[k] = v
        existing['DEEPSEEK_API_KEY'] = data['deepseek_api_key']
        with open(env_path, 'w', encoding='utf-8') as f:
            for k, v in existing.items():
                f.write(f"{k}={v}\n")
        Config.DEEPSEEK_API_KEY = data['deepseek_api_key']
        del data['deepseek_api_key']

    db_keys = {'wordcloud_hours', 'wordcloud_max_words', 'leaderboard_limit',
               'proxy_http', 'proxy_https', 'request_interval'}
    for key, value in data.items():
        if key in db_keys:
            models.set_setting(key, str(value))

    Config.load_from_db(models)
    return jsonify({'ok': True})


@api_bp.route('/deepseek/test', methods=['POST'])
def test_deepseek():
    from app.services.reporter import WeeklyReporter
    reporter = WeeklyReporter()
    return jsonify(reporter.test_connection())


# ─── Init ───────────────────────────────────────────────────────

@api_bp.route('/init')
def init():
    enabled_sources = models.get_all_sources(enabled_only=True)
    has_api_key = bool(Config.DEEPSEEK_API_KEY)
    last_ts = models.get_last_article_timestamp()
    return jsonify({
        'sources_enabled': len(enabled_sources),
        'has_api_key': has_api_key,
        'last_updated': last_ts,
        'article_count': models.get_article_count(),
    })
