from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm, cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas as pdf_canvas
from io import BytesIO
import datetime
from models.attendance_model import AttendanceModel
from models.staff_model import StaffModel


# ── Colour Palette ───────────────────────────────────────────────────────────
PRIMARY   = colors.HexColor('#2563EB')
DARK      = colors.HexColor('#0F172A')
SURFACE   = colors.HexColor('#F8FAFC')
BORDER    = colors.HexColor('#E2E8F0')
SUCCESS   = colors.HexColor('#10B981')
WARNING   = colors.HexColor('#F59E0B')
TEXT_MUTED = colors.HexColor('#64748B')
WHITE     = colors.white


def _page_header_footer(canvas_obj, doc):
    """Draw fixed header + footer on every page."""
    W, H = A4
    canvas_obj.saveState()

    # ── Blue header bar ──────────────────────────────────────────────
    canvas_obj.setFillColor(PRIMARY)
    canvas_obj.rect(0, H - 28*mm, W, 28*mm, fill=1, stroke=0)

    canvas_obj.setFillColor(WHITE)
    canvas_obj.setFont('Helvetica-Bold', 16)
    canvas_obj.drawString(20*mm, H - 16*mm, 'FACE ATTENDANCE SYSTEM')
    canvas_obj.setFont('Helvetica', 9)
    canvas_obj.drawString(20*mm, H - 23*mm, 'AI-Powered Smart Attendance Monitoring System')

    # Generation timestamp
    canvas_obj.setFont('Helvetica', 8)
    ts = datetime.datetime.now().strftime('%d %b %Y  %H:%M')
    canvas_obj.drawRightString(W - 20*mm, H - 18*mm, f'Generated: {ts}')
    canvas_obj.drawRightString(W - 20*mm, H - 24*mm, f'Page {doc.page}')

    # ── Footer bar ───────────────────────────────────────────────────
    canvas_obj.setFillColor(SURFACE)
    canvas_obj.rect(0, 0, W, 14*mm, fill=1, stroke=0)
    canvas_obj.setFillColor(BORDER)
    canvas_obj.rect(0, 14*mm, W, 0.4*mm, fill=1, stroke=0)

    canvas_obj.setFillColor(TEXT_MUTED)
    canvas_obj.setFont('Helvetica', 7.5)
    canvas_obj.drawString(20*mm, 5*mm, '© 2026 Face Attendance System  ·  Confidential Attendance Report  ·  Do not distribute')

    canvas_obj.restoreState()


def _build_styles():
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('ReportTitle',
        parent=styles['Title'], fontName='Helvetica-Bold',
        fontSize=16, textColor=DARK, spaceAfter=4, alignment=TA_LEFT)
    sub_style = ParagraphStyle('ReportSub',
        parent=styles['Normal'], fontName='Helvetica',
        fontSize=10, textColor=TEXT_MUTED, spaceAfter=0, alignment=TA_LEFT)
    return title_style, sub_style


def _status_color(status):
    return SUCCESS if status == 'Present' else WARNING


