/* 部门管理：列表、新增、编辑、删除 */
(function () {
    'use strict';

    const config = document.getElementById('deptConfig');
    if (!config) return;

    const listUrl = config.dataset.list;
    const createUrl = config.dataset.create;

    const table = document.getElementById('deptTable');
    const pageInfo = document.getElementById('pageInfo');
    const pager = document.getElementById('pager');
    const keywordInput = document.getElementById('filterKeyword');
    const modalEl = document.getElementById('deptModal');
    const modal = new bootstrap.Modal(modalEl);
    const form = document.getElementById('deptForm');

    const state = { page: 1, size: 10, q: '' };
    const esc = App.escapeHtml;
    let rows = {};

    async function load() {
        const params = new URLSearchParams({ page: state.page, size: state.size, q: state.q });
        table.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">加载中…</td></tr>';
        try {
            const data = await App.request(listUrl + '?' + params.toString());
            rows = {};
            data.rows.forEach(function (row) { rows[row.id] = row; });
            render(data);
            pageInfo.textContent = '共 ' + data.total + ' 个部门，第 ' + data.page +
                ' / ' + Math.max(data.pages, 1) + ' 页';
            App.renderPager(pager, data.page, data.pages, function (page) {
                state.page = page;
                load();
            });
        } catch (err) {
            table.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">' +
                esc(err.message) + '</td></tr>';
        }
    }

    function render(data) {
        if (!data.rows.length) {
            table.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">暂无部门，先新增一个吧</td></tr>';
            return;
        }
        table.innerHTML = data.rows.map(function (row) {
            const status = row.is_active
                ? '<span class="badge badge-result badge-success">启用</span>'
                : '<span class="badge badge-result badge-neutral">停用</span>';
            const count = row.person_count > 0
                ? '<span class="badge badge-result badge-low">' + row.person_count + ' 人</span>'
                : '<span class="text-muted small">0</span>';
            return '<tr>' +
                '<td class="fw-medium">' + esc(row.name) + '</td>' +
                '<td>' + count + '</td>' +
                '<td class="small text-muted">' + row.sort + '</td>' +
                '<td>' + status + '</td>' +
                '<td class="small text-muted">' + (esc(row.remark) || '-') + '</td>' +
                '<td class="small text-muted">' + esc(row.created_at) + '</td>' +
                '<td class="text-end">' +
                '<button class="btn btn-sm btn-outline-secondary me-1" data-action="edit" data-id="' + row.id + '">编辑</button>' +
                '<button class="btn btn-sm btn-outline-danger" data-action="delete" data-id="' + row.id + '">删除</button>' +
                '</td></tr>';
        }).join('');
    }

    table.addEventListener('click', async function (event) {
        const btn = event.target.closest('button[data-action]');
        if (!btn) return;
        const row = rows[btn.dataset.id];
        if (!row) return;

        if (btn.dataset.action === 'edit') {
            document.getElementById('deptModalTitle').textContent = '编辑部门';
            document.getElementById('deptId').value = row.id;
            document.getElementById('deptName').value = row.name;
            document.getElementById('deptSort').value = row.sort;
            document.getElementById('deptActive').value = row.is_active ? '1' : '0';
            document.getElementById('deptRemark').value = row.remark || '';
            modal.show();
            return;
        }

        let tip = '确定删除部门 "' + row.name + '"？';
        if (row.person_count > 0) {
            tip += '\n该部门下还有 ' + row.person_count + ' 名人员，需要先调整人员部门。';
            App.toast('该部门下还有 ' + row.person_count + ' 名人员，不能删除', 'error');
            return;
        }
        if (!confirm(tip)) return;
        btn.disabled = true;
        try {
            await App.request('/api/departments/' + row.id + '/delete/', { method: 'POST' });
            App.toast('已删除部门 ' + row.name, 'success');
            load();
        } catch (err) {
            App.toast(err.message, 'error');
            btn.disabled = false;
        }
    });

    document.getElementById('btnNewDept').addEventListener('click', function () {
        document.getElementById('deptModalTitle').textContent = '新增部门';
        document.getElementById('deptId').value = '';
        form.reset();
        document.getElementById('deptSort').value = 100;
        document.getElementById('deptActive').value = '1';
        modal.show();
    });

    form.addEventListener('submit', async function (event) {
        event.preventDefault();
        const id = document.getElementById('deptId').value;
        const payload = {
            name: document.getElementById('deptName').value.trim(),
            sort: document.getElementById('deptSort').value,
            is_active: document.getElementById('deptActive').value === '1',
            remark: document.getElementById('deptRemark').value.trim()
        };
        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        try {
            if (id) {
                const data = await App.request('/api/departments/' + id + '/update/', {
                    method: 'POST', body: payload
                });
                const moved = data.moved ? '，同步更新了 ' + data.moved + ' 名人员' : '';
                App.toast('已保存' + moved, 'success');
            } else {
                await App.request(createUrl, { method: 'POST', body: payload });
                App.toast('部门已新增', 'success');
            }
            modal.hide();
            load();
        } catch (err) {
            App.toast(err.message, 'error');
        } finally {
            submitBtn.disabled = false;
        }
    });

    document.getElementById('btnSearch').addEventListener('click', function () {
        state.q = keywordInput.value.trim();
        state.page = 1;
        load();
    });

    document.getElementById('btnReset').addEventListener('click', function () {
        keywordInput.value = '';
        state.q = '';
        state.page = 1;
        load();
    });

    keywordInput.addEventListener('keydown', function (event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            document.getElementById('btnSearch').click();
        }
    });

    load();
})();