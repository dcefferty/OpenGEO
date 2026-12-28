#!/usr/bin/env python3
"""Build the rater workbooks from items.json. No AI labels or item metadata go in."""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).parent
LABELS = ["SUPPORTED", "PARTIAL", "NOT_SUPPORTED", "NO_CLAIM"]
F = "Arial"
thin = Side(style="thin", color="BBBBBB")

INSTR = [
    ("How to check each sentence", True),
    ("Each row is one sentence from an AI answer, with the text of every page it cites. The numbers in the sentence, like [3], match the page numbers shown. Judge only from the pages shown, without outside knowledge.", False),
    ("Pick one label in the yellow Your label column, and add a note if you're unsure or the case is odd. Please don't discuss items with the other checker until you have both finished.", False),
    ("", False),
    ("Labels", True),
    ("SUPPORTED: every factual assertion in the sentence is stated or directly implied by at least one of the cited pages. It doesn't need to be on every page.", False),
    ("PARTIAL: the sentence is broadly consistent with the pages but adds a specific detail (a number, a comparison, a cause) that none of them states.", False),
    ("NOT_SUPPORTED: the sentence contradicts the pages, or asserts something none of them addresses.", False),
    ("NO_CLAIM: the sentence's only assertion is that the sources don't give some information, and the pages indeed don't. If the pages do give it, use NOT_SUPPORTED. If the sentence also asserts something else, judge that instead.", False),
    ("", False),
    ("Example (not one of the items)", True),
    ("Sentence: \"Paid plans allow checks every 30 seconds [2], and the free plan costs nothing [2][4].\"  Pages: [2] says paid plans check every 30 s and free plans every 300 s; [4] discusses missed outages.  Label: PARTIAL. Note: \"no page says the free plan costs nothing\".", False),
]

def build(path, items, title):
    wb = Workbook()
    ins = wb.active; ins.title = "Instructions"
    ins.column_dimensions["A"].width = 120
    ins["A1"] = title; ins["A1"].font = Font(name=F, bold=True, size=14)
    for i, (t, bold) in enumerate(INSTR, 3):
        c = ins.cell(row=i, column=1, value=t)
        c.font = Font(name=F, bold=bold, size=11); c.alignment = Alignment(wrap_text=True, vertical="top")
    r = len(INSTR) + 4
    ins.cell(row=r, column=1, value="Progress").font = Font(name=F, bold=True)
    ins.cell(row=r + 1, column=1, value=f'=COUNTA(Items!D2:D{len(items)+1})&" of {len(items)} labelled"').font = Font(name=F)

    ws = wb.create_sheet("Items")
    heads = ["ID", "Sentence", "Cited pages", "Your label", "Note"]
    widths = [8, 45, 95, 18, 35]
    for j, (h, w) in enumerate(zip(heads, widths), 1):
        c = ws.cell(row=1, column=j, value=h)
        c.font = Font(name=F, bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="333333")
        c.alignment = Alignment(vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    dv = DataValidation(type="list", formula1='"' + ",".join(LABELS) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    yellow = PatternFill("solid", fgColor="FFFF00")
    for i, it in enumerate(items, 2):
        pages = "\n\n".join(f"[{n}] {t}" for n, t in it["pages"])
        vals = [it["id"], it["sentence"], pages, None, None]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = Font(name=F, size=10)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
        ws.cell(row=i, column=4).fill = yellow
        ws.cell(row=i, column=5).fill = yellow
        dv.add(f"D{i}")
        ws.row_dimensions[i].height = min(409, max(60, 13 * (len(pages) // 85 + pages.count("\n") + 1)))
    ws.freeze_panes = "B2"
    wb.active = 1
    wb.save(path)

items = json.loads((HERE / "items.json").read_text())
build(HERE / "handcheck_rater1_200.xlsx", items, "Citation hand-check: checker 1 (200 sentences)")
build(HERE / "handcheck_rater2_60.xlsx", [it for it in items if it["second"]],
      "Citation hand-check: checker 2 (60 sentences)")
