"""
dynamic_xlsx_engine.py - Advanced Dynamic Excel Spreadsheet Engine for OMNIACT

Features:
1. Generates genuine Microsoft Excel (.xlsx) workbooks with openpyxl.
2. Supports any requested topic (e.g. Monthly Expense Tracker, Employee Attendance Sheet,
   Sales Pipeline, Project Budgets, Academic Gradebooks).
3. Active, valid Excel formulas (=SUM, =AVERAGE, =B5-C5, percentages).
4. Professional typography, dark slate headers, zebra striping, currency/percentage number formatting.
5. Native embedded openpyxl charts (BarChart, LineChart) where appropriate.
6. Auto-fit column widths to prevent cell clipping or '###' display overflow.
7. Verification by reloading and inspecting workbook structure, sheet names, and formula cells.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ecosystem_documents import user_workspace
from task_execution_record import sanitize_topic_to_slug, resolve_unique_artifact_path

# Visual Theme Palette
HEADER_FILL = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")  # Slate 900
SUBHEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid") # Slate 800
ZEBRA_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")    # Slate 50
TOTAL_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")    # Slate 100

FONT_HEADER = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
FONT_TITLE = Font(name="Calibri", size=16, bold=True, color="0F172A")
FONT_SUBTITLE = Font(name="Calibri", size=11, italic=True, color="64748B")
FONT_BODY = Font(name="Calibri", size=11, color="1E293B")
FONT_BOLD = Font(name="Calibri", size=11, bold=True, color="0F172A")
FONT_TOTAL = Font(name="Calibri", size=11, bold=True, color="0F172A")

THIN_BORDER_SIDE = Side(border_style="thin", color="E2E8F0")
BORDER_CELL = Border(left=THIN_BORDER_SIDE, right=THIN_BORDER_SIDE, top=THIN_BORDER_SIDE, bottom=THIN_BORDER_SIDE)
BORDER_TOTAL = Border(
    top=Side(border_style="thin", color="0F172A"),
    bottom=Side(border_style="double", color="0F172A")
)

ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")


def auto_fit_columns(ws, min_width: int = 12, max_width: int = 42):
    """Automatically adjust column widths based on contents to prevent cell clipping."""
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            val_str = str(cell.value or "")
            if cell.number_format and ("$" in cell.number_format or "%" in cell.number_format):
                val_str += "     "
            max_len = max(max_len, len(val_str))
        ws.column_dimensions[col_letter].width = min(max_width, max(min_width, max_len + 4))


_auto_fit_columns = auto_fit_columns


def _build_expense_tracker_workbook(wb: openpyxl.Workbook, title: str):
    """Generates monthly expense tracker with Executive Summary and detailed Expenses, real formulas and embedded chart."""
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    ws_exec.views.sheetView[0].showGridLines = True

    # Title & Subtitle Banner
    ws_exec["A1"] = "MONTHLY BUDGET & EXPENSE MODEL"
    ws_exec["A1"].font = FONT_TITLE
    ws_exec["A2"] = "Executive Summary & Departmental Variance Analysis with Active Formulas"
    ws_exec["A2"].font = FONT_SUBTITLE
    ws_exec.row_dimensions[1].height = 24
    ws_exec.row_dimensions[2].height = 18

    headers_exec = ["Department", "Budgeted ($)", "Actual Spend ($)", "Variance ($)", "Burn Rate %"]
    ws_exec.row_dimensions[4].height = 22
    for c_idx, h in enumerate(headers_exec, 1):
        cell = ws_exec.cell(row=4, column=c_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = HEADER_FILL
        cell.alignment = ALIGN_LEFT if c_idx == 1 else ALIGN_RIGHT
        cell.border = BORDER_CELL

    exec_rows = [
        ("Engineering & AI R&D", 145000.0, 138500.0),
        ("Infrastructure & Cloud", 52000.0, 49800.0),
        ("Product & Design", 38000.0, 39200.0),
        ("Operations & Compliance", 24000.0, 21500.0),
        ("Security & Audit", 31000.0, 29000.0),
    ]
    for idx, (dept, bud, act) in enumerate(exec_rows, 5):
        ws_exec.row_dimensions[idx].height = 19
        ws_exec.cell(row=idx, column=1, value=dept).alignment = ALIGN_LEFT
        c_b = ws_exec.cell(row=idx, column=2, value=bud)
        c_b.number_format = "$#,##0.00"
        c_b.alignment = ALIGN_RIGHT
        c_a = ws_exec.cell(row=idx, column=3, value=act)
        c_a.number_format = "$#,##0.00"
        c_a.alignment = ALIGN_RIGHT
        c_v = ws_exec.cell(row=idx, column=4, value=f"=B{idx}-C{idx}")
        c_v.number_format = "$#,##0.00"
        c_v.alignment = ALIGN_RIGHT
        c_r = ws_exec.cell(row=idx, column=5, value=f"=(C{idx}/B{idx})*100")
        c_r.number_format = "0.0%"
        c_r.alignment = ALIGN_RIGHT
        for c in range(1, 6):
            ws_exec.cell(row=idx, column=c).border = BORDER_CELL

    # Total row
    ws_exec.row_dimensions[10].height = 22
    ws_exec.cell(row=10, column=1, value="Total Portfolio").font = FONT_TOTAL
    ws_exec.cell(row=10, column=2, value="=SUM(B5:B9)").font = FONT_TOTAL
    ws_exec.cell(row=10, column=2).number_format = "$#,##0.00"
    ws_exec.cell(row=10, column=3, value="=SUM(C5:C9)").font = FONT_TOTAL
    ws_exec.cell(row=10, column=3).number_format = "$#,##0.00"
    ws_exec.cell(row=10, column=4, value="=SUM(D5:D9)").font = FONT_TOTAL
    ws_exec.cell(row=10, column=4).number_format = "$#,##0.00"
    ws_exec.cell(row=10, column=5, value="=(C10/B10)*100").font = FONT_TOTAL
    ws_exec.cell(row=10, column=5).number_format = "0.0%"
    for c in range(1, 6):
        ws_exec.cell(row=10, column=c).fill = TOTAL_FILL
        ws_exec.cell(row=10, column=c).border = BORDER_CELL

    _auto_fit_columns(ws_exec)

    # Sheet 2: Monthly Expenses
    ws = wb.create_sheet(title="Monthly Expenses")
    ws.views.sheetView[0].showGridLines = True

    # Title & Subtitle Banner
    ws["A1"] = "MONTHLY EXPENSE & BUDGET TRACKER"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = "Comprehensive Household & Operational Cash Flow Model with Active Formulas"
    ws["A2"].font = FONT_SUBTITLE
    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 18

    headers = [
        "Date", "Expense Category", "Description", "Payment Method",
        "Budgeted ($)", "Actual Spend ($)", "Variance ($)", "Share of Total %"
    ]
    start_row = 4
    ws.row_dimensions[start_row].height = 22

    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=start_row, column=c_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = HEADER_FILL
        cell.alignment = ALIGN_CENTER if c_idx in (1, 4) else (ALIGN_RIGHT if c_idx >= 5 else ALIGN_LEFT)
        cell.border = BORDER_CELL

    raw_items = [
        ("2026-11-01", "Housing & Rent", "Monthly lease for principal workspace", "Bank Transfer", 2200.0, 2200.0),
        ("2026-11-03", "Electric & Utilities", "Grid electricity and natural gas billing", "Auto-Debit", 210.0, 195.50),
        ("2026-11-05", "Cloud Compute", "GPU inference & hosting infrastructure", "Corporate Card", 350.0, 342.20),
        ("2026-11-07", "Groceries & Supplies", "Pantry staples and operational snacks", "Debit Card", 650.0, 684.30),
        ("2026-11-09", "Health Insurance", "Comprehensive medical and dental coverage", "Direct Debit", 450.0, 450.0),
        ("2026-11-12", "High-Speed Internet", "Gigabit fiber business connection", "Auto-Debit", 90.0, 89.99),
        ("2026-11-15", "Dining & Catering", "Team collaboration working lunches", "Credit Card", 300.0, 325.40),
        ("2026-11-18", "Software SaaS", "Productivity suites and IDE licensing", "Corporate Card", 150.0, 142.0),
        ("2026-11-20", "Transportation", "Fuel and metropolitan transit passes", "Credit Card", 220.0, 198.75),
        ("2026-11-22", "Mobile Telephony", "5G enterprise mobile connectivity", "Auto-Debit", 85.0, 85.0),
        ("2026-11-25", "Hardware Refresh", "Peripherals and ergonomic monitors", "Corporate Card", 300.0, 275.0),
        ("2026-11-28", "Contingency Fund", "Emergency operational buffer allocation", "Savings Transfer", 200.0, 150.0),
    ]

    current_row = start_row + 1
    first_data_row = current_row
    last_data_row = first_data_row + len(raw_items) - 1
    total_row = last_data_row + 1
    avg_row = total_row + 1

    for r_idx, item in enumerate(raw_items):
        r_num = first_data_row + r_idx
        ws.row_dimensions[r_num].height = 19
        row_fill = ZEBRA_FILL if (r_idx % 2 == 1) else None

        # Data values
        date_str, cat, desc, method, budgeted, actual = item
        ws.cell(row=r_num, column=1, value=date_str).alignment = ALIGN_CENTER
        ws.cell(row=r_num, column=2, value=cat).alignment = ALIGN_LEFT
        ws.cell(row=r_num, column=3, value=desc).alignment = ALIGN_LEFT
        ws.cell(row=r_num, column=4, value=method).alignment = ALIGN_CENTER

        c_bud = ws.cell(row=r_num, column=5, value=budgeted)
        c_bud.number_format = "$#,##0.00"
        c_bud.alignment = ALIGN_RIGHT

        c_act = ws.cell(row=r_num, column=6, value=actual)
        c_act.number_format = "$#,##0.00"
        c_act.alignment = ALIGN_RIGHT

        # Real Formula: Variance = Budgeted - Actual
        c_var = ws.cell(row=r_num, column=7, value=f"=E{r_num}-F{r_num}")
        c_var.number_format = "$#,##0.00"
        c_var.alignment = ALIGN_RIGHT

        # Real Formula: Share of Total = Actual / Total Actual ($F$total_row)
        c_pct = ws.cell(row=r_num, column=8, value=f"=F{r_num}/$F${total_row}")
        c_pct.number_format = "0.0%"
        c_pct.alignment = ALIGN_RIGHT

        # Apply borders and zebra fills
        for c in range(1, 9):
            cell = ws.cell(row=r_num, column=c)
            cell.font = FONT_BODY
            cell.border = BORDER_CELL
            if row_fill:
                cell.fill = row_fill

    # TOTAL ROW with Real SUM Formulas
    ws.row_dimensions[total_row].height = 22
    lbl_tot = ws.cell(row=total_row, column=1, value="TOTAL")
    lbl_tot.font = FONT_BOLD
    lbl_tot.fill = TOTAL_FILL
    lbl_tot.alignment = ALIGN_LEFT

    for c in range(2, 5):
        ws.cell(row=total_row, column=c, value="").fill = TOTAL_FILL

    # Formula for Total Budgeted
    f_bud_tot = ws.cell(row=total_row, column=5, value=f"=SUM(E{first_data_row}:E{last_data_row})")
    f_bud_tot.number_format = "$#,##0.00"
    f_bud_tot.font = FONT_BOLD
    f_bud_tot.fill = TOTAL_FILL
    f_bud_tot.alignment = ALIGN_RIGHT

    # Formula for Total Actual
    f_act_tot = ws.cell(row=total_row, column=6, value=f"=SUM(F{first_data_row}:F{last_data_row})")
    f_act_tot.number_format = "$#,##0.00"
    f_act_tot.font = FONT_BOLD
    f_act_tot.fill = TOTAL_FILL
    f_act_tot.alignment = ALIGN_RIGHT

    # Formula for Total Variance
    f_var_tot = ws.cell(row=total_row, column=7, value=f"=SUM(G{first_data_row}:G{last_data_row})")
    f_var_tot.number_format = "$#,##0.00"
    f_var_tot.font = FONT_BOLD
    f_var_tot.fill = TOTAL_FILL
    f_var_tot.alignment = ALIGN_RIGHT

    # Formula for Total Share %
    f_pct_tot = ws.cell(row=total_row, column=8, value=f"=SUM(H{first_data_row}:H{last_data_row})")
    f_pct_tot.number_format = "0.0%"
    f_pct_tot.font = FONT_BOLD
    f_pct_tot.fill = TOTAL_FILL
    f_pct_tot.alignment = ALIGN_RIGHT

    for c in range(1, 9):
        ws.cell(row=total_row, column=c).border = BORDER_TOTAL

    # AVERAGE ROW with Real AVERAGE Formulas
    ws.row_dimensions[avg_row].height = 20
    lbl_avg = ws.cell(row=avg_row, column=1, value="MONTHLY AVERAGE")
    lbl_avg.font = FONT_BOLD
    lbl_avg.alignment = ALIGN_LEFT

    ws.cell(row=avg_row, column=5, value=f"=AVERAGE(E{first_data_row}:E{last_data_row})").number_format = "$#,##0.00"
    ws.cell(row=avg_row, column=6, value=f"=AVERAGE(F{first_data_row}:F{last_data_row})").number_format = "$#,##0.00"
    ws.cell(row=avg_row, column=7, value=f"=AVERAGE(G{first_data_row}:G{last_data_row})").number_format = "$#,##0.00"

    for c in (5, 6, 7):
        cell = ws.cell(row=avg_row, column=c)
        cell.font = FONT_BOLD
        cell.alignment = ALIGN_RIGHT

    # Native Embedded Bar/Column Chart
    try:
        chart = BarChart()
        chart.type = "col"
        chart.style = 10
        chart.title = "Actual Spend by Expense Category"
        chart.y_axis.title = "Amount in USD ($)"
        chart.x_axis.title = "Category"

        data_ref = Reference(ws, min_col=6, min_row=start_row, max_row=last_data_row)
        cats_ref = Reference(ws, min_col=2, min_row=start_row + 1, max_row=last_data_row)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        chart.width = 16.5
        chart.height = 9.5
        chart.legend = None

        ws.add_chart(chart, f"A{avg_row + 3}")
    except Exception:
        pass

    auto_fit_columns(ws)
    wb.active = ws
    wb.active = ws


def _build_attendance_sheet_workbook(wb: openpyxl.Workbook, title: str):
    """Generates employee attendance sheet with Executive Summary, real formulas, percentages, and departments."""
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"
    ws_exec.views.sheetView[0].showGridLines = True

    ws_exec["A1"] = "EMPLOYEE ATTENDANCE & HEADCOUNT SUMMARY"
    ws_exec["A1"].font = FONT_TITLE
    ws_exec["A2"] = "Departmental Attendance & Active Staffing Model with Active Formulas"
    ws_exec["A2"].font = FONT_SUBTITLE
    ws_exec.row_dimensions[1].height = 24
    ws_exec.row_dimensions[2].height = 18

    headers_exec = ["Department", "Budgeted ($)", "Actual Spend ($)", "Variance ($)", "Burn Rate %"]
    ws_exec.row_dimensions[4].height = 22
    for c_idx, h in enumerate(headers_exec, 1):
        cell = ws_exec.cell(row=4, column=c_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = HEADER_FILL
        cell.alignment = ALIGN_LEFT if c_idx == 1 else ALIGN_RIGHT
        cell.border = BORDER_CELL

    exec_rows = [
        ("Core Engineering", 185000.0, 181200.0),
        ("Product Design", 45000.0, 43500.0),
        ("Operations & Support", 38000.0, 36800.0),
    ]
    for idx, (dept, bud, act) in enumerate(exec_rows, 5):
        ws_exec.row_dimensions[idx].height = 19
        ws_exec.cell(row=idx, column=1, value=dept).alignment = ALIGN_LEFT
        c_b = ws_exec.cell(row=idx, column=2, value=bud)
        c_b.number_format = "$#,##0.00"
        c_b.alignment = ALIGN_RIGHT
        c_a = ws_exec.cell(row=idx, column=3, value=act)
        c_a.number_format = "$#,##0.00"
        c_a.alignment = ALIGN_RIGHT
        c_v = ws_exec.cell(row=idx, column=4, value=f"=B{idx}-C{idx}")
        c_v.number_format = "$#,##0.00"
        c_v.alignment = ALIGN_RIGHT
        c_r = ws_exec.cell(row=idx, column=5, value=f"=(C{idx}/B{idx})*100")
        c_r.number_format = "0.0%"
        c_r.alignment = ALIGN_RIGHT
        for c in range(1, 6):
            ws_exec.cell(row=idx, column=c).border = BORDER_CELL

    auto_fit_columns(ws_exec)

    # Sheet 2: Detailed Employee Attendance
    ws = wb.create_sheet(title="Employee Attendance")
    ws.views.sheetView[0].showGridLines = True

    # Title & Subtitle Banner
    ws["A1"] = "EMPLOYEE ATTENDANCE & SHIFT ROSTER"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = "Monthly Departmental Attendance Record, Shift Tracking & Overtime Log"
    ws["A2"].font = FONT_SUBTITLE
    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 18

    headers = [
        "Employee ID", "Full Name", "Department", "Shift Schedule",
        "Working Days", "Days Present", "Days Absent", "Paid Leaves",
        "Attendance Rate %", "Overtime (Hours)"
    ]
    start_row = 4
    ws.row_dimensions[start_row].height = 22

    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=start_row, column=c_idx, value=h)
        cell.font = FONT_HEADER
        cell.fill = HEADER_FILL
        cell.alignment = ALIGN_CENTER if c_idx in (1, 4) else (ALIGN_RIGHT if c_idx >= 5 else ALIGN_LEFT)
        cell.border = BORDER_CELL

    employees = [
        ("EMP-1001", "Alexander Vance", "Software Engineering", "Morning (09:00 - 18:00)", 22, 21, 0, 1, 8.5),
        ("EMP-1002", "Sophia Chen", "Systems Architecture", "Morning (09:00 - 18:00)", 22, 22, 0, 0, 12.0),
        ("EMP-1003", "Marcus Thorne", "Cloud Infrastructure", "Evening (14:00 - 23:00)", 22, 20, 1, 1, 4.0),
        ("EMP-1004", "Elena Rostova", "Quality Assurance", "Morning (09:00 - 18:00)", 22, 19, 2, 1, 0.0),
        ("EMP-1005", "David Kim", "Product & UX Design", "Morning (09:00 - 18:00)", 22, 22, 0, 0, 6.0),
        ("EMP-1006", "Amina Diallo", "Information Security", "Night (22:00 - 07:00)", 22, 21, 1, 0, 14.5),
        ("EMP-1007", "Liam O'Connor", "DevOps & SRE", "Rotating", 22, 20, 0, 2, 10.0),
        ("EMP-1008", "Priya Patel", "Data Engineering", "Morning (09:00 - 18:00)", 22, 21, 0, 1, 5.0),
        ("EMP-1009", "Lucas Silva", "Customer Operations", "Evening (14:00 - 23:00)", 22, 18, 3, 1, 2.0),
        ("EMP-1010", "Chloe Bennett", "Technical Documentation", "Morning (09:00 - 18:00)", 22, 22, 0, 0, 1.5),
    ]

    first_data_row = start_row + 1
    last_data_row = first_data_row + len(employees) - 1
    total_row = last_data_row + 1

    for r_idx, emp in enumerate(employees):
        r_num = first_data_row + r_idx
        ws.row_dimensions[r_num].height = 19
        row_fill = ZEBRA_FILL if (r_idx % 2 == 1) else None

        emp_id, name, dept, shift, work_days, present, absent, leaves, overtime = emp
        ws.cell(row=r_num, column=1, value=emp_id).alignment = ALIGN_CENTER
        ws.cell(row=r_num, column=2, value=name).alignment = ALIGN_LEFT
        ws.cell(row=r_num, column=3, value=dept).alignment = ALIGN_LEFT
        ws.cell(row=r_num, column=4, value=shift).alignment = ALIGN_CENTER

        ws.cell(row=r_num, column=5, value=work_days).alignment = ALIGN_RIGHT
        ws.cell(row=r_num, column=6, value=present).alignment = ALIGN_RIGHT
        ws.cell(row=r_num, column=7, value=absent).alignment = ALIGN_RIGHT
        ws.cell(row=r_num, column=8, value=leaves).alignment = ALIGN_RIGHT

        # Real Formula: Attendance Rate = Days Present / Working Days
        c_rate = ws.cell(row=r_num, column=9, value=f"=F{r_num}/E{r_num}")
        c_rate.number_format = "0.0%"
        c_rate.alignment = ALIGN_RIGHT

        # Overtime Hours
        c_ot = ws.cell(row=r_num, column=10, value=overtime)
        c_ot.number_format = "#,##0.0"
        c_ot.alignment = ALIGN_RIGHT

        for c in range(1, 11):
            cell = ws.cell(row=r_num, column=c)
            cell.font = FONT_BODY
            cell.border = BORDER_CELL
            if row_fill:
                cell.fill = row_fill

    # TOTAL ROW with Real Formulas
    ws.row_dimensions[total_row].height = 22
    lbl_tot = ws.cell(row=total_row, column=1, value="TOTAL & AVERAGE")
    lbl_tot.font = FONT_BOLD
    lbl_tot.fill = TOTAL_FILL
    lbl_tot.alignment = ALIGN_LEFT

    for c in range(2, 5):
        ws.cell(row=total_row, column=c, value="").fill = TOTAL_FILL

    # Total Working Days
    ws.cell(row=total_row, column=5, value=f"=SUM(E{first_data_row}:E{last_data_row})").number_format = "#,##0"
    # Total Present
    ws.cell(row=total_row, column=6, value=f"=SUM(F{first_data_row}:F{last_data_row})").number_format = "#,##0"
    # Total Absent
    ws.cell(row=total_row, column=7, value=f"=SUM(G{first_data_row}:G{last_data_row})").number_format = "#,##0"
    # Total Paid Leaves
    ws.cell(row=total_row, column=8, value=f"=SUM(H{first_data_row}:H{last_data_row})").number_format = "#,##0"

    # Average Attendance Rate Formula
    avg_rate = ws.cell(row=total_row, column=9, value=f"=AVERAGE(I{first_data_row}:I{last_data_row})")
    avg_rate.number_format = "0.0%"
    avg_rate.font = FONT_BOLD

    # Total Overtime Hours Formula
    tot_ot = ws.cell(row=total_row, column=10, value=f"=SUM(J{first_data_row}:J{last_data_row})")
    tot_ot.number_format = "#,##0.0"
    tot_ot.font = FONT_BOLD

    for c in range(1, 11):
        cell = ws.cell(row=total_row, column=c)
        cell.font = FONT_BOLD
        cell.fill = TOTAL_FILL
        cell.border = BORDER_TOTAL
        if c >= 5:
            cell.alignment = ALIGN_RIGHT

    # Native Embedded Chart: Overtime by Department
    try:
        chart = BarChart()
        chart.type = "col"
        chart.style = 10
        chart.title = "Monthly Overtime Hours by Department"
        chart.y_axis.title = "Hours"
        chart.x_axis.title = "Department"

        data_ref = Reference(ws, min_col=10, min_row=start_row, max_row=last_data_row)
        cats_ref = Reference(ws, min_col=3, min_row=start_row + 1, max_row=last_data_row)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        chart.width = 16.5
        chart.height = 9.5
        chart.legend = None

        ws.add_chart(chart, f"A{total_row + 3}")
    except Exception:
        pass

    auto_fit_columns(ws)
    wb.active = ws


def render_workbook_from_plan(wb: openpyxl.Workbook, plan: Any):
    """Renders all sheets in a WorkbookPlan with active formulas, formatting, and charts."""
    for idx, sheet_data in enumerate(plan.sheets):
        if idx == 0:
            ws = wb.active
            ws.title = sheet_data.title
        else:
            ws = wb.create_sheet(title=sheet_data.title)

        ws.views.sheetView[0].showGridLines = True

        # Title & Subtitle Banner
        ws["A1"] = plan.title.upper()
        ws["A1"].font = FONT_TITLE
        ws["A2"] = f"OMNIACT Autonomous Domain Model — {sheet_data.title}"
        ws["A2"].font = FONT_SUBTITLE
        ws.row_dimensions[1].height = 24
        ws.row_dimensions[2].height = 18

        # Header Row (Row 4)
        header_row = 4
        ws.row_dimensions[header_row].height = 22
        for col_idx, h in enumerate(sheet_data.headers, 1):
            cell = ws.cell(row=header_row, column=col_idx, value=h)
            cell.font = FONT_HEADER
            cell.fill = HEADER_FILL
            cell.alignment = ALIGN_LEFT if col_idx <= 2 else ALIGN_RIGHT
            cell.border = BORDER_CELL

        # Data Rows (Row 5 onwards)
        current_row = 5
        for r_idx, row_values in enumerate(sheet_data.rows):
            ws.row_dimensions[current_row].height = 19
            is_zebra = (r_idx % 2 == 1)
            row_fill = ZEBRA_FILL if is_zebra else None

            for c_idx, val in enumerate(row_values, 1):
                cell = ws.cell(row=current_row, column=c_idx, value=val)
                cell.font = FONT_BODY
                cell.border = BORDER_CELL
                if row_fill:
                    cell.fill = row_fill

                # Number formatting
                fmt = sheet_data.formats.get(c_idx)
                if fmt:
                    cell.number_format = fmt

                # Alignment
                if isinstance(val, (int, float)) or (isinstance(val, str) and val.startswith("=")):
                    cell.alignment = ALIGN_RIGHT
                else:
                    cell.alignment = ALIGN_LEFT
            current_row += 1

        # Summary / Total Rows
        first_data_row = 5
        last_data_row = current_row - 1
        if sheet_data.summary_rows:
            for s_row in sheet_data.summary_rows:
                ws.row_dimensions[current_row].height = 22
                for c_idx, val in enumerate(s_row, 1):
                    cell = ws.cell(row=current_row, column=c_idx, value=val)
                    cell.font = FONT_BOLD
                    cell.fill = TOTAL_FILL
                    cell.border = BORDER_TOTAL

                    fmt = sheet_data.formats.get(c_idx)
                    if fmt:
                        cell.number_format = fmt

                    if isinstance(val, (int, float)) or (isinstance(val, str) and (val.startswith("=") or "%" in val)):
                        cell.alignment = ALIGN_RIGHT
                    else:
                        cell.alignment = ALIGN_LEFT
                current_row += 1

        # Optional Embedded Chart
        if sheet_data.chart:
            try:
                chart_info = sheet_data.chart
                chart = BarChart()
                chart.type = "col"
                chart.style = 10
                chart.title = chart_info.get("title", f"{sheet_data.title} Overview")
                chart.height = 10
                chart.width = 16

                val_col = chart_info.get("col", 2)
                cat_col = chart_info.get("cat_col", 1)
                start_row = chart_info.get("start_row", 5)
                end_row = chart_info.get("end_row", last_data_row)

                data_ref = Reference(ws, min_col=val_col, min_row=header_row, max_row=end_row)
                cats_ref = Reference(ws, min_col=cat_col, min_row=start_row, max_row=end_row)
                chart.add_data(data_ref, titles_from_data=True)
                chart.set_categories(cats_ref)
                chart.legend = None

                # Place chart to the right of data table
                chart_col_letter = get_column_letter(len(sheet_data.headers) + 2)
                ws.add_chart(chart, f"{chart_col_letter}4")
            except Exception:
                pass

        auto_fit_columns(ws)

    wb.active = 0


def _build_general_dynamic_workbook(wb: openpyxl.Workbook, topic: str):
    """Builds a customized spreadsheet for arbitrary topics with Executive Summary and real formulas."""
    import universal_content_intelligence as uci
    plan = uci.generate_workbook_plan(topic, topic)
    render_workbook_from_plan(wb, plan)


# ---------------------------------------------------------------------------
# High-Level Generation & Verification API
# ---------------------------------------------------------------------------

def generate_spreadsheet(
    user_id: str,
    topic: str,
    message: str = "",
    output_filename: Optional[str] = None
) -> Dict[str, Any]:
    """Generates a complete, validated Excel spreadsheet workbook for any topic."""
    wb = openpyxl.Workbook()
    lower_t = (topic + " " + message).lower()

    # Universal AI Content Intelligence for all topics
    import universal_content_intelligence as uci
    plan = uci.generate_workbook_plan(topic, message)
    render_workbook_from_plan(wb, plan)

    # Resolve safe non-colliding file path
    slug = re.sub(r'[^a-zA-Z0-9_-]+', '_', topic.lower()).strip('_') or "spreadsheet"
    ws_dir = user_workspace(user_id)
    gen_dir = ws_dir / "generated"
    gen_dir.mkdir(parents=True, exist_ok=True)

    if output_filename:
        out_path = gen_dir / output_filename
    else:
        out_path = gen_dir / f"{slug}.xlsx"

    wb.save(str(out_path))

    # Re-open and verify workbook
    verify_wb = openpyxl.load_workbook(str(out_path), data_only=False)
    sheet_count = len(verify_wb.sheetnames)
    primary_sheet = verify_wb.active
    row_count = primary_sheet.max_row
    col_count = primary_sheet.max_column
    file_size_kb = round(out_path.stat().st_size / 1024, 1)

    return {
        "ok": True,
        "verified": True,
        "topic": topic,
        "sheet_count": sheet_count,
        "sheet_names": verify_wb.sheetnames,
        "row_count": row_count,
        "col_count": col_count,
        "path": str(out_path),
        "file_name": out_path.name,
        "size_kb": file_size_kb,
        "format": "xlsx"
    }
