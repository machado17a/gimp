/**
 * Dactylos - Aplicação principal
 */
(function () {
    'use strict';

    // Estado global
    let sessionId = null;
    const viewer = new CanvasViewer('image-canvas');
    const annotationTool = new AnnotationTool('annotation-canvas', viewer);
    const historyPanel = new HistoryPanel('history-list');

    // Elementos
    const fileInput = document.getElementById('file-input');
    const dropZone = document.getElementById('drop-zone');
    const loadingOverlay = document.getElementById('loading-overlay');
    const toast = document.getElementById('toast');
    const filenameDisplay = document.getElementById('filename-display');

    // Botões toolbar
    const btnUndo = document.getElementById('btn-undo');
    const btnRedo = document.getElementById('btn-redo');
    const btnZoomIn = document.getElementById('btn-zoom-in');
    const btnZoomOut = document.getElementById('btn-zoom-out');
    const btnZoomFit = document.getElementById('btn-zoom-fit');
    const btnExportImg = document.getElementById('btn-export-img');
    const btnReport = document.getElementById('btn-report');

    // ==================== Utilitários ====================

    function showLoading() {
        loadingOverlay.classList.remove('hidden');
    }

    function hideLoading() {
        loadingOverlay.classList.add('hidden');
    }

    function showToast(msg, duration) {
        duration = duration || 3000;
        toast.textContent = msg;
        toast.classList.remove('hidden');
        setTimeout(() => toast.classList.add('hidden'), duration);
    }

    async function apiCall(endpoint, data) {
        showLoading();
        try {
            const resp = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data),
            });
            const json = await resp.json();
            if (!resp.ok) {
                showToast(json.error || 'Erro no servidor');
                return null;
            }
            return json;
        } catch (err) {
            showToast('Erro de conexão: ' + err.message);
            return null;
        } finally {
            hideLoading();
        }
    }

    function enableToolbar() {
        btnUndo.disabled = false;
        btnRedo.disabled = false;
        btnZoomIn.disabled = false;
        btnZoomOut.disabled = false;
        btnZoomFit.disabled = false;
        btnExportImg.disabled = false;
        btnReport.disabled = false;
    }

    // ==================== Upload / Importação ====================

    async function uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        showLoading();
        try {
            const resp = await fetch('/api/upload', {
                method: 'POST',
                body: formData,
            });
            const json = await resp.json();
            if (!resp.ok) {
                showToast(json.error || 'Erro ao carregar imagem');
                return;
            }

            sessionId = json.session_id;
            viewer.loadImage(json.image);
            dropZone.classList.add('hidden');
            filenameDisplay.textContent = json.filename;
            enableToolbar();
            showToast('Imagem carregada: ' + json.filename);

            // Atualiza histórico
            const histResp = await apiCall('/api/history', { session_id: sessionId });
            if (histResp) historyPanel.update(histResp.history);
        } catch (err) {
            showToast('Erro: ' + err.message);
        } finally {
            hideLoading();
        }
    }

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadFile(e.target.files[0]);
        }
    });

    // Drag & Drop
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            uploadFile(e.dataTransfer.files[0]);
        }
    });

    // ==================== Processamento ====================

    async function processImage(operation, params) {
        if (!sessionId) return;
        const result = await apiCall('/api/process', {
            session_id: sessionId,
            operation: operation,
            params: params || {},
        });
        if (result) {
            viewer.loadImage(result.image);
            historyPanel.update(result.history);
        }
    }

    // Ajustes de Brilho/Contraste
    const sliderBrightness = document.getElementById('slider-brightness');
    const sliderContrast = document.getElementById('slider-contrast');
    const brightnessVal = document.getElementById('brightness-val');
    const contrastVal = document.getElementById('contrast-val');

    sliderBrightness.addEventListener('input', () => {
        brightnessVal.textContent = sliderBrightness.value;
    });
    sliderContrast.addEventListener('input', () => {
        contrastVal.textContent = sliderContrast.value;
    });

    document.getElementById('btn-apply-bc').addEventListener('click', () => {
        processImage('brightness_contrast', {
            brightness: parseInt(sliderBrightness.value),
            contrast: parseInt(sliderContrast.value),
        });
    });

    // Equalização
    document.getElementById('btn-hist-eq').addEventListener('click', () => {
        processImage('histogram_equalization');
    });

    const sliderClaheClip = document.getElementById('slider-clahe-clip');
    const sliderClaheTile = document.getElementById('slider-clahe-tile');
    const claheClipVal = document.getElementById('clahe-clip-val');
    const claheTileVal = document.getElementById('clahe-tile-val');

    sliderClaheClip.addEventListener('input', () => {
        claheClipVal.textContent = parseFloat(sliderClaheClip.value).toFixed(1);
    });
    sliderClaheTile.addEventListener('input', () => {
        claheTileVal.textContent = sliderClaheTile.value;
    });

    document.getElementById('btn-clahe').addEventListener('click', () => {
        processImage('clahe', {
            clip_limit: parseFloat(sliderClaheClip.value),
            tile_size: parseInt(sliderClaheTile.value),
        });
    });

    // Conversões
    document.getElementById('btn-grayscale').addEventListener('click', () => {
        processImage('grayscale');
    });
    document.getElementById('btn-invert').addEventListener('click', () => {
        processImage('invert');
    });

    // Filtros
    const sliderSharpen = document.getElementById('slider-sharpen');
    const sharpenVal = document.getElementById('sharpen-val');
    sliderSharpen.addEventListener('input', () => {
        sharpenVal.textContent = parseFloat(sliderSharpen.value).toFixed(1);
    });
    document.getElementById('btn-sharpen').addEventListener('click', () => {
        processImage('sharpen', { strength: parseFloat(sliderSharpen.value) });
    });

    const sliderBlur = document.getElementById('slider-blur');
    const blurVal = document.getElementById('blur-val');
    sliderBlur.addEventListener('input', () => {
        blurVal.textContent = sliderBlur.value;
    });
    document.getElementById('btn-blur').addEventListener('click', () => {
        processImage('gaussian_blur', { kernel_size: parseInt(sliderBlur.value) });
    });
    document.getElementById('btn-median-blur').addEventListener('click', () => {
        processImage('median_blur', { kernel_size: parseInt(sliderBlur.value) });
    });

    // Binarização
    document.getElementById('btn-otsu').addEventListener('click', () => {
        processImage('binarize_otsu');
    });

    const sliderAdaptiveBlock = document.getElementById('slider-adaptive-block');
    const sliderAdaptiveC = document.getElementById('slider-adaptive-c');
    const adaptiveBlockVal = document.getElementById('adaptive-block-val');
    const adaptiveCVal = document.getElementById('adaptive-c-val');

    sliderAdaptiveBlock.addEventListener('input', () => {
        adaptiveBlockVal.textContent = sliderAdaptiveBlock.value;
    });
    sliderAdaptiveC.addEventListener('input', () => {
        adaptiveCVal.textContent = sliderAdaptiveC.value;
    });
    document.getElementById('btn-adaptive').addEventListener('click', () => {
        processImage('binarize_adaptive', {
            block_size: parseInt(sliderAdaptiveBlock.value),
            c: parseInt(sliderAdaptiveC.value),
        });
    });

    // Realce de Cristas
    const sliderGaborSigma = document.getElementById('slider-gabor-sigma');
    const sliderGaborLambda = document.getElementById('slider-gabor-lambda');
    const gaborSigmaVal = document.getElementById('gabor-sigma-val');
    const gaborLambdaVal = document.getElementById('gabor-lambda-val');

    sliderGaborSigma.addEventListener('input', () => {
        gaborSigmaVal.textContent = parseFloat(sliderGaborSigma.value).toFixed(1);
    });
    sliderGaborLambda.addEventListener('input', () => {
        gaborLambdaVal.textContent = parseFloat(sliderGaborLambda.value).toFixed(1);
    });
    document.getElementById('btn-ridge').addEventListener('click', () => {
        processImage('ridge_enhancement', {
            sigma: parseFloat(sliderGaborSigma.value),
            lambd: parseFloat(sliderGaborLambda.value),
        });
    });

    // Morfologia
    const sliderMorphKernel = document.getElementById('slider-morph-kernel');
    const morphKernelVal = document.getElementById('morph-kernel-val');
    sliderMorphKernel.addEventListener('input', () => {
        morphKernelVal.textContent = sliderMorphKernel.value;
    });
    document.getElementById('btn-morph-close').addEventListener('click', () => {
        processImage('morphological_close', { kernel_size: parseInt(sliderMorphKernel.value) });
    });
    document.getElementById('btn-morph-open').addEventListener('click', () => {
        processImage('morphological_open', { kernel_size: parseInt(sliderMorphKernel.value) });
    });
    document.getElementById('btn-skeleton').addEventListener('click', () => {
        processImage('skeleton');
    });

    // ==================== Desfazer / Refazer ====================

    btnUndo.addEventListener('click', async () => {
        if (!sessionId) return;
        const result = await apiCall('/api/undo', { session_id: sessionId });
        if (result) {
            viewer.loadImage(result.image);
            historyPanel.update(result.history);
        }
    });

    btnRedo.addEventListener('click', async () => {
        if (!sessionId) return;
        const result = await apiCall('/api/redo', { session_id: sessionId });
        if (result) {
            viewer.loadImage(result.image);
            historyPanel.update(result.history);
        }
    });

    // ==================== Zoom ====================

    btnZoomIn.addEventListener('click', () => viewer.zoomIn());
    btnZoomOut.addEventListener('click', () => viewer.zoomOut());
    btnZoomFit.addEventListener('click', () => viewer.fitToView());

    // ==================== Anotações ====================

    const annotationBtns = document.querySelectorAll('.annotation-btn');
    annotationBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const type = btn.dataset.type;
            if (annotationTool.activeType === type) {
                // Desativa
                annotationTool.setActiveType(null);
                btn.classList.remove('active');
            } else {
                // Ativa
                annotationBtns.forEach(b => b.classList.remove('active'));
                annotationTool.setActiveType(type);
                btn.classList.add('active');
            }
        });
    });

    document.getElementById('btn-ann-clear').addEventListener('click', () => {
        annotationTool.clear();
        annotationBtns.forEach(b => b.classList.remove('active'));
        annotationTool.setActiveType(null);
    });

    // Salva anotações automaticamente ao mudar
    window.addEventListener('annotations-changed', async () => {
        if (!sessionId) return;
        await apiCall('/api/annotations', {
            session_id: sessionId,
            annotations: annotationTool.getAnnotations(),
        });
    });

    // ==================== Histórico - Goto ====================

    historyPanel.onGoto = async (index) => {
        if (!sessionId) return;
        const result = await apiCall('/api/history/goto', {
            session_id: sessionId,
            index: index,
        });
        if (result) {
            viewer.loadImage(result.image);
            // Atualiza highlights no histórico
            const histResp = await apiCall('/api/history', { session_id: sessionId });
            if (histResp) historyPanel.update(histResp.history);
        }
    };

    // ==================== Metadados ====================

    document.getElementById('btn-save-meta').addEventListener('click', async () => {
        if (!sessionId) return;
        const result = await apiCall('/api/metadata', {
            session_id: sessionId,
            case_number: document.getElementById('meta-case').value,
            analyst_name: document.getElementById('meta-analyst').value,
            institution: document.getElementById('meta-institution').value,
            notes: document.getElementById('meta-notes').value,
        });
        if (result) showToast('Dados do caso salvos');
    });

    // ==================== Relatório ====================

    btnReport.addEventListener('click', async () => {
        if (!sessionId) return;

        // Salva metadados primeiro
        await apiCall('/api/metadata', {
            session_id: sessionId,
            case_number: document.getElementById('meta-case').value,
            analyst_name: document.getElementById('meta-analyst').value,
            institution: document.getElementById('meta-institution').value,
            notes: document.getElementById('meta-notes').value,
        });

        const result = await apiCall('/api/report', { session_id: sessionId });
        if (result && result.filename) {
            // Download automático
            const a = document.createElement('a');
            a.href = '/api/report/download/' + encodeURIComponent(result.filename);
            a.download = result.filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            showToast('Relatório gerado com sucesso!');
        }
    });

    // ==================== Exportar Imagem ====================

    btnExportImg.addEventListener('click', async () => {
        if (!sessionId) return;
        const resp = await fetch('/api/export/image', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, format: 'png' }),
        });
        if (resp.ok) {
            const blob = await resp.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'fingerprint_processed.png';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            showToast('Imagem exportada');
        }
    });

    // ==================== Seções Colapsáveis ====================

    document.querySelectorAll('.section-title[data-toggle]').forEach(title => {
        title.addEventListener('click', () => {
            const targetId = 'content-' + title.dataset.toggle;
            const content = document.getElementById(targetId);
            if (content) {
                content.classList.toggle('hidden');
                title.classList.toggle('collapsed');
            }
        });
    });

    // ==================== Atalhos de Teclado ====================

    document.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'z') {
            e.preventDefault();
            btnUndo.click();
        }
        if (e.ctrlKey && (e.key === 'y' || (e.shiftKey && e.key === 'Z'))) {
            e.preventDefault();
            btnRedo.click();
        }
        if (e.key === '+' || e.key === '=') {
            if (e.ctrlKey) { e.preventDefault(); viewer.zoomIn(); }
        }
        if (e.key === '-') {
            if (e.ctrlKey) { e.preventDefault(); viewer.zoomOut(); }
        }
        if (e.key === '0' && e.ctrlKey) {
            e.preventDefault();
            viewer.fitToView();
        }
        // Escape para desativar anotação
        if (e.key === 'Escape') {
            annotationBtns.forEach(b => b.classList.remove('active'));
            annotationTool.setActiveType(null);
        }
    });

})();
