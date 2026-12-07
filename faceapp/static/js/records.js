/* 识别记录：筛选、分页、导出 */
(function () {
    'use strict';

    const config = document.getElementById('recordConfig');
    if (!config) return;

    const listUrl = config.dataset.list;
    const exportUrl = config.dataset.export;

    const table = document.getElementById('recordTable');
    const pageInfo = document.getElementById('pageInfo');
    const pager = document.getElementById('pager');
    const keyword = document.getElementById('filterKeyword');
    const resultSelect = document.getElementById('filterResult');
    const startInput = document.getElementById('filterStart');
    const endInput = document.getElementById('filterEnd');
    const btnExport = document.getElementById('btnExport');

    const state = { page: 1, size: 10, q: '', result: '', start: '', end: '' };
    const esc = App.escapeHtml;

    const BADGE = {
        success: 'badge-success',
        low: 'badge-low',
        unmatched: 'badge-unmatched',
        no_face: 'badge-neutral',
        multi_face: 'badge-neutral',
        too_small: 'badge-neutral'
    };

    /* 表格里用短标签，完整提示挂在 title 上，避免长文案撑爆列宽 */
    const SHORT = {
        success: '识别成功',
        low: '相似度偏低',
        unmatched: '未查询到',
        no_face: '未检测到人脸',
        multi_face: '多张人脸',
        too_small: '人脸过小'
    };

    function query() {
        return new URLSearchParams({
            page: state.page, size: state.size,
            q: state.q, result: state.result,
            start: state.start, end: state.end
        }).toString();
    }

    async function load() {
        table.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">加载中…</td></tr>';
        try {
            const data = await App.request(listUrl + '?' + query());
            if (!data.rows.length) {
                table.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">没有符合条件的记录</td></tr>';
            } else {
                table.innerHTML = data.rows.map(function (row) {
                    const person = row.person;
                    const thumb = row.image_url
                        ? '<img src="' + esc(row.image_url) + '" class="rounded" style="width:48px;height:48px;object-fit:cover" alt="抓拍">'
                        : '-';
                    return '<tr>' +
                        '<td class="text-muted">' + row.id + '</td>' +
                        '<td>' + thumb + '</td>' +
                        '<td>' + (person ? esc(person.name) : '<span class="text-muted">-</span>') + '</td>' +
                        '<td>' + (person ? esc(person.code) : '-') + '</td>' +
                        '<td class="small text-muted">' + (person ? esc(person.department) : '-') + '</td>' +
                        '<td><span class="badge badge-result ' + (BADGE[row.result] || 'badge-neutral') +
                        '" title="' + esc(row.result_text) + '">' + esc(SHORT[row.result] || row.result_text) + '</span></td>' +
                        '<td>' + (row.distance === null ? '-' : row.distance) + '</td>' +
                        '<td class="small">' + esc(row.operator) + '</td>' +
                        '<td class="small text-muted">' + esc(row.created_at) + '</td>' +
                        '</tr>';
                }).join('');
            }

            pageInfo.textContent = '共 ' + data.total + ' 条，第 ' + data.page + ' / ' + Math.max(data.pages, 1) + ' 页';
            App.renderPager(pager, data.page, data.pages, function (page) {
                state.page = page;
                load();
            });
            btnExport.href = exportUrl + '?' + query();
        } catch (err) {
            table.innerHTML = '<tr><td colspan="9" class="text-center text-danger py-4">' + esc(err.message) + '</td></tr>';
        }
    }

    function applyFilters() {
        state.q = keyword.value.trim();
        state.result = resultSelect.value;
        state.start = startInput.value;
        state.end = endInput.value;
        if (state.start && state.end && state.start > state.end) {
            App.toast('开始日期不能晚于结束日期', 'error');
            return;
        }
        state.page = 1;
        load();
    }

    document.getElementById('btnSearch').addEventListener('click', applyFilters);
    document.getElementById('btnReset').addEventListener('click', function () {
        keyword.value = '';
        resultSelect.value = '';
        startInput.value = '';
        endInput.value = '';
        state.q = ''; state.result = ''; state.start = ''; state.end = '';
        state.page = 1;
        load();
    });

    keyword.addEventListener('keydown', function (event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            applyFilters();
        }
    });

    load();
})();