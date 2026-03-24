import io
import os
import tempfile
from datetime import datetime

import cv2
import numpy as np
from fpdf import FPDF

from core.history import OPERATION_NAMES


class ReportGenerator:
    """Gera relatório PDF da análise papiloscópica."""

    def generate(self, session_state, output_path: str) -> str:
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=20)
        pdf.add_page()

        # Cabeçalho
        pdf.set_font('Helvetica', 'B', 18)
        pdf.cell(0, 12, 'DACTYLOS', new_x='LMARGIN', new_y='NEXT', align='C')
        pdf.set_font('Helvetica', 'B', 14)
        pdf.cell(0, 10, 'Relatorio de Analise Papiloscopica', new_x='LMARGIN', new_y='NEXT', align='C')
        pdf.ln(5)

        # Metadados
        pdf.set_font('Helvetica', '', 11)
        meta = session_state.metadata
        pdf.cell(0, 7, f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}", new_x='LMARGIN', new_y='NEXT')
        if meta.get('case_number'):
            pdf.cell(0, 7, f"Numero do Caso: {meta['case_number']}", new_x='LMARGIN', new_y='NEXT')
        if meta.get('analyst_name'):
            pdf.cell(0, 7, f"Perito: {meta['analyst_name']}", new_x='LMARGIN', new_y='NEXT')
        if meta.get('institution'):
            pdf.cell(0, 7, f"Instituicao: {meta['institution']}", new_x='LMARGIN', new_y='NEXT')
        pdf.cell(0, 7, f"Arquivo Original: {meta.get('filename', 'N/A')}", new_x='LMARGIN', new_y='NEXT')
        pdf.ln(5)

        # Linha separadora
        pdf.set_draw_color(100, 100, 100)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)

        # Imagem Original
        pdf.set_font('Helvetica', 'B', 13)
        pdf.cell(0, 8, 'Imagem Original', new_x='LMARGIN', new_y='NEXT')
        pdf.ln(3)
        self._add_image(pdf, session_state.original_image)
        pdf.ln(5)

        # Imagem Processada
        pdf.add_page()
        pdf.set_font('Helvetica', 'B', 13)
        pdf.cell(0, 8, 'Imagem Processada', new_x='LMARGIN', new_y='NEXT')
        pdf.ln(3)
        self._add_image(pdf, session_state.current_image)
        pdf.ln(5)

        # Histórico de Operações
        pdf.add_page()
        pdf.set_font('Helvetica', 'B', 13)
        pdf.cell(0, 8, 'Operacoes Realizadas', new_x='LMARGIN', new_y='NEXT')
        pdf.ln(3)

        history = session_state.history.get_all()
        pdf.set_font('Helvetica', '', 10)
        for i, entry in enumerate(history):
            if entry['operation'] == 'upload':
                continue
            display_name = OPERATION_NAMES.get(entry['operation'], entry['operation'])
            params_str = ', '.join(
                f"{k}={v}" for k, v in entry['parameters'].items()
            ) if entry['parameters'] else 'padrao'
            pdf.cell(
                0, 6,
                f"{i}. {display_name} ({params_str}) - {entry['timestamp']}",
                new_x='LMARGIN', new_y='NEXT'
            )

        # Anotações (Pontos Característicos)
        if session_state.annotations:
            pdf.ln(5)
            pdf.set_font('Helvetica', 'B', 13)
            pdf.cell(0, 8, 'Pontos Caracteristicos Identificados', new_x='LMARGIN', new_y='NEXT')
            pdf.ln(3)

            # Imagem com anotações
            annotated = self._draw_annotations(
                session_state.current_image, session_state.annotations
            )
            self._add_image(pdf, annotated)
            pdf.ln(3)

            # Tabela de pontos
            pdf.set_font('Helvetica', 'B', 10)
            pdf.cell(15, 7, '#', border=1, align='C')
            pdf.cell(30, 7, 'Tipo', border=1, align='C')
            pdf.cell(30, 7, 'X', border=1, align='C')
            pdf.cell(30, 7, 'Y', border=1, align='C')
            pdf.cell(85, 7, 'Observacao', border=1, align='C')
            pdf.ln()

            pdf.set_font('Helvetica', '', 9)
            type_names = {
                'ending': 'Terminacao',
                'bifurcation': 'Bifurcacao',
                'other': 'Outro',
            }
            for i, ann in enumerate(session_state.annotations, 1):
                pdf.cell(15, 6, str(i), border=1, align='C')
                pdf.cell(30, 6, type_names.get(ann.get('type', ''), ann.get('type', '')), border=1, align='C')
                pdf.cell(30, 6, str(int(ann['x'])), border=1, align='C')
                pdf.cell(30, 6, str(int(ann['y'])), border=1, align='C')
                pdf.cell(85, 6, ann.get('label', ''), border=1)
                pdf.ln()

        # Observações
        if meta.get('notes'):
            pdf.ln(5)
            pdf.set_font('Helvetica', 'B', 13)
            pdf.cell(0, 8, 'Observacoes', new_x='LMARGIN', new_y='NEXT')
            pdf.ln(3)
            pdf.set_font('Helvetica', '', 10)
            pdf.multi_cell(0, 6, meta['notes'])

        # Rodapé
        pdf.ln(10)
        pdf.set_draw_color(100, 100, 100)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)
        pdf.set_font('Helvetica', 'I', 9)
        pdf.cell(0, 5, 'Relatorio gerado por Dactylos - Ferramenta de Analise Papiloscopica', new_x='LMARGIN', new_y='NEXT', align='C')
        pdf.cell(0, 5, f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", new_x='LMARGIN', new_y='NEXT', align='C')

        pdf.output(output_path)
        return output_path

    def _add_image(self, pdf, image: np.ndarray):
        """Adiciona imagem numpy ao PDF."""
        tmp = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        try:
            cv2.imwrite(tmp.name, image)
            img_w = image.shape[1]
            img_h = image.shape[0]
            max_w = 180
            max_h = 200
            ratio = min(max_w / img_w, max_h / img_h)
            display_w = img_w * ratio
            display_h = img_h * ratio
            x = (210 - display_w) / 2
            pdf.image(tmp.name, x=x, w=display_w, h=display_h)
        finally:
            os.unlink(tmp.name)

    def _draw_annotations(self, image: np.ndarray, annotations: list) -> np.ndarray:
        """Desenha anotações de minúcias na imagem."""
        if len(image.shape) == 2:
            annotated = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        else:
            annotated = image.copy()

        colors = {
            'ending': (0, 0, 255),      # vermelho
            'bifurcation': (0, 255, 0),  # verde
            'other': (255, 0, 0),        # azul
        }

        for i, ann in enumerate(annotations, 1):
            x, y = int(ann['x']), int(ann['y'])
            ann_type = ann.get('type', 'other')
            color = colors.get(ann_type, (255, 255, 0))

            cv2.circle(annotated, (x, y), 8, color, 2)
            cv2.putText(
                annotated, str(i), (x + 10, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1
            )

        return annotated
