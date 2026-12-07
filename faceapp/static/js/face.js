/* 识别页：抓拍上传 → 展示结果 */
(function () {
    'use strict';

    const config = document.getElementById('recognizeConfig');
    if (!config) return;

    const url = config.dataset.url;
    const card = document.getElementById('resultCard');
    const title = document.getElementById('resultTitle');
    const message = document.getElementById('resultMessage');
    const personBox = document.getElementById('personBox');
    const personName = document.getElementById('personName');
    const personCode = document.getElementById('personCode');
    const personDept = document.getElementById('personDept');
    const distance = document.getElementById('resultDistance');
    const similarity = document.getElementById('resultSimilarity');
    const logId = document.getElementById('resultLogId');
    const time = document.getElementById('resultTime');
    const shot = document.getElementById('resultShot');
    const btnCapture = document.getElementById('btnCapture');
    const hint = document.getElementById('cameraHint');

    const TITLES = {
        success: '识别成功',
        low: '相似度偏低',
        unmatched: '未查询到人员',
        no_face: '未检测到人脸',
        multi_face: '检测到多张人脸',
        too_small: '人脸过小'
    };

    function reset() {
        card.dataset.result = 'idle';
        title.textContent = '识别中…';
        message.textContent = '正在上传并比对人脸特征，请稍候。';
        personBox.classList.add('d-none');
        distance.textContent = '-';
        similarity.textContent = '-';
        logId.textContent = '-';
        time.textContent = '-';
        shot.classList.add('d-none');
    }

    function render(data) {
        card.dataset.result = data.result;
        title.textContent = TITLES[data.result] || '识别结果';
        message.textContent = data.message;

        if (data.person) {
            personName.textContent = data.person.name;
            personCode.textContent = data.person.code;
            personDept.textContent = data.person.department;
            personBox.classList.remove('d-none');
        } else {
            personBox.classList.add('d-none');
        }

        distance.textContent = data.distance === null || data.distance === undefined
            ? '-'
            : data.distance + '（阈值 ' + data.threshold + '）';
        similarity.textContent = data.similarity === null || data.similarity === undefined
            ? '-'
            : data.similarity + '%';
        logId.textContent = data.log_id === null || data.log_id === undefined
            ? '-'
            : '#' + data.log_id;
        time.textContent = data.created_at || '-';

        if (data.image_url) {
            shot.src = data.image_url;
            shot.classList.remove('d-none');
        }
    }

    async function captureAndRecognize() {
        if (!window.Camera) return;
        reset();
        btnCapture.disabled = true;
        hint.textContent = '识别中…';

        try {
            const blob = await window.Camera.capture();
            if (!blob) {
                throw new Error('画面尚未就绪，请稍后再试');
            }
            const form = new FormData();
            form.append('image', blob, 'capture.jpg');
            const data = await App.request(url, { method: 'POST', body: form });
            render(data);
        } catch (err) {
            card.dataset.result = 'no_face';
            title.textContent = '识别失败';
            message.textContent = err.message || '请求失败';
            App.toast(err.message || '识别失败', 'error');
        } finally {
            btnCapture.disabled = false;
            hint.textContent = '摄像头已开启';
        }
    }

    btnCapture.addEventListener('click', captureAndRecognize);
})();