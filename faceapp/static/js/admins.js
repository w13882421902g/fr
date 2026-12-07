/* 管理员管理：列表、新增、删除 */
(function () {
    'use strict';

    const config = document.getElementById('adminConfig');
    if (!config) return;

    const listUrl = config.dataset.list;
    const createUrl = config.dataset.create;

    const table = document.getElementById('adminTable');
    const pageInfo = document.getElementById('pageInfo');
    const pager = document.getElementById('pager');
    const keywordInput = document.getElementById('filterKeyword');

    const modalEl = document.getElementById('adminModal');
    const modal = new bootstrap.Modal(modalEl);
    const form = document.getElementById('adminForm');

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
            pageInfo.textContent = '共 ' + data.total + ' 个账号，第 ' + data.page +
                ' / ' + Math.max(data.pages, 1) + ' 页（超级管理员 ' + data.superuser_count + ' 个）';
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
            table.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">没有匹配的账号</td></tr>';
            return;
        }
        table.innerHTML = data.rows.map(function (row) {
            const role = row.is_superuser
                ? '<span class="badge badge-result badge-unmatched">超级管理员</span>'
                : row.is_staff
                    ? '<span class="badge badge-result badge-success">管理员</span>'
                    : '<span class="badge badge-result badge-neutral">普通用户</span>';
            const status = row.is_active
                ? '<span class="badge badge-result badge-success">正常</span>'
                : '<span class="badge badge-result badge-neutral">已停用</span>';
            const self = row.is_self ? ' <span class="text-muted small">（当前）</span>' : '';
            const action = row.is_self
                ? '<button class="btn btn-sm btn-outline-secondary" disabled>不可删除</button>'
                : '<button class="btn btn-sm btn-outline-danger" data-id="' + row.id + '">删除</button>';
            return '<tr>' +
                '<td class="fw-medium">' + esc(row.username) + self + '</td>' +
                '<td class="small text-muted">' + (esc(row.email) || '-') + '</td>' +
                '<td>' + role + '</td>' +
                '<td>' + status + '</td>' +
                '<td class="small text-muted">' + esc(row.last_login) + '</td>' +
                '<td class="small text-muted">' + esc(row.date_joined) + '</td>' +
                '<td class="text-end">' + action + '</td>' +
                '</tr>';
        }).join('');
    }

    table.addEventListener('click', async function (event) {
        const btn = event.target.closest('button[data-id]');
        if (!btn) return;
        const row = rows[btn.dataset.id];
        if (!row) return;
        const tip = row.is_superuser
            ? '确定删除超级管理员 "' + row.username + '"？'
            : '确定删除管理员 "' + row.username + '"？';
        if (!confirm(tip + '\n删除后该账号立即无法登录。')) return;
        btn.disabled = true;
        try {
            await App.request('/api/admins/' + row.id + '/delete/', { method: 'POST' });
            App.toast('已删除账号 ' + row.username, 'success');
            load();
        } catch (err) {
            App.toast(err.message, 'error');
            btn.disabled = false;
        }
    });

    document.getElementById('btnNewAdmin').addEventListener('click', function () {
        form.reset();
        modal.show();
    });

    form.addEventListener('submit', async function (event) {
        event.preventDefault();
        const submitBtn = form.querySelector('button[type="submit"]');
        const password = document.getElementById('adminPassword').value;
        const password2 = document.getElementById('adminPassword2').value;
        if (password !== password2) {
            App.toast('两次输入的密码不一致', 'error');
            return;
        }
        submitBtn.disabled = true;
        try {
            const data = await App.request(createUrl, {
                method: 'POST',
                body: {
                    username: document.getElementById('adminUsername').value.trim(),
                    email: document.getElementById('adminEmail').value.trim(),
                    password: password,
                    password2: password2,
                    role: document.getElementById('adminRole').value
                }
            });
            App.toast('已创建账号 ' + data.username, 'success');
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