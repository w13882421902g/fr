// 录入页：文件上传 / 摄像头拍照 二选一
(function () {
  const sourceFile = document.getElementById("source-file");
  const sourceCamera = document.getElementById("source-camera");
  const fileInput = document.getElementById("file-input");
  const cameraBox = document.getElementById("enroll-camera-box");
  const video = document.getElementById("enroll-video");
  const canvas = document.getElementById("enroll-canvas");
  const preview = document.getElementById("enroll-preview");
  const snapBtn = document.getElementById("enroll-snap");
  const startBtn = document.getElementById("enroll-start");
  const mirrorToggle = document.getElementById("enroll-mirror");
  const hiddenImage = document.getElementById("camera-image");
  const form = document.getElementById("enroll-form");
  const ctx = canvas.getContext("2d");

  let stream = null;
  let snappedDataUrl = "";

  function toggleSource() {
    const useCamera = sourceCamera.checked;
    cameraBox.hidden = !useCamera;
    fileInput.required = !useCamera;
    if (useCamera) {
      fileInput.value = "";
    } else {
      snappedDataUrl = "";
      hiddenImage.value = "";
      preview.hidden = true;
      stopStream();
    }
  }

  function stopStream() {
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
  }

  // 预览镜像；抓拍时在 canvas 同步翻转
  function applyMirror() {
    video.classList.toggle("mirrored", mirrorToggle.checked);
  }

  sourceFile.addEventListener("change", toggleSource);
  sourceCamera.addEventListener("change", toggleSource);
  mirrorToggle.addEventListener("change", applyMirror);
  applyMirror();

  startBtn.addEventListener("click", async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      video.srcObject = stream;
      snapBtn.disabled = false;
    } catch (err) {
      alert("无法打开摄像头：" + err.message);
    }
  });

  snapBtn.addEventListener("click", () => {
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
    snappedDataUrl = canvas.toDataURL("image/jpeg", 0.9);
    hiddenImage.value = snappedDataUrl;
    preview.src = snappedDataUrl;
    preview.hidden = false;
  });

  form.addEventListener("submit", (e) => {
    const useCamera = sourceCamera.checked;
    if (useCamera && !snappedDataUrl) {
      e.preventDefault();
      alert("请先打开摄像头并拍照");
      return;
    }
    if (!useCamera && !fileInput.value) {
      e.preventDefault();
      alert("请选择要上传的照片");
    }
  });

  window.addEventListener("beforeunload", stopStream);
})();
