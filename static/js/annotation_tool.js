/**
 * AnnotationTool - Ferramenta de marcação de minúcias
 */
class AnnotationTool {
    constructor(canvasId, viewer) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.viewer = viewer;
        this.annotations = [];
        this.activeType = null; // 'ending', 'bifurcation', 'other'
        this.hoverIndex = -1;

        this.colors = {
            ending: '#e94560',
            bifurcation: '#4ecdc4',
            other: '#5b86e5',
        };

        this.typeLabels = {
            ending: 'T',
            bifurcation: 'B',
            other: 'O',
        };

        this._setupEvents();
    }

    _setupEvents() {
        this.canvas.addEventListener('click', (e) => {
            if (!this.activeType) return;
            const rect = this.canvas.getBoundingClientRect();
            const screenX = e.clientX - rect.left;
            const screenY = e.clientY - rect.top;
            const imgCoords = this.viewer.screenToImage(screenX, screenY);

            // Verifica se está dentro da imagem
            if (this.viewer.image &&
                imgCoords.x >= 0 && imgCoords.x <= this.viewer.image.width &&
                imgCoords.y >= 0 && imgCoords.y <= this.viewer.image.height) {
                this.annotations.push({
                    x: imgCoords.x,
                    y: imgCoords.y,
                    type: this.activeType,
                    label: '',
                });
                this.render();
                this._notifyChange();
            }
        });

        this.canvas.addEventListener('contextmenu', (e) => {
            e.preventDefault();
            const rect = this.canvas.getBoundingClientRect();
            const screenX = e.clientX - rect.left;
            const screenY = e.clientY - rect.top;

            // Remove anotação mais próxima (dentro de 15px na tela)
            let closestIdx = -1;
            let closestDist = Infinity;

            for (let i = 0; i < this.annotations.length; i++) {
                const ann = this.annotations[i];
                const screenPos = this.viewer.imageToScreen(ann.x, ann.y);
                const dist = Math.hypot(screenPos.x - screenX, screenPos.y - screenY);
                if (dist < closestDist && dist < 15) {
                    closestDist = dist;
                    closestIdx = i;
                }
            }

            if (closestIdx >= 0) {
                this.annotations.splice(closestIdx, 1);
                this.render();
                this._notifyChange();
            }
        });

        this.canvas.addEventListener('mousemove', (e) => {
            if (!this.activeType) {
                this.canvas.style.cursor = 'default';
                return;
            }
            this.canvas.style.cursor = 'crosshair';
        });

        // Reposiciona anotações quando canvas é transformado
        window.addEventListener('canvas-transform', () => this.render());
    }

    setActiveType(type) {
        this.activeType = type;
        this.canvas.style.cursor = type ? 'crosshair' : 'default';
    }

    render() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        for (let i = 0; i < this.annotations.length; i++) {
            const ann = this.annotations[i];
            const screenPos = this.viewer.imageToScreen(ann.x, ann.y);
            const color = this.colors[ann.type] || '#ffffff';
            const radius = 10;
            const numLabel = i + 1;

            // Círculo
            this.ctx.beginPath();
            this.ctx.arc(screenPos.x, screenPos.y, radius, 0, Math.PI * 2);
            this.ctx.strokeStyle = color;
            this.ctx.lineWidth = 2;
            this.ctx.stroke();

            // Cruz central
            this.ctx.beginPath();
            this.ctx.moveTo(screenPos.x - 4, screenPos.y);
            this.ctx.lineTo(screenPos.x + 4, screenPos.y);
            this.ctx.moveTo(screenPos.x, screenPos.y - 4);
            this.ctx.lineTo(screenPos.x, screenPos.y + 4);
            this.ctx.strokeStyle = color;
            this.ctx.lineWidth = 1.5;
            this.ctx.stroke();

            // Número
            this.ctx.font = 'bold 11px sans-serif';
            this.ctx.fillStyle = color;
            this.ctx.fillText(numLabel, screenPos.x + radius + 3, screenPos.y - 3);

            // Tipo (letra)
            this.ctx.font = '9px sans-serif';
            this.ctx.fillStyle = color;
            this.ctx.fillText(
                this.typeLabels[ann.type] || '?',
                screenPos.x + radius + 3,
                screenPos.y + 10
            );
        }
    }

    clear() {
        this.annotations = [];
        this.render();
        this._notifyChange();
    }

    setAnnotations(annotations) {
        this.annotations = annotations || [];
        this.render();
    }

    getAnnotations() {
        return this.annotations;
    }

    _notifyChange() {
        window.dispatchEvent(new CustomEvent('annotations-changed', {
            detail: { annotations: this.annotations }
        }));
    }
}
