/* 摄像头控制：打开、关闭、镜像、抓拍成 Blob */
(function () {
    'use strict';

    const video = document.getElementById('video');
    const placeholder = document.getElementById('cameraPlaceholder');
    const btnStart = document.getElementById('btnStart');
    const btnStop = document.getElementById('btnStop');
    const btnCapture = document.getElementById('btnCapture');
    const mirrorToggle = document.getElementById('mirrorToggle');
    const hint = document.getElementById('cameraHint');

    if (!video) return;  // 非识别页直接跳过

    let stream = null;
    const canvas = document.createElement('canvas');

    function applyMirror() {
        const on = !!(mirrorToggle && mirrorToggle.checked);
        video.classList.toggle('mirrored', on);
    }

    async function start() {
        if (stream) return;
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            App.toast('当前浏览器不支持摄像头，建议使用 Chrome 或 Edge', 'error');
            return;
        }
        try {
            // 优先请求前置摄像头，失败时不带约束再试一次
            try {
                stream = await navigator.mediaDevices.getUserMedia({
                    video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' },
                    audio: false
                });
            } catch (e) {
                stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
            }
            video.srcObject = stream;
            await video.play();
            video.classList.add('is-on');
            placeholder.classList.add('is-hidden');
            applyMirror();
            btnStart.disabled = true;
            btnStop.disabled = false;
            btnCapture.disabled = false;
            hint.textContent = '摄像头已开启';
        } catch (err) {
            const name = err && err.name ? err.name : '';
            let tip = '摄像头打开失败：' + (err.message || '未知错误');
            if (name === 'NotAllowedError') tip = '摄像头权限被拒绝，请在浏览器地址栏左侧允许摄像头';
            if (name === 'NotFoundError') tip = '未检测到可用摄像头设备';
            if (name === 'NotReadableError') tip = '摄像头被其他程序占用，请关闭其他占用摄像头的软件';
            App.toast(tip, 'error');
            hint.textContent = '摄像头未就绪';
        }
    }

    function stop() {
        if (!stream) return;
        stream.getTracks().forEach(function (track) { track.stop(); });
        stream = null;
        video.srcObject = null;
        video.classList.remove('is-on', 'mirrored');
        placeholder.classList.remove('is-hidden');
        btnStart.disabled = false;
        btnStop.disabled = true;
        btnCapture.disabled = true;
        hint.textContent = '摄像头已关闭';
    }

    /* 抓拍当前画面，返回 JPEG Blob。镜像开启时同步翻转，保证抓拍图与预览一致 */
    function capture() {
        if (!stream || !video.videoWidth) return Promise.resolve(null);
        const width = video.videoWidth;
        const height = video.videoHeight;
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.save();
        if (mirrorToggle && mirrorToggle.checked) {
            ctx.translate(width, 0);
            ctx.scale(-1, 1);
        }
        ctx.drawImage(video, 0, 0, width, height);
        ctx.restore();
        return new Promise(function (resolve) {
            canvas.toBlob(function (blob) { resolve(blob); }, 'image/jpeg', 0.92);
        });
    }

    btnStart.addEventListener('click', start);
    btnStop.addEventListener('click', stop);
    if (mirrorToggle) mirrorToggle.addEventListener('change', applyMirror);
    window.addEventListener('pagehide', stop);

    window.Camera = { start: start, stop: stop, capture: capture };
})();