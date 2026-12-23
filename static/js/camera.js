(function () {
  let stream = null;

  async function openCamera(videoEl, errEl) {
    errEl.classList.add("hidden");
    errEl.textContent = "";
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      errEl.textContent = "Trình duyệt không hỗ trợ truy cập Camera.";
      errEl.classList.remove("hidden");
      return false;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      videoEl.srcObject = stream;
      return true;
    } catch (err) {
      errEl.textContent = `Không thể mở Camera: ${err.message || err}`;
      errEl.classList.remove("hidden");
      return false;
    }
  }

  function closeCamera(videoEl) {
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    if (videoEl) {
      videoEl.srcObject = null;
    }
  }

  function captureFrame(videoEl) {
    if (!videoEl || !videoEl.videoWidth || !videoEl.videoHeight) {
      return null;
    }
    const c = document.createElement("canvas");
    c.width = videoEl.videoWidth;
    c.height = videoEl.videoHeight;
    const ctx = c.getContext("2d");
    ctx.drawImage(videoEl, 0, 0, c.width, c.height);
    return c.toDataURL("image/jpeg", 0.92);
  }

  window.DocScanCamera = { openCamera, closeCamera, captureFrame };
})();
