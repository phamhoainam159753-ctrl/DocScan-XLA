(function () {
  const api = window.DocScanAPI;
  const camera = window.DocScanCamera;

  const state = {
    pages: [],
    activeId: null,
    transformTimer: null,
  };

  const el = {
    alertContainer: document.getElementById("alertContainer"),
    ocrStatusBadge: document.getElementById("ocrStatusBadge"),
    ocrStatusDetail: document.getElementById("ocrStatusDetail"),
    outputDirBadge: document.getElementById("outputDirBadge"),
    outputDirInput: document.getElementById("outputDirInput"),
    dropZone: document.getElementById("dropZone"),
    fileInput: document.getElementById("fileInput"),
    selectFileBtn: document.getElementById("selectFileBtn"),
    openCameraBtn: document.getElementById("openCameraBtn"),
    pageStripSection: document.getElementById("pageStripSection"),
    pageCountLabel: document.getElementById("pageCountLabel"),
    pageStrip: document.getElementById("pageStrip"),
    workspaceSection: document.getElementById("workspaceSection"),
    detectBadge: document.getElementById("detectBadge"),
    fullImageBtn: document.getElementById("fullImageBtn"),
    resetCornersBtn: document.getElementById("resetCornersBtn"),
    applyCropBtn: document.getElementById("applyCropBtn"),
    processedPreview: document.getElementById("processedPreview"),
    processedSizeLabel: document.getElementById("processedSizeLabel"),
    rotateLeftBtn: document.getElementById("rotateLeftBtn"),
    rotateRightBtn: document.getElementById("rotateRightBtn"),
    rotateValue: document.getElementById("rotateValue"),
    brightnessRange: document.getElementById("brightnessRange"),
    brightnessValue: document.getElementById("brightnessValue"),
    contrastRange: document.getElementById("contrastRange"),
    contrastValue: document.getElementById("contrastValue"),
    modeButtons: document.getElementById("modeButtons"),
    sharpenCheck: document.getElementById("sharpenCheck"),
    resetEnhanceBtn: document.getElementById("resetEnhanceBtn"),
    stepsGrid: document.getElementById("stepsGrid"),
    ocrLangSelect: document.getElementById("ocrLangSelect"),
    ocrEngineSelect: document.getElementById("ocrEngineSelect"),
    ocrPsmSelect: document.getElementById("ocrPsmSelect"),
    runOcrBtn: document.getElementById("runOcrBtn"),
    copyOcrBtn: document.getElementById("copyOcrBtn"),
    ocrMeta: document.getElementById("ocrMeta"),
    ocrOutput: document.getElementById("ocrOutput"),
    docNameInput: document.getElementById("docNameInput"),
    exportModeSelect: document.getElementById("exportModeSelect"),
    exportPdfBtn: document.getElementById("exportPdfBtn"),
    exportResult: document.getElementById("exportResult"),
    refreshHistoryBtn: document.getElementById("refreshHistoryBtn"),
    historyList: document.getElementById("historyList"),
    cameraModal: document.getElementById("cameraModal"),
    cameraVideo: document.getElementById("cameraVideo"),
    cameraError: document.getElementById("cameraError"),
    closeCameraBtn: document.getElementById("closeCameraBtn"),
    capturePhotoBtn: document.getElementById("capturePhotoBtn"),
    settingsModal: document.getElementById("settingsModal"),
    openSettingsBtn: document.getElementById("openSettingsBtn"),
    closeSettingsBtn: document.getElementById("closeSettingsBtn"),
    saveSettingsBtn: document.getElementById("saveSettingsBtn"),
    loadingOverlay: document.getElementById("loadingOverlay"),
    loadingText: document.getElementById("loadingText"),
  };

  const editor = new window.CornerEditor(document.getElementById("cornerCanvas"));

  function setLoading(show, text = "Đang xử lý ảnh...") {
    el.loadingText.textContent = text;
    el.loadingOverlay.classList.toggle("hidden", !show);
  }

  function clearAlerts() {
    el.alertContainer.innerHTML = "";
  }

  function addAlert(kind, title, detail = "", suggestion = "", code = "") {
    const box = document.createElement("div");
    box.className = `alert-box alert-${kind}`;
    const body = document.createElement("div");
    const heading = document.createElement("strong");
    heading.textContent = code ? `[${code}] ${title}` : title;
    body.appendChild(heading);

    if (detail) {
      const p1 = document.createElement("div");
      p1.textContent = detail;
      body.appendChild(p1);
    }
    if (suggestion) {
      const p2 = document.createElement("div");
      p2.textContent = `Gợi ý: ${suggestion}`;
      body.appendChild(p2);
    }

    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "alert-close";
    closeBtn.textContent = "×";
    closeBtn.addEventListener("click", () => box.remove());

    box.appendChild(body);
    box.appendChild(closeBtn);
    el.alertContainer.appendChild(box);
  }

  function getActivePage() {
    return state.pages.find((p) => p.page_id === state.activeId) || null;
  }

  function renderStrip() {
    const count = state.pages.length;
    el.pageStripSection.classList.toggle("hidden", count === 0);
    el.workspaceSection.classList.toggle("hidden", count === 0);
    el.pageCountLabel.textContent = `${count} trang tài liệu`;
    el.pageStrip.innerHTML = "";

    state.pages.forEach((page, idx) => {
      const item = document.createElement("div");
      item.className = `page-thumb${page.page_id === state.activeId ? " active" : ""}`;
      item.addEventListener("click", () => selectPage(page.page_id));

      const img = document.createElement("img");
      img.src = page.thumb_b64;
      img.alt = `Trang ${idx + 1}`;
      item.appendChild(img);

      const label = document.createElement("span");
      label.textContent = `Trang ${idx + 1}`;
      item.appendChild(label);

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "thumb-del";
      delBtn.title = "Xóa trang";
      delBtn.textContent = "×";
      delBtn.addEventListener("click", (evt) => {
        evt.stopPropagation();
        removePage(page.page_id);
      });
      item.appendChild(delBtn);

      el.pageStrip.appendChild(item);
    });
  }

  function renderSteps(steps) {
    el.stepsGrid.innerHTML = "";
    const labels = [
      ["clahe", "Cân bằng sáng (Lab + CLAHE)"],
      ["morphology", "Hình thái học Close"],
      ["canny", "Phát hiện biên Canny"],
      ["detected", "Kết quả 4 góc tài liệu"],
    ];
    labels.forEach(([key, label]) => {
      if (!steps || !steps[key]) return;
      const card = document.createElement("div");
      card.className = "step-item";
      const img = document.createElement("img");
      img.src = steps[key];
      img.alt = label;
      const span = document.createElement("span");
      span.textContent = label;
      card.appendChild(img);
      card.appendChild(span);
      el.stepsGrid.appendChild(card);
    });
  }

  function syncControls(page) {
    const p = page.params;
    el.rotateValue.textContent = `${p.rotate}°`;
    el.brightnessRange.value = String(p.brightness);
    el.brightnessValue.textContent = String(p.brightness);
    el.contrastRange.value = String(p.contrast);
    el.contrastValue.textContent = Number(p.contrast).toFixed(2);
    el.sharpenCheck.checked = Boolean(p.sharpen);
    el.modeButtons.querySelectorAll("[data-mode]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === p.mode);
    });
    el.ocrOutput.value = page.ocr_text || "";
    el.ocrMeta.textContent = page.ocr_text ? `${page.ocr_text.length} ký tự` : "";
  }

  function selectPage(pageId) {
    const page = state.pages.find((p) => p.page_id === pageId);
    if (!page) return;
    state.activeId = pageId;
    renderStrip();

    el.detectBadge.textContent = page.detected
      ? `Tự động (${page.method})`
      : "Chỉnh 4 góc thủ công";
    el.detectBadge.className = `pill ${page.detected ? "pill-ok" : "pill-warn"}`;

    editor.load(page.original_b64, page.original_size, page.corners);
    el.processedPreview.src = page.processed_b64;
    el.processedSizeLabel.textContent = `${page.processed_size.width} × ${page.processed_size.height} px`;
    syncControls(page);
    renderSteps(page.steps);
  }

  async function removePage(pageId) {
    try {
      await api.deletePage(pageId);
    } catch (_err) {
      // Ignore if already absent in backend session
    }
    state.pages = state.pages.filter((p) => p.page_id !== pageId);
    if (state.activeId === pageId) {
      state.activeId = state.pages.length ? state.pages[0].page_id : null;
    }
    renderStrip();
    if (state.activeId) {
      selectPage(state.activeId);
    }
  }

  function handleScanResponse(res) {
    const page = res.page;
    page.initial_corners = page.corners.map((pt) => [pt[0], pt[1]]);
    state.pages.push(page);
    selectPage(page.page_id);

    if (page.quality && Array.isArray(page.quality.warnings)) {
      page.quality.warnings.forEach((w) => {
        addAlert("warning", w.title, w.detail, w.suggestion, w.code);
      });
    }
    if (res.error) {
      addAlert("warning", res.error.title, res.error.detail, res.error.suggestion, res.error.code);
    }
  }

  async function handleFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    clearAlerts();
    setLoading(true, `Đang quét ${files.length} ảnh...`);
    try {
      for (const file of files) {
        try {
          const res = await api.scanFile(file);
          handleScanResponse(res);
        } catch (err) {
          addAlert("error", err.title || "Tải ảnh thất bại", err.detail, err.suggestion, err.code);
        }
      }
    } finally {
      setLoading(false);
      el.fileInput.value = "";
    }
  }

  async function applyTransform(overrideCorners = null) {
    const page = getActivePage();
    if (!page) return;
    const corners = overrideCorners || editor.getCorners();
    try {
      const res = await api.transformPage(page.page_id, {
        corners,
        rotate: page.params.rotate,
        brightness: page.params.brightness,
        contrast: page.params.contrast,
        mode: page.params.mode,
        sharpen: page.params.sharpen,
      });
      page.corners = res.corners;
      page.params = res.params;
      page.processed_b64 = res.processed_b64;
      page.thumb_b64 = res.thumb_b64;
      page.processed_size = res.processed_size;

      el.processedPreview.src = res.processed_b64;
      el.processedSizeLabel.textContent = `${res.processed_size.width} × ${res.processed_size.height} px`;
      renderStrip();
    } catch (err) {
      addAlert("error", err.title || "Chỉnh sửa thất bại", err.detail, err.suggestion, err.code);
    }
  }

  function scheduleTransform() {
    clearTimeout(state.transformTimer);
    state.transformTimer = setTimeout(() => applyTransform(), 160);
  }

  async function loadSettingsAndHistory() {
    try {
      const data = await api.getSettings();
      const s = data.settings;
      el.outputDirBadge.textContent = s.output_dir;
      el.outputDirBadge.title = s.output_dir;
      el.outputDirInput.value = s.output_dir;

      const ocr = data.ocr_status;
      if (ocr && ocr.available && ocr.easyocr_available) {
        el.ocrStatusBadge.textContent = ocr.gpu_available
          ? "OCR: EasyOCR AI (GPU)"
          : "OCR: EasyOCR AI";
        el.ocrStatusBadge.className = "status-badge status-ok";
      } else if (ocr && ocr.available && ocr.has_vie && ocr.has_eng) {
        el.ocrStatusBadge.textContent = "OCR: Tesseract (vie+eng)";
        el.ocrStatusBadge.className = "status-badge status-ok";
      } else {
        el.ocrStatusBadge.textContent = "OCR: chưa đủ cấu hình";
        el.ocrStatusBadge.className = "status-badge status-warn";
      }
      el.ocrStatusDetail.textContent = ocr ? `${ocr.message}` : "";
    } catch (_err) {
      el.ocrStatusBadge.textContent = "OCR: lỗi kiểm tra";
    }
    await loadHistory();
  }

  async function loadHistory() {
    try {
      const data = await api.getHistory();
      el.outputDirBadge.textContent = data.output_dir;
      el.outputDirBadge.title = data.output_dir;
      if (!data.items || !data.items.length) {
        el.historyList.innerHTML = '<p class="muted small">Chưa có tài liệu nào được lưu.</p>';
        return;
      }
      el.historyList.innerHTML = "";
      data.items.forEach((item) => {
        const row = document.createElement("div");
        row.className = "history-item";
        const info = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = item.doc_name;
        const meta = document.createElement("div");
        meta.className = "muted small";
        meta.textContent = `${item.created_at} · ${item.page_count} trang`;
        info.appendChild(title);
        info.appendChild(meta);

        const links = document.createElement("div");
        links.className = "history-item-links";
        if (item.pdf_url) {
          const a = document.createElement("a");
          a.href = item.pdf_url;
          a.textContent = "PDF";
          links.appendChild(a);
        }
        if (item.ocr_url) {
          const a = document.createElement("a");
          a.href = item.ocr_url;
          a.textContent = "TXT";
          links.appendChild(a);
        }
        row.appendChild(info);
        row.appendChild(links);
        el.historyList.appendChild(row);
      });
    } catch (err) {
      addAlert("error", err.title || "Không tải được lịch sử", err.detail, err.suggestion, err.code);
    }
  }

  el.selectFileBtn.addEventListener("click", () => el.fileInput.click());
  el.dropZone.addEventListener("click", () => el.fileInput.click());
  el.dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      el.fileInput.click();
    }
  });
  el.fileInput.addEventListener("change", (e) => handleFiles(e.target.files));

  ["dragenter", "dragover"].forEach((evtName) => {
    el.dropZone.addEventListener(evtName, (e) => {
      e.preventDefault();
      el.dropZone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach((evtName) => {
    el.dropZone.addEventListener(evtName, (e) => {
      e.preventDefault();
      el.dropZone.classList.remove("dragover");
    });
  });
  el.dropZone.addEventListener("drop", (e) => handleFiles(e.dataTransfer.files));

  el.applyCropBtn.addEventListener("click", async () => {
    setLoading(true, "Đang làm phẳng phối cảnh...");
    try {
      await applyTransform();
    } finally {
      setLoading(false);
    }
  });

  el.fullImageBtn.addEventListener("click", async () => {
    const page = getActivePage();
    if (!page || !page.original_size) return;
    const w = Math.max(0, page.original_size.width - 1);
    const h = Math.max(0, page.original_size.height - 1);
    const fullCorners = [
      [0, 0],
      [w, 0],
      [w, h],
      [0, h],
    ];
    editor.setCorners(fullCorners);
    el.detectBadge.textContent = "Toàn bộ ảnh gốc";
    el.detectBadge.className = "pill pill-ok";
    await applyTransform(fullCorners);
  });

  el.resetCornersBtn.addEventListener("click", async () => {
    const page = getActivePage();
    if (!page || !page.initial_corners) return;
    editor.setCorners(page.initial_corners);
    await applyTransform(page.initial_corners);
  });

  el.rotateLeftBtn.addEventListener("click", () => {
    const page = getActivePage();
    if (!page) return;
    page.params.rotate = (page.params.rotate + 270) % 360;
    el.rotateValue.textContent = `${page.params.rotate}°`;
    applyTransform();
  });

  el.rotateRightBtn.addEventListener("click", () => {
    const page = getActivePage();
    if (!page) return;
    page.params.rotate = (page.params.rotate + 90) % 360;
    el.rotateValue.textContent = `${page.params.rotate}°`;
    applyTransform();
  });

  el.brightnessRange.addEventListener("input", () => {
    const page = getActivePage();
    if (!page) return;
    page.params.brightness = Number(el.brightnessRange.value);
    el.brightnessValue.textContent = String(page.params.brightness);
    scheduleTransform();
  });

  el.contrastRange.addEventListener("input", () => {
    const page = getActivePage();
    if (!page) return;
    page.params.contrast = Number(el.contrastRange.value);
    el.contrastValue.textContent = page.params.contrast.toFixed(2);
    scheduleTransform();
  });

  el.modeButtons.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-mode]");
    if (!btn) return;
    const page = getActivePage();
    if (!page) return;
    page.params.mode = btn.dataset.mode;
    el.modeButtons.querySelectorAll("[data-mode]").forEach((b) => {
      b.classList.toggle("active", b === btn);
    });
    applyTransform();
  });

  el.sharpenCheck.addEventListener("change", () => {
    const page = getActivePage();
    if (!page) return;
    page.params.sharpen = el.sharpenCheck.checked;
    applyTransform();
  });

  el.resetEnhanceBtn.addEventListener("click", () => {
    const page = getActivePage();
    if (!page) return;
    page.params = { rotate: 0, brightness: 0, contrast: 1.0, mode: "original", sharpen: false };
    syncControls(page);
    applyTransform();
  });

  el.runOcrBtn.addEventListener("click", async () => {
    const page = getActivePage();
    if (!page) return;
    setLoading(true, "Đang nhận diện văn bản (OCR)...");
    try {
      const psm = el.ocrPsmSelect ? el.ocrPsmSelect.value : "auto";
      const engine = el.ocrEngineSelect ? el.ocrEngineSelect.value : "auto";
      const res = await api.runOcr(page.page_id, el.ocrLangSelect.value, psm, engine);
      page.ocr_text = res.ocr.text;
      el.ocrOutput.value = res.ocr.text;
      const engLabel =
        res.ocr.engine === "vietocr"
          ? "VietOCR AI"
          : res.ocr.engine === "easyocr"
            ? "EasyOCR AI"
            : "Tesseract";
      const confText =
        typeof res.ocr.confidence === "number"
          ? ` · tin cậy ${Math.round(res.ocr.confidence)}%`
          : "";
      el.ocrMeta.textContent = `${engLabel} · ${res.ocr.char_count} ký tự · ${res.ocr.line_count} dòng${confText}`;
      if (!res.ocr.text) {
        addAlert(
          "warning",
          "Không nhận diện được chữ rõ ràng",
          "Ảnh sau xử lý không có ký tự văn bản nào được OCR trích xuất.",
          "Hãy kiểm tra 4 góc đã bao đúng vùng chữ chưa (hoặc bấm 'Toàn ảnh'), sau đó thử chế độ 'Chữ thưa / Nhãn mác (PSM 11)'."
        );
      } else if (res.ocr.low_confidence) {
        addAlert(
          "warning",
          `Độ tin cậy OCR thấp (${Math.round(res.ocr.confidence || 0)}%)`,
          "Kết quả có thể lẫn nhiễu do vùng cắt lệch khỏi chữ, ảnh mờ, hoặc nền có nhiều chi tiết.",
          "Kiểm tra khung cắt ở mục 1 (bấm 'Toàn ảnh' nếu cần) và thử bộ lọc 'Tăng nét màu' hoặc 'Scan Đen-Trắng'."
        );
      }
    } catch (err) {
      addAlert("error", err.title || "OCR thất bại", err.detail, err.suggestion, err.code);
    } finally {
      setLoading(false);
    }
  });

  el.ocrOutput.addEventListener("input", () => {
    const page = getActivePage();
    if (page) {
      page.ocr_text = el.ocrOutput.value;
    }
  });

  el.copyOcrBtn.addEventListener("click", async () => {
    const text = el.ocrOutput.value;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      el.ocrMeta.textContent = "Đã sao chép!";
    } catch (_err) {
      el.ocrOutput.select();
      document.execCommand("copy");
      el.ocrMeta.textContent = "Đã sao chép!";
    }
  });

  el.exportPdfBtn.addEventListener("click", async () => {
    if (!state.pages.length) return;
    clearAlerts();
    setLoading(true, "Đang xuất PDF & lưu vào thư mục cố định...");
    try {
      const exportMode = el.exportModeSelect ? el.exportModeSelect.value : "text";
      const res = await api.exportPdf({
        page_ids: state.pages.map((p) => p.page_id),
        doc_name: el.docNameInput.value.trim() || "tai_lieu_quet",
        export_mode: exportMode,
      });
      const b = res.bundle;
      el.exportResult.innerHTML = "";
      const title = document.createElement("strong");
      title.textContent = `Đã lưu thành công (${b.page_count} trang) vào: ${b.folder_path}`;
      const links = document.createElement("div");
      links.className = "export-links";
      const pdfLink = document.createElement("a");
      pdfLink.href = b.pdf_url;
      pdfLink.textContent = `Tải PDF (${b.pdf_file})`;
      links.appendChild(pdfLink);
      if (b.ocr_url) {
        const txtLink = document.createElement("a");
        txtLink.href = b.ocr_url;
        txtLink.textContent = `Tải OCR (${b.ocr_file})`;
        links.appendChild(txtLink);
      }
      el.exportResult.appendChild(title);
      el.exportResult.appendChild(links);
      el.exportResult.classList.remove("hidden");
      await loadHistory();
    } catch (err) {
      addAlert("error", err.title || "Xuất PDF thất bại", err.detail, err.suggestion, err.code);
    } finally {
      setLoading(false);
    }
  });

  el.refreshHistoryBtn.addEventListener("click", loadHistory);

  el.openCameraBtn.addEventListener("click", async () => {
    el.cameraModal.classList.remove("hidden");
    await camera.openCamera(el.cameraVideo, el.cameraError);
  });

  el.closeCameraBtn.addEventListener("click", () => {
    camera.closeCamera(el.cameraVideo);
    el.cameraModal.classList.add("hidden");
  });

  el.capturePhotoBtn.addEventListener("click", async () => {
    const dataUrl = camera.captureFrame(el.cameraVideo);
    if (!dataUrl) {
      el.cameraError.textContent = "Camera chưa sẵn sàng để chụp ảnh.";
      el.cameraError.classList.remove("hidden");
      return;
    }
    camera.closeCamera(el.cameraVideo);
    el.cameraModal.classList.add("hidden");
    clearAlerts();
    setLoading(true, "Đang quét ảnh từ camera...");
    try {
      const res = await api.scanBase64(dataUrl, `camera_${Date.now()}.jpg`);
      handleScanResponse(res);
    } catch (err) {
      addAlert("error", err.title || "Quét ảnh camera thất bại", err.detail, err.suggestion, err.code);
    } finally {
      setLoading(false);
    }
  });

  el.openSettingsBtn.addEventListener("click", () => {
    el.settingsModal.classList.remove("hidden");
  });

  el.closeSettingsBtn.addEventListener("click", () => {
    el.settingsModal.classList.add("hidden");
  });

  el.saveSettingsBtn.addEventListener("click", async () => {
    const newDir = el.outputDirInput.value.trim();
    try {
      const res = await api.updateSettings(newDir);
      el.outputDirBadge.textContent = res.settings.output_dir;
      el.outputDirBadge.title = res.settings.output_dir;
      el.settingsModal.classList.add("hidden");
      addAlert("success", "Đã cập nhật thư mục lưu cố định", res.settings.output_dir);
      await loadHistory();
    } catch (err) {
      addAlert("error", err.title || "Không lưu được cấu hình", err.detail, err.suggestion, err.code);
    }
  });

  loadSettingsAndHistory();
})();
