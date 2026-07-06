from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem, PageBreak

BASE = Path(__file__).resolve().parent
MD_PATH = BASE / 'informe_backend_estacion_pedidos_flask.md'
PDF_PATH = BASE / 'informe_backend_estacion_pedidos_flask.pdf'

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleCustom', parent=styles['Title'], fontSize=20, leading=24, spaceAfter=16, textColor=colors.HexColor('#2f2a1f')))
styles.add(ParagraphStyle(name='H1Custom', parent=styles['Heading1'], fontSize=15, leading=18, spaceBefore=12, spaceAfter=8, textColor=colors.HexColor('#6b5e3c')))
styles.add(ParagraphStyle(name='BodyCustom', parent=styles['BodyText'], fontSize=10, leading=14, spaceAfter=6))
styles.add(ParagraphStyle(name='CodeCustom', parent=styles['Code'], fontSize=8, leading=10, backColor=colors.HexColor('#f4f4f4'), borderPadding=4))

def clean(text: str) -> str:
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def build_pdf():
    doc = SimpleDocTemplate(str(PDF_PATH), pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=1.6*cm, bottomMargin=1.6*cm)
    story = []
    bullet_buffer = []
    code_mode = False
    code_lines = []

    def flush_bullets():
        nonlocal bullet_buffer
        if bullet_buffer:
            story.append(ListFlowable([ListItem(Paragraph(clean(item), styles['BodyCustom'])) for item in bullet_buffer], bulletType='bullet', leftIndent=14))
            story.append(Spacer(1, 4))
            bullet_buffer = []

    def flush_code():
        nonlocal code_lines, code_mode
        if code_lines:
            story.append(Paragraph(clean('<br/>'.join(code_lines)), styles['CodeCustom']))
            story.append(Spacer(1, 6))
            code_lines = []
        code_mode = False

    for raw_line in MD_PATH.read_text(encoding='utf-8').splitlines():
        line = raw_line.rstrip()
        if line.startswith('```'):
            if code_mode:
                flush_code()
            else:
                flush_bullets()
                code_mode = True
            continue
        if code_mode:
            code_lines.append(line)
            continue
        if not line:
            flush_bullets()
            story.append(Spacer(1, 4))
            continue
        if line.startswith('# '):
            flush_bullets()
            story.append(Paragraph(clean(line[2:]), styles['TitleCustom']))
            continue
        if line.startswith('## '):
            flush_bullets()
            story.append(Paragraph(clean(line[3:]), styles['H1Custom']))
            continue
        if line.startswith('- '):
            bullet_buffer.append(line[2:])
            continue
        flush_bullets()
        story.append(Paragraph(clean(line), styles['BodyCustom']))

    flush_bullets()
    flush_code()

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.grey)
        canvas.drawRightString(A4[0] - 2*cm, 1*cm, f'Página {doc.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)

if __name__ == '__main__':
    build_pdf()
    print(PDF_PATH)
