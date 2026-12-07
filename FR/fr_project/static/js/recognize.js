// 摄像头采集 → 抓拍 → base64 上传后台比对 → 渲染结果
(function () {
  const video = document.getElementById("video");
  const canvas = document.getElementById("canvas");
  const btnStart = document.getElementById("btn-start");
  const btnCapture = document.getElementById("btn-capture");
  const mirrorToggle = document.getElementById("mirror-toggle");
  const panel = document.getElementById("result-panel");
  const ctx = canvas.getContext("2d");

  let stream = null;
  let csrfToken = document.querySelector("[name=csrfmiddlewaretoken]");

  function getCsrf() {
    if (csrfToken) return csrfToken.value;
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  }

  // 预览镜像：CSS 水平翻转；抓拍时在 canvas 同步翻转，保证存图与所见一致
  function applyMirror() {
    video.classList.toggle("mirrored", mirrorToggle.checked);
  }

  mirrorToggle.addEventListener("change", applyMirror);
  applyMirror();

  btnStart.addEventListener("click", async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      video.srcObject = stream;
      btnCapture.disabled = false;
      panel.className = "result-panel idle";
      panel.innerHTML = "<p>摄像头已开启，请正对画面。</p>";
    } catch (err) {
      panel.className = "result-panel error";
      panel.innerHTML = "<p>无法打开摄像头：" + err.message + "</p>";
    }
  });

  btnCapture.addEventListener("click", () => {
    if (!stream) return;
    const w = video.videoWidth;
    const h = video.videoHeight;
    if (!w || !h) return;
    canvas.width = w;
    canvas.height = h;
    ctx.save();
    if (mirrorToggle.checked) {
      ctx.translate(w, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(video, 0, 0, w, h);
    ctx.restore();
    const dataUrl = canvas.toDataURL("image/jpeg", 0.85);

    panel.className = "result-panel loading";
    panel.innerHTML = "<p>正在后台比对…</p>";

    const form = new FormData();
    form.append("image", dataUrl);

    fetch(window.RECOGNIZE_API_URL, {
      method: "POST",
      headers: { "X-CSRFToken": getCsrf() },
      body: form,
    })
      .then((resp) => resp.json())
      .then(renderResult)
      .catch((err) => {
        panel.className = "result-panel error";
        panel.innerHTML = "<p>请求失败：" + err.message + "</p>";
      });
  });

  function renderResult(data) {
    if (data.result === "match") {
      panel.className = "result-panel match";
      panel.innerHTML =
        "<div class='badge match'>识别成功</div>" +
        "<p class='big'>" + data.name + "（" + data.employee_no + "）</p>" +
        "<p>相似度距离：" + data.distance + "（阈值 " + data.threshold + "）</p>" +
        "<a class='btn' href='/result/" + data.record_id + "/'>查看结果详情</a>";
    } else if (data.result === "no_face") {
      panel.className = "result-panel noface";
      panel.innerHTML = "<div class='badge noface'>未检测到人脸</div><p>" + data.message + "</p>";
    } else {
      panel.className = "result-panel unknown";
      panel.innerHTML =
        "<div class='badge unknown'>未匹配</div><p>" + data.message + "</p>" +
        (data.distance != null ? "<p>最近距离：" + data.distance + "</p>" : "");
    }
  }

  window.addEventListener("beforeunload", () => {
    if (stream) stream.getTracks().forEach((t) => t.stop());
  });
})();
