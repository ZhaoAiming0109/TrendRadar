const Leaderboard = {
    async load(domain, hours = 24, limit = 20) {
        const data = await API.getLeaderboard(domain, hours, limit);
        this.render(data.leaderboard);
    },

    render(items) {
        const list = document.getElementById('leaderboard-list');
        if (!list) return;
        if (!items || items.length === 0) {
            list.innerHTML = '<li style="color:#999;padding:12px;">暂无数据</li>';
            return;
        }
        list.innerHTML = items.map(item => `
            <li class="leaderboard-item" data-word="${item.word}">
                <span class="rank">${item.rank}</span>
                <span class="word">${item.word}</span>
                <span class="score">${item.article_count}篇</span>
            </li>
        `).join('');

        list.querySelectorAll('.leaderboard-item').forEach(li => {
            li.addEventListener('click', () => onWordClicked(li.dataset.word));
        });
    },
};
