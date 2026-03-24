/**
 * CanvasViewer - Visualizador de imagem com zoom e pan
 */
class CanvasViewer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.image = null;
        this.scale = 1;
        this.offsetX = 0;
        this.offsetY = 0;
        this.isDragging = false;
        this.lastMouseX = 0;
        this.lastMouseY = 0;
        this.minScale = 0.1;
        this.maxScale = 20;

        this._setupEvents();
    }

    _setupEvents() {
        const container = this.canvas.parentElement;

        this.canvas.addEventListener('wheel', (e) => {
            if (!this.image) return;
            e.preventDefault();
            const rect = this.canvas.getBoundingClientRect();
            const mouseX = e.clientX - rect.left;
            const mouseY = e.clientY - rect.top;

            const zoomFactor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
            const newScale = Math.max(this.minScale, Math.min(this.maxScale, this.scale * zoomFactor));

            // Zoom centrado no cursor
            const ratio = newScale / this.scale;
            this.offsetX = mouseX - (mouseX - this.offsetX) * ratio;
            this.offsetY = mouseY - (mouseY - this.offsetY) * ratio;
            this.scale = newScale;

            this.render();
            this._updateZoomDisplay();
            this._dispatchTransformEvent();
        });

        this.canvas.addEventListener('mousedown', (e) => {
            if (e.button === 1 || (e.button === 0 && e.altKey)) {
                this.isDragging = true;
                this.lastMouseX = e.clientX;
                this.lastMouseY = e.clientY;
                this.canvas.style.cursor = 'grabbing';
                e.preventDefault();
            }
        });

        window.addEventListener('mousemove', (e) => {
            if (!this.isDragging) return;
            const dx = e.clientX - this.lastMouseX;
            const dy = e.clientY - this.lastMouseY;
            this.offsetX += dx;
            this.offsetY += dy;
            this.lastMouseX = e.clientX;
            this.lastMouseY = e.clientY;
            this.render();
            this._dispatchTransformEvent();
        });

        window.addEventListener('mouseup', () => {
            if (this.isDragging) {
                this.isDragging = false;
                this.canvas.style.cursor = '';
            }
        });

        window.addEventListener('resize', () => this._resizeCanvas());
    }

    _resizeCanvas() {
        const container = this.canvas.parentElement;
        this.canvas.width = container.clientWidth;
        this.canvas.height = container.clientHeight;

        // Resize do canvas de anotações também
        const annCanvas = document.getElementById('annotation-canvas');
        if (annCanvas) {
            annCanvas.width = container.clientWidth;
            annCanvas.height = container.clientHeight;
        }

        this.render();
        this._dispatchTransformEvent();
    }

    _updateZoomDisplay() {
        const el = document.getElementById('zoom-level');
        if (el) el.textContent = Math.round(this.scale * 100) + '%';
    }

    _dispatchTransformEvent() {
        window.dispatchEvent(new CustomEvent('canvas-transform', {
            detail: { scale: this.scale, offsetX: this.offsetX, offsetY: this.offsetY }
        }));
    }

    loadImage(base64Data) {
        const img = new Image();
        img.onload = () => {
            this.image = img;
            this._resizeCanvas();
            this.fitToView();
        };
        img.src = 'data:image/png;base64,' + base64Data;
    }

    render() {
        if (!this.ctx) return;
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        if (!this.image) return;

        this.ctx.save();
        this.ctx.translate(this.offsetX, this.offsetY);
        this.ctx.scale(this.scale, this.scale);
        this.ctx.imageSmoothingEnabled = this.scale < 1;
        this.ctx.drawImage(this.image, 0, 0);
        this.ctx.restore();
    }

    fitToView() {
        if (!this.image) return;
        const padding = 20;
        const scaleX = (this.canvas.width - padding * 2) / this.image.width;
        const scaleY = (this.canvas.height - padding * 2) / this.image.height;
        this.scale = Math.min(scaleX, scaleY, 1);
        this.offsetX = (this.canvas.width - this.image.width * this.scale) / 2;
        this.offsetY = (this.canvas.height - this.image.height * this.scale) / 2;
        this.render();
        this._updateZoomDisplay();
        this._dispatchTransformEvent();
    }

    zoomIn() {
        this.setZoom(this.scale * 1.25);
    }

    zoomOut() {
        this.setZoom(this.scale / 1.25);
    }

    setZoom(newScale) {
        newScale = Math.max(this.minScale, Math.min(this.maxScale, newScale));
        const cx = this.canvas.width / 2;
        const cy = this.canvas.height / 2;
        const ratio = newScale / this.scale;
        this.offsetX = cx - (cx - this.offsetX) * ratio;
        this.offsetY = cy - (cy - this.offsetY) * ratio;
        this.scale = newScale;
        this.render();
        this._updateZoomDisplay();
        this._dispatchTransformEvent();
    }

    /**
     * Converte coordenadas da tela para coordenadas da imagem
     */
    screenToImage(screenX, screenY) {
        return {
            x: (screenX - this.offsetX) / this.scale,
            y: (screenY - this.offsetY) / this.scale,
        };
    }

    /**
     * Converte coordenadas da imagem para coordenadas da tela
     */
    imageToScreen(imgX, imgY) {
        return {
            x: imgX * this.scale + this.offsetX,
            y: imgY * this.scale + this.offsetY,
        };
    }
}
