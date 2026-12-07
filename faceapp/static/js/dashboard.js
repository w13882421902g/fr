/* 统计看板：ECharts 图表 + 排行表 */
(function () {
    'use strict';

    const config = document.getElementById('dashboardConfig');
    if (!config) return;

    const url = config.dataset.url;
    const esc = App.escapeHtml;
    let trendChart = null;
    let distChart = null;

    const SHORT = {
        success: '识别成功',
        low: '相似度偏低',
        unmatched: '未查询到',
        no_face: '未检测到人脸',
        multi_face: '多张人脸',
        too_small: '人脸过小'
    };

    function renderMetrics(today) {
        document.getElementById('metricTotal').textContent = today.total;
        document.getElementById('metricSuccess').textContent = today.success;
        document.getElementById('metricFailed').textContent = today.failed;
        document.getElementById('metricRate').textContent = today.rate + '%';
    }

    function renderTrend(week) {
        if (!trendChart) trendChart = echarts.init(document.getElementById('trendChart'));
        trendChart.setOption({
            grid: { left: 40, right: 20, top: 24, bottom: 32 },
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
            xAxis: {
                type: 'category',
                data: week.labels,
                axisLine: { lineStyle: { color: '#c9d3e3' } },
                axisLabel: { color: '#6b7785' }
            },
            yAxis: {
                type: 'value',
                minInterval: 1,
                splitLine: { lineStyle: { color: '#eef2f8' } },
                axisLabel: { color: '#6b7785' }
            },
            series: [{
                type: 'bar',
                barWidth: 26,
                data: week.counts,
                itemStyle: { color: '#2f6fed', borderRadius: [3, 3, 0, 0] },
                label: {
                    show: true,
                    position: 'top',
                    color: '#6b7785',
                    fontSize: 11
                }
            }]
        });
    }

    function renderDist(dist) {
        if (!distChart) distChart = echarts.init(document.getElementById('distChart'));
        const colors = {
            success: '#1f9d55',
            low: '#d99a00',
            unmatched: '#d9480f',
            no_face: '#8a97a8',
            multi_face: '#5b6b82',
            too_small: '#b3bed0'
        };
        distChart.setOption({
            tooltip: { trigger: 'item', formatter: '{b}: {c} 次 ({d}%)' },
            legend: {
                bottom: 0,
                textStyle: { fontSize: 11, color: '#6b7785' },
                itemWidth: 10,
                itemHeight: 10
            },
            series: [{
                type: 'pie',
                radius: ['42%', '66%'],
                center: ['50%', '44%'],
                avoidLabelOverlap: true,
                itemStyle: { borderColor: '#fff', borderWidth: 2 },
                label: { show: false },
                data: dist.map(function (item) {
                    return {
                        name: SHORT[item.result] || item.label,
                        value: item.count,
                        itemStyle: { color: colors[item.result] || '#8a97a8' }
                    };
                })
            }]
        });
    }

    function renderRank(ranking) {
        const table = document.getElementById('rankTable');
        if (!ranking.length) {
            table.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-3">暂无成功识别记录</td></tr>';
            return;
        }
        table.innerHTML = ranking.map(function (row, index) {
            return '<tr>' +
                '<td class="fw-semibold">' + (index + 1) + '</td>' +
                '<td>' + esc(row.code) + '</td>' +
                '<td>' + esc(row.name) + '</td>' +
                '<td class="text-muted small">' + esc(row.department) + '</td>' +
                '<td><span class="badge badge-success">' + row.count + ' 次</span></td>' +
                '</tr>';
        }).join('');
    }

    async function load() {
        try {
            const data = await App.request(url);
            document.getElementById('rangeText').textContent =
                '今日 ' + data.range.today + '，趋势区间 ' + data.range.start + ' 至 ' + data.range.end;
            renderMetrics(data.today);
            renderTrend(data.week);
            renderDist(data.distribution);
            renderRank(data.ranking);
        } catch (err) {
            App.toast(err.message, 'error');
        }
    }

    window.addEventListener('resize', function () {
        if (trendChart) trendChart.resize();
        if (distChart) distChart.resize();
    });

    document.getElementById('btnRefresh').addEventListener('click', load);
    load();
})();