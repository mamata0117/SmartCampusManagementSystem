"""
Standalone login sheet. Not part of the Django web app.

Writes Login_Details.pdf next to this script using live DB rows.
"""
import os
import sys

import django

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.contrib.auth.models import User
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from students.models import Student
from teachers.models import Teacher

OUT_PATH = os.path.join(BASE_DIR, "Login_Details.pdf")
SITE_URL = os.getenv("SITE_URL", "http://127.0.0.1:8000").rstrip("/")

HEADER = colors.HexColor("#0f172a")
ROW_ALT = colors.HexColor("#f1f5f9")
LINE = colors.HexColor("#cbd5e1")
TEXT = colors.HexColor("#0f172a")


def section_title(text):
    return Paragraph(
        text,
        ParagraphStyle(
            "Section",
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=HEADER,
            spaceBefore=10,
            spaceAfter=6,
        ),
    )


def make_table(headers, rows):
    data = [headers] + rows
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, 0), HEADER),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("TEXTCOLOR", (0, 1), (-1, -1), TEXT),
        ("ALIGN", (0, 0), (-1, 0), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.3, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
    ]))
    return table


def one_click_login_row():
    link_style = ParagraphStyle(
        "RoleLink",
        fontName="Helvetica-Bold",
        fontSize=9,
        alignment=1,
        textColor=colors.white,
    )
    roles = [
        ("Student", "student"),
        ("Teacher", "teacher"),
        ("HOD", "hod"),
        ("Supervisor", "supervisor"),
        ("SuperUser", "superuser"),
    ]
    cells = []
    for label, slug in roles:
        url = f"{SITE_URL}/login/as/{slug}/"
        cells.append(
            Paragraph(
                f'<link href="{url}"><font color="white"><u>Login as {label}</u></font></link>',
                link_style,
            )
        )
    table = Table([cells], colWidths=[145] * 5)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1d4ed8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.white),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
    ]))
    return table


def staff_rows():
    rows = []
    for teacher in Teacher.objects.exclude(teacher_id__iexact="teacher").select_related("user").order_by("role", "department", "teacher_id"):
        username = teacher.teacher_id
        password = Teacher.ROLE_LOGIN.get(teacher.role, "Teacher@123")
        rows.append([
            teacher.get_role_display(),
            teacher.teacher_id,
            f"{teacher.first_name} {teacher.last_name}",
            teacher.department,
            username,
            password,
        ])
    return rows


def student_rows():
    rows = []
    for student in Student.objects.exclude(student_id__iexact="student").select_related("user").order_by("department", "semester", "student_id"):
        if student.semester % 2:
            continue
        username = student.roll_number or student.student_id
        rows.append([
            student.student_id,
            student.roll_number or "",
            f"{student.first_name} {student.last_name}",
            student.department,
            str(student.semester),
            username,
            Student.DEFAULT_PASSWORD,
        ])
    return rows


def build():
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "DocTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=HEADER,
        spaceAfter=4,
    )
    subtitle = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )

    story = [
        Paragraph("Smart Campus Login Details", title),
        Paragraph(
            "Click a role below (one click). The login form autofills and signs you in. "
            "Students: roll number / Student@123. Teachers: Teacher ID / Teacher@123 or HOD@123. "
            "Current session is even semesters only (2, 4, 6, 8).",
            subtitle,
        ),
        section_title("One-click login"),
        one_click_login_row(),
        Spacer(1, 8),
        section_title("SuperUser and Supervisor"),
        make_table(
            ["Role", "Name", "Username", "Password"],
            [
                ["SuperUser", "System Administrator", "Admin", "Admin@123"],
                ["Supervisor", "Exam Supervisor", "Supervisor", "Supervisor@123"],
            ],
        ),
        Spacer(1, 8),
        section_title("HODs and Teachers"),
        make_table(
            ["Role", "Teacher ID", "Name", "Department", "Username", "Password"],
            staff_rows(),
        ),
        Spacer(1, 8),
        section_title("Students"),
        make_table(
            ["SID", "Roll Number", "Name", "Department", "Sem", "Username", "Password"],
            student_rows(),
        ),
    ]

    doc = SimpleDocTemplate(
        OUT_PATH,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title="Smart Campus Login Details",
        author="Smart Campus",
    )
    doc.build(story)
    print(OUT_PATH)


if __name__ == "__main__":
    build()
