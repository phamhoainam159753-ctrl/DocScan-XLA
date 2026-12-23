(function () {
  class CornerEditor {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.img = null;
      this.origW = 1;
      this.origH = 1;
      this.corners = [];
      this.dragIndex = -1;
      this.scale = 1;

      this._bindEvents();
    }

    load(imageDataUrl, origSize, corners) {
      this.origW = origSize.width;
      this.origH = origSize.height;
      this.corners = corners.map((pt) => [pt[0], pt[1]]);

      const img = new Image();
      img.onload = () => {
        this.img = img;
        this._fitCanvas();
        this.draw();
      };
      img.src = imageDataUrl;
    }

    setCorners(corners) {
      this.corners = corners.map((pt) => [pt[0], pt[1]]);
      this.draw();
    }

    getCorners() {
      return this.corners.map((pt) => [
        Math.round(pt[0] * 10) / 10,
        Math.round(pt[1] * 10) / 10,
      ]);
    }

    _fitCanvas() {
      if (!this.img) return;
      const parent = this.canvas.parentElement;
      const maxW = Math.max(240, (parent ? parent.clientWidth : 600) - 16);
      const maxH = 480;
      const ratio = Math.min(maxW / this.origW, maxH / this.origH, 1.0);
      this.scale = ratio;
      this.canvas.width = Math.max(1, Math.round(this.origW * ratio));
      this.canvas.height = Math.max(1, Math.round(this.origH * ratio));
    }

    draw() {
      if (!this.img) return;
      const ctx = this.ctx;
      const w = this.canvas.width;
      const h = this.canvas.height;
      ctx.clearRect(0, 0, w, h);
      ctx.drawImage(this.img, 0, 0, w, h);

      if (this.corners.length !== 4) return;
      const pts = this.corners.map(([x, y]) => [x * this.scale, y * this.scale]);

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < 4; i++) {
        ctx.lineTo(pts[i][0], pts[i][1]);
      }
      ctx.closePath();
      ctx.fillStyle = "rgba(29, 78, 216, 0.16)";
      ctx.fill();
      ctx.lineWidth = 2.5;
      ctx.strokeStyle = "#16a34a";
      ctx.stroke();

      pts.forEach(([px, py]) => {
        ctx.beginPath();
        ctx.arc(px, py, 9, 0, Math.PI * 2);
        ctx.fillStyle = "#dc2626";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = "#ffffff";
        ctx.stroke();
      });
      ctx.restore();
    }

    _canvasPos(evt) {
      const rect = this.canvas.getBoundingClientRect();
      const scaleX = this.canvas.width / Math.max(1, rect.width);
      const scaleY = this.canvas.height / Math.max(1, rect.height);
      const clientX = evt.touches ? evt.touches[0].clientX : evt.clientX;
      const clientY = evt.touches ? evt.touches[0].clientY : evt.clientY;
      return [
        (clientX - rect.left) * scaleX,
        (clientY - rect.top) * scaleY,
      ];
    }

    _findHandle(cx, cy) {
      const hitRadius = 20;
      for (let i = 0; i < this.corners.length; i++) {
        const px = this.corners[i][0] * this.scale;
        const py = this.corners[i][1] * this.scale;
        if (Math.hypot(cx - px, cy - py) <= hitRadius) {
          return i;
        }
      }
      return -1;
    }

    _onStart(evt) {
      if (!this.img || this.corners.length !== 4) return;
      const [cx, cy] = this._canvasPos(evt);
      const idx = this._findHandle(cx, cy);
      if (idx !== -1) {
        this.dragIndex = idx;
        evt.preventDefault();
      }
    }

    _onMove(evt) {
      if (this.dragIndex === -1) return;
      evt.preventDefault();
      const [cx, cy] = this._canvasPos(evt);
      const ox = Math.max(0, Math.min(this.origW - 1, cx / this.scale));
      const oy = Math.max(0, Math.min(this.origH - 1, cy / this.scale));
      this.corners[this.dragIndex] = [ox, oy];
      this.draw();
    }

    _onEnd() {
      this.dragIndex = -1;
    }

    _bindEvents() {
      this.canvas.addEventListener("mousedown", (e) => this._onStart(e));
      window.addEventListener("mousemove", (e) => this._onMove(e));
      window.addEventListener("mouseup", () => this._onEnd());

      this.canvas.addEventListener("touchstart", (e) => this._onStart(e), { passive: false });
      window.addEventListener("touchmove", (e) => this._onMove(e), { passive: false });
      window.addEventListener("touchend", () => this._onEnd());

      window.addEventListener("resize", () => {
        if (this.img) {
          this._fitCanvas();
          this.draw();
        }
      });
    }
  }

  window.CornerEditor = CornerEditor;
})();
