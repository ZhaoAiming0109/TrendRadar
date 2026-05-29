import json
import requests
from app import models
from app.config import Config


class WeeklyReporter:

    TIERS = {
        'brief': {'word_count': '200-300字', 'max_tokens': 800, 'depth': '简洁精炼', 'topics': '2-3'},
        'medium': {'word_count': '500-700字', 'max_tokens': 1500, 'depth': '较为详细', 'topics': '3-5'},
        'detailed': {'word_count': '800-1200字', 'max_tokens': 2500, 'depth': '详尽深入', 'topics': '5-8'},
    }

    def __init__(self):
        self.api_key = Config.DEEPSEEK_API_KEY
        self.base_url = Config.DEEPSEEK_BASE_URL

    def build_prompt(self, tier='brief'):
        cfg = self.TIERS.get(tier, self.TIERS['brief'])
        top_words = models.get_top_words_for_report(days=7, limit=30)
        words_list = [w['word'] for w in top_words]
        summaries = models.get_article_summaries_for_words(words_list, days=7, max_per_word=3)

        hot_words_section = "\n".join(
            f"- {w['word']} (热度: {w['total']})" for w in top_words
        )

        summaries_section = ""
        for word, arts in summaries.items():
            if arts:
                summaries_section += f"\n## {word}\n"
                for a in arts:
                    title = a.get('title', '')[:150]
                    summary = (a.get('summary', '') or '')[:150]
                    summaries_section += f"- {title}\n  {summary}\n"

        prompt = f"""你是一位资深行业分析师。基于以下过去7天的行业热点词汇和相关文章摘要，撰写一份{cfg['word_count']}的"本周行业热点简报"。要求{cfg['depth']}，包含：1) 本周最热门的{cfg['topics']}个话题；2) 每个话题的核心事件简述；3) 值得关注的新趋势或突发现象。用中文输出，使用Markdown格式组织内容（标题、列表、加粗等）。直接输出简报正文，不要任何开场白、自我介绍、日期说明或署名。

热词列表：
{hot_words_section}

关联摘要：
{summaries_section}"""

        return prompt[:6000]

    def generate_report(self, tier='brief'):
        if not self.api_key:
            return {'success': False, 'error': '请先在设置中配置 DeepSeek API Key'}

        cfg = self.TIERS.get(tier, self.TIERS['brief'])
        prompt = self.build_prompt(tier)

        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': 'deepseek-chat',
                    'messages': [
                        {'role': 'system', 'content': '你是一位资深行业分析师，擅长撰写行业热点总结。直接输出简报内容，不要开场白、自我介绍、日期说明或署名。输出格式为Markdown。'},
                        {'role': 'user', 'content': prompt},
                    ],
                    'max_tokens': cfg['max_tokens'],
                    'temperature': 0.7,
                },
                timeout=120,
            )
            data = resp.json()

            if 'choices' in data and len(data['choices']) > 0:
                content = data['choices'][0]['message']['content']
                models.save_report(content)
                return {'success': True, 'content': content}
            else:
                error_msg = data.get('error', {}).get('message', '未知错误')
                return {'success': False, 'error': f'周报生成失败，请检查网络或 API Key 配置: {error_msg}'}

        except requests.exceptions.Timeout:
            return {'success': False, 'error': '周报生成失败，API 请求超时，请稍后重试'}
        except Exception as e:
            return {'success': False, 'error': f'周报生成失败，请检查网络或 API Key 配置: {str(e)[:200]}'}

    def test_connection(self):
        if not self.api_key:
            return {'success': False, 'message': 'API Key 未配置'}
        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': 'deepseek-chat',
                    'messages': [{'role': 'user', 'content': 'Hi'}],
                    'max_tokens': 5,
                },
                timeout=15,
            )
            if resp.status_code == 200:
                return {'success': True, 'message': '连接成功'}
            data = resp.json()
            error_msg = data.get('error', {}).get('message', f'HTTP {resp.status_code}')
            return {'success': False, 'message': error_msg}
        except Exception as e:
            return {'success': False, 'message': str(e)[:200]}
