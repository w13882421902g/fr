/* 通用工具：提示条、请求封装、HTML 转义 */
(function () {
    'use strict';

    function toast(message, type) {
        const stack = document.getElementById('toastStack');
        if (!stack) {
            alert(message);
            return;
        }
        const tone = type === 'success' ? 'success' : type === 'error' ? 'danger' : 'info';
        const box = document.createElement('div');
        box.className = 'alert alert-' + tone + ' shadow-sm';
        box.textContent = message;
        stack.appendChild(box);
        setTimeout(function () {
            box.style.transition = 'opacity .3s';
            box.style.opacity = '0';
            setTimeout(function () { box.remove(); }, 320);
        }, 2600);
    }

    function csrf() {
        return window.CSRF_TOKEN || '';
    }

    /* 统一处理 status/data/error 三段式响应 */
    async function request(url, options) {
        const opts = options || {};
        const config = {
            method: opts.method || 'GET',
            headers: {},
            credentials: 'same-origin'
        };
        if (config.method !== 'GET') {
            config.headers['X-CSRFToken'] = csrf();
        }
        if (opts.body instanceof FormData) {
            config.body = opts.body;
        } else if (opts.body) {
            config.headers['Content-Type'] = 'application/json';
            config.body = JSON.stringify(opts.body);
        }

        let response;
        try {
            response = await fetch(url, config);
        } catch (e) {
            throw new Error('网络异常，请检查服务是否在运行');
        }

        if (response.status === 403) {
            throw new Error('会话已过期，请刷新页面后重新登录');
        }
        let payload;
        try {
            payload = await response.json();
        } catch (e) {
            throw new Error('服务返回格式异常（HTTP ' + response.status + '）');
        }
        if (!payload.status) {
            const err = new Error(payload.error || '操作失败');
            err.data = payload.data;
            throw err;
        }
        return payload.data;
    }

    function escapeHtml(value) {
        if (value === null || value === undefined) return '';
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    /* 分页器：总页数过多时只渲染当前页附近的窗口 */
    function renderPager(container, page, pages, onJump) {
        container.innerHTML = '';
        if (pages <= 1) return;

        const add = function (label, target, disabled, active) {
            const li = document.createElement('li');
            li.className = 'page-item' + (disabled ? ' disabled' : '') + (active ? ' active' : '');
            const a = document.createElement('a');
            a.className = 'page-link';
            a.href = '#';
            a.textContent = label;
            a.addEventListener('click', function (event) {
                event.preventDefault();
                if (!disabled && !active) onJump(target);
            });
            li.appendChild(a);
            container.appendChild(li);
        };

        add('上一页', page - 1, page <= 1, false);
        const start = Math.max(1, page - 2);
        const end = Math.min(pages, start + 4);
        for (let i = start; i <= end; i += 1) {
            add(String(i), i, false, i === page);
        }
        add('下一页', page + 1, page >= pages, false);
    }

    window.App = { toast: toast, request: request, escapeHtml: escapeHtml, renderPager: renderPager, csrf: csrf };
})();