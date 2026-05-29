const API = {
    baseUrl: window.location.origin,

    async _fetch(method, path, body) {
        const opts = {
            method,
            headers: body ? {'Content-Type': 'application/json'} : {},
        };
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(`${this.baseUrl}${path}`, opts);
        if (!res.ok) {
            const data = await res.json().catch(() => ({}));
            throw new Error(data.error || `API error: ${res.status}`);
        }
        return res.json();
    },

    get(path, params = {}) {
        const url = new URL(path, this.baseUrl);
        Object.entries(params).forEach(([k, v]) => {
            if (v !== null && v !== undefined && v !== '') url.searchParams.set(k, v);
        });
        return this._fetch('GET', url.pathname + url.search);
    },

    post(path, body = {}) { return this._fetch('POST', path, body); },
    put(path, body = {}) { return this._fetch('PUT', path, body); },
    del(path) { return this._fetch('DELETE', path); },

    // Convenience
    getStatus() { return this.get('/api/status'); },
    getInit() { return this.get('/api/init'); },
    getWordcloud(domain, hours, limit) { return this.get('/api/wordcloud', {domain, hours, limit}); },
    getLeaderboard(domain, hours, limit) { return this.get('/api/leaderboard', {domain, hours, limit}); },
    getArticles(word, domain, limit, offset) { return this.get('/api/articles', {word, domain, limit, offset}); },
    triggerCollect(domain) { return this.post('/api/collect', {domain}); },
    getCollectProgress() { return this.get('/api/collect/progress'); },
    generateReport(tier) { return this.post('/api/report/generate', {tier: tier || 'brief'}); },
    getLatestReport() { return this.get('/api/report/latest'); },
    getSources() { return this.get('/api/sources'); },
    addSource(name, url, domain) { return this.post('/api/sources', {name, url, domain}); },
    updateSource(id, data) { return this.put(`/api/sources/${id}`, data); },
    deleteSource(id) { return this.del(`/api/sources/${id}`); },
    testSource(id) { return this.post(`/api/sources/${id}/test`); },
    getSettings() { return this.get('/api/settings'); },
    saveSettings(data) { return this.put('/api/settings', data); },
    testDeepseek() { return this.post('/api/deepseek/test'); },
    heartbeat() { return this.get('/api/heartbeat'); },
};
