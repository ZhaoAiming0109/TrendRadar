const WordCloud = {
    chart: null,
    currentDomain: 'news',

    init(domId) {
        const dom = document.getElementById(domId);
        if (!dom) return;
        this.chart = echarts.init(dom);
        window.addEventListener('resize', () => this.chart?.resize());
    },

    async load(domain, hours = 24, limit = 100) {
        this.currentDomain = domain || 'news';
        const data = await API.getWordcloud(this.currentDomain, hours, limit);
        this.render(data.words);
    },

    render(words) {
        if (!this.chart) return;
        if (!words || words.length === 0) {
            this.chart.clear();
            return;
        }

        const colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
                         '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'];
        const option = {
            series: [{
                type: 'wordCloud',
                shape: 'rect',
                sizeRange: [14, 60],
                rotationRange: [-30, 30],
                gridSize: 8,
                layoutAnimation: true,
                textStyle: {
                    fontFamily: '"Microsoft YaHei","PingFang SC",sans-serif',
                    fontWeight: 'bold',
                    color: () => colors[Math.floor(Math.random() * colors.length)],
                },
                emphasis: {
                    textStyle: { shadowBlur: 8, shadowColor: '#333' },
                },
                data: words,
            }],
        };
        this.chart.setOption(option, true);

        this.chart.off('click');
        this.chart.on('click', (params) => {
            if (params.data && params.data.name) {
                onWordClicked(params.data.name);
            }
        });
    },
};
