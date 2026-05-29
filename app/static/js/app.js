const App = {
    currentDomain: 'news',
    statsInterval: null,

    async init() {
        WordCloud.init('wordcloud-chart');

        this.setupEventListeners();
        this.setupHeartbeat();

        const initData = await API.getInit();

        if (initData.article_count === 0) {
            this.showLoading('首次采集数据，预计需 1-2 分钟...');
            await API.triggerCollect(null);
            this.pollCollectionProgress();
        } else {
            // Has cached data — load immediately, backfill runs in background
            this.loadDashboard();
        }

        this.startStatusPolling();
    },

    setupEventListeners() {
        // Domain tabs
        document.querySelectorAll('#nav-tabs .tab').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('#nav-tabs .tab').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.currentDomain = btn.dataset.domain;
                this.loadDashboard();
            });
        });

        // Refresh button
        document.getElementById('btn-refresh').addEventListener('click', async () => {
            this.showLoading('正在刷新...');
            await API.triggerCollect(this.currentDomain);
            this.pollCollectionProgress();
        });

        // Report button
        document.getElementById('btn-report').addEventListener('click', () => this.openReport());

        // Settings button
        document.getElementById('btn-settings').addEventListener('click', () => {
            this.showView('settings');
            Settings.init();
        });

        // Close article panel
        document.getElementById('btn-close-articles').addEventListener('click', () => ArticlePanel.hide());

        // Report modal close
        document.querySelector('.modal-close').addEventListener('click', () => this.closeReport());
        document.getElementById('report-modal').addEventListener('click', (e) => {
            if (e.target === document.getElementById('report-modal')) this.closeReport();
        });
        document.getElementById('btn-copy-report').addEventListener('click', () => this.copyReport());
        document.getElementById('btn-regenerate').addEventListener('click', () => this.generateReport());

        // Shutdown on tab close
        window.addEventListener('beforeunload', () => {
            navigator.sendBeacon('/api/shutdown');
        });
    },

    setupHeartbeat() {
        setInterval(async () => {
            try { await API.heartbeat(); } catch (e) { /* ignore */ }
        }, 3000);
    },

    showView(view) {
        document.getElementById('view-dashboard').classList.toggle('hidden', view !== 'dashboard');
        document.getElementById('view-settings').classList.toggle('hidden', view !== 'settings');
    },

    showLoading(message) {
        const overlay = document.getElementById('loading-overlay');
        const msg = document.getElementById('loading-message');
        if (overlay) overlay.classList.remove('hidden');
        if (msg) msg.textContent = message;
    },

    hideLoading() {
        const overlay = document.getElementById('loading-overlay');
        if (overlay) overlay.classList.add('hidden');
    },

    async pollCollectionProgress() {
        const poll = setInterval(async () => {
            try {
                const p = await API.getCollectProgress();
                const msg = document.getElementById('loading-message');
                if (msg) msg.textContent = p.message || '采集中...';

                if (!p.in_progress) {
                    clearInterval(poll);
                    this.hideLoading();
                    this.loadDashboard();
                }
            } catch (e) {
                // still retrying
            }
        }, 1000);
    },

    async loadDashboard() {
        try {
            WordCloud.load(this.currentDomain, 24, 100);
            Leaderboard.load(this.currentDomain, 24, 20);
        } catch (e) {
            console.error('Dashboard load error:', e);
        }
    },

    async updateStatusBar() {
        try {
            const s = await API.getStatus();
            document.getElementById('status-count').textContent = `已采集: ${s.article_count} 篇`;
            document.getElementById('status-sources').textContent = `${s.sources_ok}/${s.sources_total} 源正常`;
            document.getElementById('status-updated').textContent = '上次更新: 刚刚';
        } catch (e) { /* ignore */ }
    },

    startStatusPolling() {
        this.updateStatusBar();
        this.statsInterval = setInterval(() => this.updateStatusBar(), 30000);
    },

    async openReport() {
        const modal = document.getElementById('report-modal');
        modal.classList.remove('hidden');
        await this.generateReport();
    },

    async generateReport() {
        const content = document.getElementById('report-content');
        content.innerHTML = '<div class="report-loading">AI正在撰写周报...</div>';

        const tier = document.querySelector('input[name="report-tier"]:checked')?.value || 'brief';

        try {
            const r = await API.generateReport(tier);
            if (r.success) {
                content.innerHTML = renderMarkdown(r.content);
            } else {
                content.innerHTML = `<p style="color:var(--error);">${r.error}</p>`;
            }
        } catch (e) {
            content.innerHTML = '<p style="color:var(--error);">生成失败，请稍后重试</p>';
        }
    },

    closeReport() {
        document.getElementById('report-modal').classList.add('hidden');
    },

    async copyReport() {
        const content = document.getElementById('report-content').textContent;
        try {
            await navigator.clipboard.writeText(content);
            showToast('简报已复制到剪贴板', true);
        } catch (e) {
            showToast('复制失败', false);
        }
    },
};

// Markdown → HTML renderer
function renderMarkdown(md) {
    if (!md) return '';
    const lines = md.split('\n');
    let html = '';
    let inUl = false, inOl = false;

    function closeLists() {
        if (inOl) { html += '</ol>'; inOl = false; }
        if (inUl) { html += '</ul>'; inUl = false; }
    }

    for (const line of lines) {
        const trimmed = line.trim();

        // Blank line
        if (!trimmed) { closeLists(); continue; }

        // Headers
        let m = trimmed.match(/^### (.+)/);
        if (m) { closeLists(); html += `<h4>${inlineMarkdown(m[1])}</h4>`; continue; }
        m = trimmed.match(/^## (.+)/);
        if (m) { closeLists(); html += `<h3>${inlineMarkdown(m[1])}</h3>`; continue; }

        // Unordered list
        m = trimmed.match(/^[-*] (.+)/);
        if (m) {
            if (!inUl) { html += '<ul>'; inUl = true; }
            html += `<li>${inlineMarkdown(m[1])}</li>`;
            continue;
        }

        // Ordered list
        m = trimmed.match(/^\d+\. (.+)/);
        if (m) {
            if (!inOl) { html += '<ol>'; inOl = true; }
            html += `<li>${inlineMarkdown(m[1])}</li>`;
            continue;
        }

        // Paragraph
        closeLists();
        html += `<p>${inlineMarkdown(trimmed)}</p>`;
    }
    closeLists();
    return html;
}

function inlineMarkdown(text) {
    return text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/`(.+?)`/g, '<code>$1</code>');
}

// Global word click handler
function onWordClicked(word) {
    ArticlePanel.show(word, App.currentDomain);
}

// Global toast
function showToast(message, success = true) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = message;
    toast.className = success ? 'show success' : 'show error';
    setTimeout(() => { toast.className = ''; }, 3000);
}

// Start app
document.addEventListener('DOMContentLoaded', () => App.init());
