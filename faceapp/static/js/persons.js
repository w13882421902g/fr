/* 人员管理：列表、增删改、人脸照片 */
(function () {
    'use strict';

    const config = document.getElementById('personConfig');
    if (!config) return;

    const listUrl = config.dataset.list;
    const createUrl = config.dataset.create;
    const table = document.getElementById('personTable');
    const pageInfo = document.getElementById('pageInfo');
    const pager = document.getElementById('pager');
    const keywordInput = document.getElementById('filterKeyword');
    const statusSelect = document.getElementById('filterStatus');

    const personModalEl = document.getElementById('personModal');
    const personModal = new bootstrap.Modal(personModalEl);
    const faceModalEl = document.getElementById('faceModal');
    const faceModal = new bootstrap.Modal(faceModalEl);

    const state = { page: 1, size: 8, keyword: '', status: '' };
    let currentPerson = null;

    const esc = App.escapeHtml;

    /* ---------- 列表 ---------- */
    async function load() {
        const params = new URLSearchParams({
            page: state.page, size: state.size,
            q: state.keyword, status: state.status
        });
        table.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">加载中…</td></tr>';
        try {
            const data = await App.request(listUrl + '?' + params.toString());
            renderRows(data);
            pageInfo.textContent = '共 ' + data.total + ' 条，第 ' + data.page + ' / ' + Math.max(data.pages, 1) + ' 页';
            App.renderPager(pager, data.page, data.pages, function (page) {
                state.page = page;
                load();
            });
        } catch (err) {
            table.innerHTML = '<tr><td colspan="7" class="text-center text-danger py-4">' + esc(err.message) + '</td></tr>';
        }
    }

    function renderRows(data) {
        if (!data.rows.length) {
            table.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">暂无数据</td></tr>';
            return;
        }
        table.innerHTML = data.rows.map(function (row) {
            const statusClass = row.status === 'active' ? 'badge-success' : 'badge-neutral';
            const faceBadge = row.face_count > 0
                ? '<span class="badge badge-success">已录入</span>'
                : '<span class="badge badge-neutral">未录入</span>';
            return '<tr>' +
                '<td class="fw-medium">' + esc(row.code) + '</td>' +
                '<td>' + esc(row.name) + '</td>' +
                '<td>' + esc(row.department) + '</td>' +
                '<td><span class="badge badge-result ' + statusClass + '">' + esc(row.status_text) + '</span></td>' +
                '<td>' + faceBadge + '</td>' +
                '<td class="text-muted small">' + (esc(row.remark) || '-') + '</td>' +
                '<td class="text-end">' +
                '<button class="btn btn-sm btn-outline-primary me-1" data-action="faces" data-id="' + row.id + '">人脸</button>' +
                '<button class="btn btn-sm btn-outline-secondary me-1" data-action="edit" data-id="' + row.id + '">编辑</button>' +
                '<button class="btn btn-sm btn-outline-danger" data-action="delete" data-id="' + row.id + '">删除</button>' +
                '</td></tr>';
        }).join('');
    }

    /* 表格上按 id 取行数据，避免把整行塞进 DOM 属性 */
    let rowCache = {};
    const originalRenderRows = renderRows;
    renderRows = function (data) {
        rowCache = {};
        data.rows.forEach(function (row) { rowCache[row.id] = row; });
        originalRenderRows(data);
    };

    table.addEventListener('click', function (event) {
        const btn = event.target.closest('button[data-action]');
        if (!btn) return;
        const id = Number(btn.dataset.id);
        const row = rowCache[id];
        if (!row) return;

        if (btn.dataset.action === 'edit') openEdit(row);
        if (btn.dataset.action === 'delete') removePerson(row);
        if (btn.dataset.action === 'faces') openFaces(row);
    });

    /* ---------- 新增 / 编辑 ---------- */
    const deptSelect = document.getElementById('personDept');
    const deptUrl = config.dataset.departments;
    let deptOptions = [];

    /* 每次打开弹窗都重新拉一次部门，保证刚在部门管理里新增的项能立刻选到 */
    async function loadDepartments(selected) {
        if (deptUrl) {
            try {
                const data = await App.request(deptUrl);
                deptOptions = data.rows || [];
            } catch (err) {
                deptOptions = [];
            }
        }
        deptSelect.innerHTML = '<option value="">请选择部门</option>' +
            deptOptions.map(function (item) {
                return '<option value="' + esc(item.name) + '">' + esc(item.name) + '</option>';
            }).join('');

        // 人员原部门若已被停用，临时补一个选项，避免编辑时把部门清空
        if (selected && !deptOptions.some(function (item) { return item.name === selected; })) {
            const option = document.createElement('option');
            option.value = selected;
            option.textContent = selected + '（已停用）';
            deptSelect.appendChild(option);
        }
        deptSelect.value = selected || '';
    }

    async function openCreate() {
        document.getElementById('personModalTitle').textContent = '新增人员';
        document.getElementById('personId').value = '';
        document.getElementById('personCode').value = '';
        document.getElementById('personName').value = '';
        document.getElementById('personStatus').value = 'active';
        document.getElementById('personRemark').value = '';
        await loadDepartments('');
        personModal.show();
    }

    async function openEdit(row) {
        document.getElementById('personModalTitle').textContent = '编辑人员';
        document.getElementById('personId').value = row.id;
        document.getElementById('personCode').value = row.code;
        document.getElementById('personName').value = row.name;
        document.getElementById('personStatus').value = row.status;
        document.getElementById('personRemark').value = row.remark || '';
        await loadDepartments(row.department);
        personModal.show();
    }

    document.getElementById('personForm').addEventListener('submit', async function (event) {
        event.preventDefault();
        const id = document.getElementById('personId').value;
        const payload = {
            code: document.getElementById('personCode').value,
            name: document.getElementById('personName').value,
            department: document.getElementById('personDept').value,
            status: document.getElementById('personStatus').value,
            remark: document.getElementById('personRemark').value
        };
        const submitBtn = this.querySelector('button[type="submit"]');
        submitBtn.disabled = true;
        try {
            if (id) {
                await App.request('/api/persons/' + id + '/update/', { method: 'POST', body: payload });
                App.toast('已保存修改', 'success');
            } else {
                await App.request(createUrl, { method: 'POST', body: payload });
                App.toast('人员已新增，请继续录入人脸', 'success');
            }
            personModal.hide();
            load();
        } catch (err) {
            App.toast(err.message, 'error');
        } finally {
            submitBtn.disabled = false;
        }
    });

    async function removePerson(row) {
        const ok = confirm('确定删除 "' + row.name + '"（' + row.code + '）？\n其已录入的人脸特征会一并删除，历史识别记录保留。');
        if (!ok) return;
        try {
            await App.request('/api/persons/' + row.id + '/delete/', { method: 'POST' });
            App.toast('已删除', 'success');
            load();
        } catch (err) {
            App.toast(err.message, 'error');
        }
    }

    /* ---------- 人脸照片 ---------- */
    const faceFile = document.getElementById('faceFile');
    const btnUploadFace = document.getElementById('btnUploadFace');
    const facePreview = document.getElementById('facePreview');
    const faceHint = document.getElementById('faceHint');
    const faceGrid = document.getElementById('faceGrid');
    const faceDrop = document.getElementById('faceDrop');
    const faceVideo = document.getElementById('faceVideo');
    const faceCanvas = document.getElementById('faceCanvas');
    const btnCameraOpen = document.getElementById('btnCameraOpen');
    const btnCameraSnap = document.getElementById('btnCameraSnap');
    const btnCameraClose = document.getElementById('btnCameraClose');

    let cameraStream = null;
    let capturedFile = null;

    function cameraOn() {
        return !!cameraStream;
    }

    function stopCamera() {
        if (cameraStream) {
            cameraStream.getTracks().forEach(function (track) { track.stop(); });
            cameraStream = null;
        }
        faceVideo.srcObject = null;
        faceVideo.classList.add('d-none');
        faceDrop.classList.remove('is-camera');
        btnCameraSnap.classList.add('d-none');
        btnCameraClose.classList.add('d-none');
        btnCameraOpen.classList.remove('d-none');
    }

    async function openCamera() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            App.toast('当前浏览器不支持调用摄像头，请改用上传图片，或用 127.0.0.1/localhost 打开系统', 'error');
            return;
        }
        btnCameraOpen.disabled = true;
        try {
            cameraStream = await navigator.mediaDevices.getUserMedia({
                video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } },
                audio: false
            });
            faceVideo.srcObject = cameraStream;
            await faceVideo.play();
            facePreview.classList.add('d-none');
            faceHint.classList.add('d-none');
            faceVideo.classList.remove('d-none');
            faceDrop.classList.add('is-camera');
            btnCameraSnap.classList.remove('d-none');
            btnCameraClose.classList.remove('d-none');
            btnCameraOpen.classList.add('d-none');
        } catch (err) {
            cameraStream = null;
            App.toast('无法打开摄像头：' + (err && err.name === 'NotAllowedError'
                ? '浏览器拒绝了摄像头权限，请在地址栏允许后重试'
                : '没有检测到可用摄像头或设备被占用'), 'error');
        } finally {
            btnCameraOpen.disabled = false;
        }
    }

    /* 拍下来的画面与预览一致（预览是镜像的，canvas 也做一次水平翻转） */
    function snapPhoto() {
        if (!cameraStream) return;
        const width = faceVideo.videoWidth || 0;
        const height = faceVideo.videoHeight || 0;
        if (!width || !height) {
            App.toast('摄像头还没准备好，请稍等一秒再拍', 'error');
            return;
        }
        faceCanvas.width = width;
        faceCanvas.height = height;
        const ctx = faceCanvas.getContext('2d');
        ctx.save();
        ctx.translate(width, 0);
        ctx.scale(-1, 1);
        ctx.drawImage(faceVideo, 0, 0, width, height);
        ctx.restore();

        faceCanvas.toBlob(function (blob) {
            if (!blob) {
                App.toast('拍照失败，请重试', 'error');
                return;
            }
            capturedFile = new File([blob], 'camera-' + Date.now() + '.jpg', { type: 'image/jpeg' });
            facePreview.src = URL.createObjectURL(blob);
            facePreview.classList.remove('d-none');
            faceHint.classList.add('d-none');
            stopCamera();
            btnUploadFace.disabled = false;
        }, 'image/jpeg', 0.92);
    }

    function resetFacePicker() {
        stopCamera();
        capturedFile = null;
        faceFile.value = '';
        facePreview.classList.add('d-none');
        facePreview.removeAttribute('src');
        faceHint.classList.remove('d-none');
        btnUploadFace.disabled = true;
    }

    async function openFaces(row) {
        currentPerson = row;
        document.getElementById('faceModalPerson').textContent = row.name + '（' + row.code + '）';
        resetFacePicker();
        faceModal.show();
        await loadFaces();
    }

    async function loadFaces() {
        if (!currentPerson) return;
        faceGrid.innerHTML = '<p class="text-muted small mb-0">加载中…</p>';
        try {
            const data = await App.request('/api/persons/' + currentPerson.id + '/faces/');
            if (!data.faces.length) {
                faceGrid.innerHTML = '<p class="text-muted small mb-0">还没有录入人脸照片</p>';
                return;
            }
            faceGrid.innerHTML = data.faces.map(function (face) {
                return '<div class="face-thumb">' +
                    '<img src="' + esc(face.image_url) + '" alt="人脸">' +
                    '<button class="face-del" data-face="' + face.id + '" title="删除">×</button>' +
                    '<div class="face-time">' + esc(face.created_at) + '</div>' +
                    '</div>';
            }).join('');
        } catch (err) {
            faceGrid.innerHTML = '<p class="text-danger small mb-0">' + esc(err.message) + '</p>';
        }
    }

    faceGrid.addEventListener('click', async function (event) {
        const btn = event.target.closest('button[data-face]');
        if (!btn) return;
        if (!confirm('删除后该人员无法被识别，确定继续？')) return;
        try {
            const data = await App.request('/api/faces/' + btn.dataset.face + '/delete/', { method: 'POST' });
            App.toast('已删除该人员的人脸照片', 'success');
            await loadFaces();
            load();
        } catch (err) {
            App.toast(err.message, 'error');
        }
    });

    faceDrop.addEventListener('click', function () {
        if (cameraOn()) return;   // 取景状态下点画面不弹文件选择
        faceFile.click();
    });

    btnCameraOpen.addEventListener('click', openCamera);
    btnCameraSnap.addEventListener('click', snapPhoto);
    btnCameraClose.addEventListener('click', function () {
        stopCamera();
        if (facePreview.classList.contains('d-none')) faceHint.classList.remove('d-none');
    });

    /* 关闭弹窗时释放摄像头，避免指示灯一直亮着 */
    faceModalEl.addEventListener('hidden.bs.modal', function () {
        resetFacePicker();
        currentPerson = null;
    });

    faceFile.addEventListener('change', function () {
        const file = faceFile.files[0];
        if (!file) return;
        capturedFile = null;
        const reader = new FileReader();
        reader.onload = function (event) {
            facePreview.src = event.target.result;
            facePreview.classList.remove('d-none');
            faceHint.classList.add('d-none');
            btnUploadFace.disabled = false;
        };
        reader.readAsDataURL(file);
    });

    btnUploadFace.addEventListener('click', async function () {
        const file = capturedFile || faceFile.files[0];
        if (!currentPerson || !file) return;
        stopCamera();
        btnUploadFace.disabled = true;
        btnUploadFace.textContent = '识别中…';
        try {
            const form = new FormData();
            form.append('image', file);
            const data = await App.request(
                '/api/persons/' + currentPerson.id + '/faces/add/',
                { method: 'POST', body: form }
            );
            App.toast(data.replaced
                ? '已覆盖原照片，人脸特征更新完成'
                : '录入成功，已提取人脸特征', 'success');
            resetFacePicker();
            await loadFaces();
            load();
        } catch (err) {
            App.toast(err.message, 'error');
            btnUploadFace.disabled = false;
        } finally {
            btnUploadFace.textContent = '上传并提取特征';
        }
    });

    /* ---------- 筛选 ---------- */
    document.getElementById('btnSearch').addEventListener('click', function () {
        state.keyword = keywordInput.value.trim();
        state.status = statusSelect.value;
        state.page = 1;
        load();
    });

    document.getElementById('btnReset').addEventListener('click', function () {
        keywordInput.value = '';
        statusSelect.value = '';
        state.keyword = '';
        state.status = '';
        state.page = 1;
        load();
    });

    keywordInput.addEventListener('keydown', function (event) {
        if (event.key === 'Enter') {
            event.preventDefault();
            document.getElementById('btnSearch').click();
        }
    });

    document.getElementById('btnNewPerson').addEventListener('click', openCreate);

    load();
})();