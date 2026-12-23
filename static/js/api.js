(function () {
  async function requestJson(url, options = {}) {
    const resp = await fetch(url, options);
    let data = null;
    try {
      data = await resp.json();
    } catch (_err) {
      throw {
        code: "NETWORK_ERROR",
        title: "Lỗi phản hồi từ máy chủ",
        detail: `HTTP ${resp.status}`,
        suggestion: "Kiểm tra máy chủ Flask có đang chạy bình thường hay không.",
      };
    }

    if (!resp.ok || (data && data.ok === false)) {
      const err = (data && data.error) || {
        code: "SERVER_ERROR",
        title: "Có lỗi xảy ra",
        detail: `HTTP ${resp.status}`,
        suggestion: "Vui lòng thử lại thao tác.",
      };
      throw err;
    }
    return data;
  }

  window.DocScanAPI = {
    scanFile(file) {
      const form = new FormData();
      form.append("file", file);
      return requestJson("/api/scan", { method: "POST", body: form });
    },
    scanBase64(imageB64, filename = "camera.jpg") {
      return requestJson("/api/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image_b64: imageB64, filename }),
      });
    },
    transformPage(pageId, payload) {
      return requestJson(`/api/pages/${encodeURIComponent(pageId)}/transform`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    },
    deletePage(pageId) {
      return requestJson(`/api/pages/${encodeURIComponent(pageId)}`, {
        method: "DELETE",
      });
    },
    runOcr(pageId, lang, psm = "auto", engine = "auto") {
      return requestJson(`/api/pages/${encodeURIComponent(pageId)}/ocr`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang, psm, engine }),
      });
    },
    exportPdf(payload) {
      return requestJson("/api/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    },
    getSettings() {
      return requestJson("/api/settings");
    },
    updateSettings(outputDir) {
      return requestJson("/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ output_dir: outputDir }),
      });
    },
    getHistory() {
      return requestJson("/api/history");
    },
  };
})();
