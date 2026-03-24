import base64
import os

import cv2
import numpy as np
from flask import Flask, jsonify, render_template, request, send_file

from config import (
    ALLOWED_EXTENSIONS, EXPORT_FOLDER, MAX_CONTENT_LENGTH, SECRET_KEY,
    UPLOAD_FOLDER,
)
from core.image_processor import ImageProcessor
from core.report_generator import ReportGenerator
from core.session_manager import SessionManager

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.secret_key = SECRET_KEY

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(EXPORT_FOLDER, exist_ok=True)

session_mgr = SessionManager()
processor = ImageProcessor()
report_gen = ReportGenerator()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def image_to_base64(image):
    _, buffer = cv2.imencode('.png', image)
    return base64.b64encode(buffer).decode('utf-8')


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'Nenhum arquivo enviado'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Nenhum arquivo selecionado'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': 'Formato de arquivo não suportado'}), 400

    file_bytes = np.frombuffer(file.read(), np.uint8)
    image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    if image is None:
        return jsonify({'error': 'Não foi possível ler a imagem'}), 400

    session_id = session_mgr.create_session(image, file.filename)

    return jsonify({
        'session_id': session_id,
        'image': image_to_base64(image),
        'width': image.shape[1],
        'height': image.shape[0],
        'filename': file.filename,
    })


@app.route('/api/process', methods=['POST'])
def process_image():
    data = request.get_json()
    session_id = data.get('session_id')
    operation = data.get('operation')
    params = data.get('params', {})

    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    image = session.current_image

    operations = {
        'brightness_contrast': lambda: processor.adjust_brightness_contrast(
            image, brightness=params.get('brightness', 0),
            contrast=params.get('contrast', 0)
        ),
        'histogram_equalization': lambda: processor.histogram_equalization(image),
        'clahe': lambda: processor.clahe(
            image, clip_limit=params.get('clip_limit', 2.0),
            tile_size=params.get('tile_size', 8)
        ),
        'grayscale': lambda: processor.to_grayscale(image),
        'invert': lambda: processor.invert(image),
        'sharpen': lambda: processor.sharpen(
            image, strength=params.get('strength', 1.0)
        ),
        'gaussian_blur': lambda: processor.gaussian_blur(
            image, kernel_size=params.get('kernel_size', 5)
        ),
        'median_blur': lambda: processor.median_blur(
            image, kernel_size=params.get('kernel_size', 5)
        ),
        'binarize_otsu': lambda: processor.binarize_otsu(image),
        'binarize_adaptive': lambda: processor.binarize_adaptive(
            image, block_size=params.get('block_size', 11),
            c=params.get('c', 2)
        ),
        'ridge_enhancement': lambda: processor.ridge_enhancement(
            image, ksize=params.get('ksize', 31),
            sigma=params.get('sigma', 4.0),
            lambd=params.get('lambd', 10.0),
            gamma=params.get('gamma', 0.5)
        ),
        'morphological_close': lambda: processor.morphological_close(
            image, kernel_size=params.get('kernel_size', 3)
        ),
        'morphological_open': lambda: processor.morphological_open(
            image, kernel_size=params.get('kernel_size', 3)
        ),
        'skeleton': lambda: processor.skeleton(image),
    }

    if operation not in operations:
        return jsonify({'error': f'Operação desconhecida: {operation}'}), 400

    result = operations[operation]()
    session.current_image = result
    session.history.push(operation, params, result)

    return jsonify({
        'image': image_to_base64(result),
        'width': result.shape[1],
        'height': result.shape[0] if len(result.shape) >= 2 else result.shape[0],
        'history': session.history.get_all(),
    })


@app.route('/api/undo', methods=['POST'])
def undo():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    image = session.history.undo()
    if image is None:
        return jsonify({'error': 'Nada para desfazer'}), 400

    session.current_image = image
    return jsonify({
        'image': image_to_base64(image),
        'history': session.history.get_all(),
    })


@app.route('/api/redo', methods=['POST'])
def redo():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    image = session.history.redo()
    if image is None:
        return jsonify({'error': 'Nada para refazer'}), 400

    session.current_image = image
    return jsonify({
        'image': image_to_base64(image),
        'history': session.history.get_all(),
    })


@app.route('/api/history', methods=['POST'])
def get_history():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    return jsonify({'history': session.history.get_all()})


@app.route('/api/history/goto', methods=['POST'])
def goto_history():
    data = request.get_json()
    session_id = data.get('session_id')
    index = data.get('index', 0)
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    image = session.history.get_image_at(index)
    if image is None:
        return jsonify({'error': 'Índice inválido'}), 400

    session.current_image = image
    return jsonify({
        'image': image_to_base64(image),
    })


@app.route('/api/annotations', methods=['POST'])
def save_annotations():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    session.annotations = data.get('annotations', [])
    return jsonify({'status': 'ok', 'count': len(session.annotations)})


@app.route('/api/annotations/get', methods=['POST'])
def get_annotations():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    return jsonify({'annotations': session.annotations})


@app.route('/api/metadata', methods=['POST'])
def save_metadata():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    for key in ['case_number', 'analyst_name', 'institution', 'notes']:
        if key in data:
            session.metadata[key] = data[key]

    return jsonify({'status': 'ok'})


@app.route('/api/report', methods=['POST'])
def generate_report():
    data = request.get_json()
    session_id = data.get('session_id')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    filename = f"relatorio_{session_id[:8]}.pdf"
    output_path = os.path.join(EXPORT_FOLDER, filename)

    report_gen.generate(session, output_path)

    return jsonify({'filename': filename, 'status': 'ok'})


@app.route('/api/report/download/<filename>')
def download_report(filename):
    path = os.path.join(EXPORT_FOLDER, filename)
    if not os.path.exists(path):
        return jsonify({'error': 'Relatório não encontrado'}), 404
    return send_file(path, as_attachment=True, download_name=filename)


@app.route('/api/export/image', methods=['POST'])
def export_image():
    data = request.get_json()
    session_id = data.get('session_id')
    fmt = data.get('format', 'png')
    session = session_mgr.get_session(session_id)
    if not session:
        return jsonify({'error': 'Sessão não encontrada'}), 404

    filename = f"processed_{session_id[:8]}.{fmt}"
    output_path = os.path.join(EXPORT_FOLDER, filename)
    cv2.imwrite(output_path, session.current_image)

    return send_file(output_path, as_attachment=True, download_name=filename)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
