const ArticlePanel = {
    currentWord: null,
    currentDomain: null,
    total: 0,
    offset: 0,
    PAGE_SIZE: 30,

    async show(word, domain) {
        this.currentWord = word;
        this.currentDomain = domain;
        this.offset = 0;
        this.total = 0;
        const selectedEl = document.getElementById('selected-word');
        if (selectedEl) selectedEl.textContent = word;
        const panel = document.getElementById('article-panel');
        if (panel) panel.classList.remove('hidden');

        const list = document.getElementById('article-list');
        if (list) list.innerHTML = '<div class="article-loading">加载中...</div>';

        try {
            const data = await API.getArticles(word, domain, this.PAGE_SIZE, 0);
            this.total = data.total || 0;
            this.render(data.articles);
        } catch (e) {
            if (list) list.innerHTML = '<div class="article-error">加载失败</div>';
        }
    },

    async loadMore() {
        const list = document.getElementById('article-list');
        const btn = document.getElementById('btn-load-more');
        if (btn) { btn.textContent = '加载中...'; btn.disabled = true; }

        try {
            const data = await API.getArticles(this.currentWord, this.currentDomain, this.PAGE_SIZE, this.offset);
            this.append(data.articles);
        } catch (e) {
            if (btn) { btn.textContent = '加载更多'; btn.disabled = false; }
        }
    },

    render(articles) {
        const container = document.getElementById('article-list');
        if (!container) return;
        if (!articles || articles.length === 0) {
            container.innerHTML = '<div class="article-empty">暂无相关文章</div>';
            return;
        }
        this.offset = articles.length;
        container.innerHTML = articles.map(a => this._cardHtml(a)).join('');
        this._renderFooter();
        this._bindHotWordClicks(container);
    },

    append(articles) {
        const container = document.getElementById('article-list');
        if (!container || !articles || articles.length === 0) return;
        this.offset += articles.length;
        container.insertAdjacentHTML('beforeend', articles.map(a => this._cardHtml(a)).join(''));
        this._renderFooter();
        this._bindHotWordClicks(container);
    },

    _cardHtml(a) {
        return `
            <div class="article-card">
                <h4>
                    <a href="${this.escapeHtml(a.url)}" target="_blank" rel="noopener">
                        ${this.highlightWord(a.title, this.currentWord)}
                    </a>
                </h4>
                <div class="article-meta">
                    <span class="source">${this.escapeHtml(a.source_name || '')}</span>
                    <span class="time">${this.formatTime(a.published_at)}</span>
                </div>
                <p class="summary">${this.highlightWord(a.summary || '', this.currentWord)}</p>
            </div>`;
    },

    _renderFooter() {
        const container = document.getElementById('article-list');
        if (!container) return;
        // Remove old footer
        const old = container.querySelector('.article-footer');
        if (old) old.remove();

        const footer = document.createElement('div');
        footer.className = 'article-footer';
        if (this.offset < this.total) {
            const remaining = this.total - this.offset;
            footer.innerHTML = `<span>已显示 ${this.offset}/${this.total} 篇</span>
                <button id="btn-load-more" class="btn-small">加载更多 (${remaining})</button>`;
        } else {
            footer.innerHTML = `<span>共 ${this.total} 篇</span>`;
        }
        container.appendChild(footer);

        const btn = footer.querySelector('#btn-load-more');
        if (btn) btn.addEventListener('click', () => this.loadMore());
    },

    _bindHotWordClicks(container) {
        container.querySelectorAll('.hot-word-link').forEach(span => {
            span.addEventListener('click', () => onWordClicked(span.dataset.word));
        });
    },

    hide() {
        const panel = document.getElementById('article-panel');
        if (panel) panel.classList.add('hidden');
    },

    highlightWord(text, word) {
        if (!text || !word) return this.escapeHtml(text || '');
        let safe = this.escapeHtml(text);
        const safeWord = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        const re = new RegExp(`(${safeWord})`, 'gi');
        return safe.replace(re, '<span class="highlight">$1</span>');
    },

    escapeHtml(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    },

    formatTime(ts) {
        if (!ts) return '';
        try {
            const d = new Date(ts);
            const now = new Date();
            const diff = now - d;
            if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
            if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
            if (diff < 604800000) return `${Math.floor(diff / 86400000)}天前`;
            return d.toLocaleDateString('zh-CN');
        } catch (e) {
            return ts;
        }
    },
};
