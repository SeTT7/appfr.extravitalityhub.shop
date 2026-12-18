"""
Traduz os 4 PDFs do ingles para o frances (FR) via Google Translate (client=gtx).
Mantem a capa (pagina 1) original. Gera novos PDFs em frances em Entregavel FR/pdfs/.
"""
import os, sys, io, time, json, urllib.request, urllib.parse
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)

INPUT_FOLDER  = r"H:\PLR2024\ED ESPANHOL\The Calling Of Angel\TheCallingOfAngelPage\Entregavel EUA\pdfs"
OUTPUT_FOLDER = r"H:\PLR2024\ED ESPANHOL\The Calling Of Angel\TheCallingOfAngelPage\Entregavel FR\pdfs"

FONT_NAME = 'Times-Roman'
ttf_path = r"C:\Windows\Fonts\times.ttf"
if os.path.exists(ttf_path):
    pdfmetrics.registerFont(TTFont('TimesNewRoman', ttf_path))
    FONT_NAME = 'TimesNewRoman'

FAIL_COUNT = 0

def gtx_translate(chunk):
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=fr&dt=t"
    data = urllib.parse.urlencode({"q": chunk}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    return "".join(seg[0] for seg in res[0] if seg and seg[0])

def translate_text(text, max_chunk=4200):
    global FAIL_COUNT
    if not text or not text.strip():
        return ""
    chunks, current = [], ""
    for line in text.split('\n'):
        if len(current) + len(line) + 1 < max_chunk:
            current += line + '\n'
        else:
            if current: chunks.append(current)
            current = line + '\n'
    if current: chunks.append(current)

    translated = []
    for c in chunks:
        for attempt in range(4):
            try:
                t = gtx_translate(c)
                translated.append(t or c)
                break
            except Exception as e:
                if attempt == 3:
                    FAIL_COUNT += 1
                    print(f"      [WARN] traducao falhou apos 4 tentativas: {e}")
                    translated.append(c)
                else:
                    time.sleep(2 * (attempt + 1))
        time.sleep(0.12)
    return '\n'.join(translated)

def safe_html(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def make_french_body(pages_text):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
                            leftMargin=0.85*inch, rightMargin=0.85*inch,
                            topMargin=0.95*inch, bottomMargin=0.95*inch)
    styles = getSampleStyleSheet()
    body = ParagraphStyle(
        'Body', parent=styles['Normal'],
        fontName=FONT_NAME, fontSize=11.5,
        leading=16, alignment=TA_LEFT,
        spaceBefore=3, spaceAfter=6,
    )
    story = []
    for i, txt in enumerate(pages_text):
        if not txt.strip():
            story.append(Spacer(1, 0.2*inch))
        else:
            for para in txt.split('\n\n'):
                clean = ' '.join(para.split('\n')).strip()
                if clean:
                    try:
                        story.append(Paragraph(safe_html(clean), body))
                    except Exception as ex:
                        print(f"      paragraph error: {ex}")
        if i < len(pages_text) - 1:
            story.append(PageBreak())
    doc.build(story)
    buf.seek(0)
    return buf

def process_pdf(in_path, out_path):
    name = os.path.basename(in_path)
    print(f"\n[+] {name} (font={FONT_NAME})")
    reader = PdfReader(in_path)
    n = len(reader.pages)
    print(f"    {n} paginas. Traduzindo paginas 2-{n}...")
    pages = []
    start = time.time()
    for i in range(1, n):
        text = reader.pages[i].extract_text() or ""
        pages.append(translate_text(text))
        if (i + 1) % 20 == 0 or i + 1 == n:
            print(f"    ... {i+1}/{n} ({time.time()-start:.0f}s)")
    body_pdf = make_french_body(pages)
    writer = PdfWriter()
    writer.add_page(reader.pages[0])
    body_reader = PdfReader(body_pdf)
    for p in body_reader.pages:
        writer.add_page(p)
    with open(out_path, "wb") as f:
        writer.write(f)
    size_kb = os.path.getsize(out_path) / 1024
    print(f"    Salvo: {out_path} ({size_kb:.0f} KB, {len(writer.pages)} pags)")

def main():
    if not os.path.isdir(INPUT_FOLDER):
        print(f"Pasta de entrada nao existe: {INPUT_FOLDER}")
        sys.exit(1)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    pdfs = sorted([f for f in os.listdir(INPUT_FOLDER) if f.endswith('.pdf')])
    print(f"PDFs para traduzir ({len(pdfs)}): {pdfs}")
    t0 = time.time()
    for pdf in pdfs:
        try:
            process_pdf(os.path.join(INPUT_FOLDER, pdf),
                        os.path.join(OUTPUT_FOLDER, pdf))
        except Exception as e:
            print(f"  ERRO em {pdf}: {e}")
    print(f"\n[DONE] Todos os PDFs processados em {time.time()-t0:.0f}s | falhas={FAIL_COUNT}")

if __name__ == "__main__":
    main()
