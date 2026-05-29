const Settings = {
    async init() {
        this.setupTabs();

        const data = await API.getSettings();
        this.populateForm(data.settings);

        const sourcesData = await API.getSources();
        this.renderSourcesTable(sourcesData.sources);

        this.setupActions();
    },

    setupTabs() {
        document.querySelectorAll('.stab').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.stab').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                document.querySelectorAll('.stab-content').forEach(c => c.classList.add('hidden'));
                const target = document.getElementById(`stab-${btn.dataset.stab}`);
                if (target) target.classList.remove('hidden');
            });
        });
    },

    populateForm(settings) {
        document.getElementById('setting-hours').value = settings.wordcloud_hours || 24;
        document.getElementById('setting-max-words').value = settings.wordcloud_max_words || 100;
        document.getElementById('setting-proxy-http').value = settings.proxy_http || '';
        document.getElementById('setting-proxy-https').value = settings.proxy_https || '';
        document.getElementById('setting-api-key').value = settings.deepseek_api_key || '';
    },

    renderSourcesTable(sources) {
        const tbody = document.querySelector('#sources-table tbody');
        if (!tbody) return;
        tbody.innerHTML = sources.map(s => `
            <tr data-source-id="${s.id}">
                <td>${s.name}</td>
                <td style="max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${s.url}">${s.url}</td>
                <td>${s.domain === 'news' ? '新闻' : '科技/AI'}</td>
                <td><span class="${s.last_status === 'ok' ? 'status-ok' : (s.last_status ? 'status-error' : '')}">${s.last_status || '-'}</span></td>
                <td>${s.proxy_needed === 1 ? '需要' : s.proxy_needed === 0 ? '直连' : '未测'}</td>
                <td>${s.last_fetched_at || '-'}</td>
                <td>
                    <button class="btn-toggle" data-id="${s.id}" data-enabled="${s.enabled}">${s.enabled ? '禁用' : '启用'}</button>
                    <button class="btn-test-src" data-id="${s.id}">测试</button>
                    <button class="btn-delete-src" data-id="${s.id}">删除</button>
                </td>
            </tr>
        `).join('');

        tbody.querySelectorAll('.btn-toggle').forEach(btn => {
            btn.addEventListener('click', async () => {
                const id = parseInt(btn.dataset.id);
                const enabled = btn.dataset.enabled === '1';
                await API.updateSource(id, {enabled: enabled ? 0 : 1});
                Settings.init();
            });
        });
        tbody.querySelectorAll('.btn-test-src').forEach(btn => {
            btn.addEventListener('click', async () => {
                const id = parseInt(btn.dataset.id);
                btn.textContent = '...';
                try {
                    const r = await API.testSource(id);
                    showToast(r.success ? `测试成功，获取 ${r.article_count} 篇` : `测试失败: ${r.error}`, r.success);
                } catch (e) {
                    showToast('测试出错', false);
                }
                btn.textContent = '测试';
            });
        });
        tbody.querySelectorAll('.btn-delete-src').forEach(btn => {
            btn.addEventListener('click', async () => {
                if (!confirm('确定删除此数据源？')) return;
                const id = parseInt(btn.dataset.id);
                await API.deleteSource(id);
                Settings.init();
            });
        });
    },

    setupActions() {
        document.getElementById('btn-save-settings').addEventListener('click', () => this.save());
        document.getElementById('btn-test-proxy').addEventListener('click', () => this.testProxy());
        document.getElementById('btn-test-api').addEventListener('click', () => this.testApi());
        document.getElementById('btn-back-dashboard').addEventListener('click', () => App.showView('dashboard'));

        document.getElementById('btn-add-source').addEventListener('click', async () => {
            const name = prompt('数据源名称:');
            if (!name) return;
            const url = prompt('RSS URL:');
            if (!url) return;
            const domain = prompt('领域 (news 或 tech):', 'tech');
            if (!domain || !['news', 'tech'].includes(domain)) {
                alert('领域必须为 news 或 tech');
                return;
            }
            try {
                await API.addSource(name, url, domain);
                Settings.init();
                showToast('数据源已添加', true);
            } catch (e) {
                showToast('添加失败: ' + e.message, false);
            }
        });
    },

    collectFormData() {
        return {
            wordcloud_hours: document.getElementById('setting-hours').value,
            wordcloud_max_words: document.getElementById('setting-max-words').value,
            proxy_http: document.getElementById('setting-proxy-http').value,
            proxy_https: document.getElementById('setting-proxy-https').value,
            deepseek_api_key: document.getElementById('setting-api-key').value,
        };
    },

    async save() {
        await API.saveSettings(this.collectFormData());
        showToast('设置已保存', true);
    },

    async testProxy() {
        showToast('代理测试暂不可用，请通过数据源测试功能验证', false);
    },

    async testApi() {
        const btn = document.getElementById('btn-test-api');
        btn.textContent = '...';
        btn.disabled = true;
        try {
            const r = await API.testDeepseek();
            const el = document.getElementById('api-test-result');
            if (el) {
                el.textContent = r.message;
                el.style.color = r.success ? 'var(--success)' : 'var(--error)';
            }
        } catch (e) {
            showToast('测试失败', false);
        }
        btn.textContent = '测试连接';
        btn.disabled = false;
    },
};