def _build_table(records):
    """Build the attendance table with styled header + zebra rows."""
    COLS = ['Date', 'Time', 'Employee Name', 'Employee ID', 'Status', 'Late By', 'Conf %']
    col_widths = [25*mm, 22*mm, 52*mm, 30*mm, 22*mm, 22*mm, 18*mm]

    table_data = [COLS]
    for r in records:
        conf = f"{float(r.get('confidence', 0))*100:.1f}%" if r.get('confidence') else '—'
        table_data.append([
            r.get('date', '—'),
            r.get('time', '—'),
            r.get('name', '—'),
            r.get('employee_code', '—'),
            r.get('status', '—'),
            r.get('late_duration') or '—',
            conf,
        ])

    table = Table(table_data, colWidths=col_widths, repeatRows=1)
    style = TableStyle([
        # Header row
        ('BACKGROUND',    (0, 0), (-1, 0), PRIMARY),
        ('TEXTCOLOR',     (0, 0), (-1, 0), WHITE),
        ('FONTNAME',      (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',      (0, 0), (-1, 0), 8.5),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING',    (0, 0), (-1, 0), 8),
        ('ALIGN',         (0, 0), (-1, 0), 'CENTER'),

        # Body rows
        ('FONTNAME',      (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE',      (0, 1), (-1, -1), 8),
        ('TOPPADDING',    (0, 1), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ('ALIGN',         (0, 1), (-1, -1), 'CENTER'),
        ('ALIGN',         (2, 1), (2, -1), 'LEFT'),  # Name left-aligned

        # Zebra striping
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, SURFACE]),

        # Grid
        ('GRID',          (0, 0), (-1, -1), 0.4, BORDER),
        ('LINEBELOW',     (0, 0), (-1, 0),  1.2, PRIMARY),

        # Rounded corners effect via box
        ('BOX',           (0, 0), (-1, -1), 0.8, BORDER),
    ])

    # Colour the status column per row
    for i, r in enumerate(records, start=1):
        c = _status_color(r.get('status', ''))
        style.add('TEXTCOLOR', (4, i), (4, i), c)
        style.add('FONTNAME',  (4, i), (4, i), 'Helvetica-Bold')

    table.setStyle(style)
    return table


async def generate_daily_pdf(date_str):
    """
    Generate a daily attendance PDF for date_str (YYYY-MM-DD).
    Returns a BytesIO buffer.
    """
    records = await AttendanceModel.get_all_attendance(date_str)
    buffer  = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=36*mm, bottomMargin=22*mm,
        leftMargin=20*mm, rightMargin=20*mm,
        onPage=_page_header_footer
    )

    title_style, sub_style = _build_styles()
    try:
        d = datetime.datetime.strptime(date_str, '%Y-%m-%d')
        date_display = d.strftime('%A, %d %B %Y')
    except Exception:
        date_display = date_str

    story = []
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph('Daily Attendance Report', title_style))
    story.append(Paragraph(f'Date: {date_display}   ·   Total Records: {len(records)}', sub_style))
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width='100%', thickness=1, color=BORDER))
    story.append(Spacer(1, 5*mm))

    if records:
        story.append(_build_table(records))
    else:
        no_data_style = ParagraphStyle('nd', fontName='Helvetica',
            fontSize=11, textColor=TEXT_MUTED, alignment=TA_CENTER)
        story.append(Spacer(1, 20*mm))
        story.append(Paragraph('No attendance records found for this date.', no_data_style))

    doc.build(story)
    buffer.seek(0)
    return buffer


async def generate_individual_pdf(emp_code, start_str, end_str):
    """
    Generate an individual staff report.
    Returns a BytesIO buffer.
    """
    records = await AttendanceModel.get_attendance_filtered(
        date=None, emp_id=emp_code, start=start_str, end=end_str, limit=500)
    
    # We'll fetch staff details from the first record if available, 
    # or we can add get_staff_by_code to StaffModel.
    # To be safe, I'll update StaffModel with get_staff_by_code.
    from models.staff_model import StaffModel
    staff = await StaffModel.get_staff_by_code(emp_code)
    staff = staff or {}

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=36*mm, bottomMargin=22*mm,
        leftMargin=20*mm, rightMargin=20*mm,
        onPage=_page_header_footer
    )

    title_style, sub_style = _build_styles()
    name = staff.get('name', emp_code)

    total   = len(records)
    present = sum(1 for r in records if r.get('status') == 'Present')
    late    = sum(1 for r in records if r.get('status') == 'Late')
    pct     = f"{(present/total*100):.1f}%" if total else "—"

    story = []
    story.append(Spacer(1, 4*mm))
    story.append(Paragraph('Individual Attendance Report', title_style))
    story.append(Paragraph(
        f'Employee: {name}  ·  ID: {emp_code}  ·  Period: {start_str} to {end_str}', sub_style))
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width='100%', thickness=1, color=BORDER))
    story.append(Spacer(1, 4*mm))

    summary_data = [
        ['Total Days', 'Present', 'Late', 'Attendance %'],
        [str(total), str(present), str(late), pct]
    ]
    summary_table = Table(summary_data, colWidths=[40*mm]*4)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND',    (0, 0), (-1, 0), SURFACE),
        ('TEXTCOLOR',     (0, 0), (-1, 0), TEXT_MUTED),
        ('FONTNAME',      (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',      (0, 0), (-1, 0), 8),
        ('ALIGN',         (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME',      (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('FONTSIZE',      (0, 1), (-1, 1), 14),
        ('TEXTCOLOR',     (0, 1), (-1, 1), DARK),
        ('TOPPADDING',    (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('BOX',           (0, 0), (-1, -1), 0.8, BORDER),
        ('GRID',          (0, 0), (-1, -1), 0.4, BORDER),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 6*mm))

    if records:
        story.append(_build_table(records))
    else:
        no_data_style = ParagraphStyle('nd', fontName='Helvetica',
            fontSize=11, textColor=TEXT_MUTED, alignment=TA_CENTER)
        story.append(Spacer(1, 20*mm))
        story.append(Paragraph('No records found for this employee in the selected date range.', no_data_style))

    doc.build(story)
    buffer.seek(0)
    return buffer
