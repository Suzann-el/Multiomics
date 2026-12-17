from datetime import datetime
from fpdf import FPDF


def _pct(v):
    return "n/a" if v is None else f"{v:.1%}"


def generate_report(result):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, "MultiOmics Response Predictor", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Rapport du {datetime.now():%d/%m/%Y %H:%M}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(8)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Resultats", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for label, value in [("Sensibilite erlotinib", _pct(result["prob_erlotinib"])),
                         ("Survie 5 ans", _pct(result["prob_survival_5y"]))]:
        pdf.cell(90, 8, label, border=1)
        pdf.cell(0, 8, value, border=1, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 10, "Interpretation", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    for line in result["clinical_interpretation"].split("\n"):
        pdf.multi_cell(0, 7, line.encode("latin-1", "replace").decode("latin-1"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(128, 128, 128)
    pdf.cell(0, 5, "Rapport a usage de recherche uniquement.", new_x="LMARGIN", new_y="NEXT", align="C")
    return bytes(pdf.output())
