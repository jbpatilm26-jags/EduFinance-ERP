from datetime import datetime
from html import escape
from io import BytesIO
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    ParagraphStyle,
    getSampleStyleSheet,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.services.receipts.models import Receipt


def format_datetime(value: datetime) -> str:
    return value.astimezone(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y, %I:%M %p IST")


def generate_receipt_pdf(
    receipt: Receipt,
) -> bytes:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"Receipt {receipt.receipt_number}",
        author="EduFinance ERP",
    )

    styles = getSampleStyleSheet()

    teal = colors.HexColor("#0F766E")

    slate = colors.HexColor("#334155")

    light = colors.HexColor("#F1F5F9")

    heading_style = ParagraphStyle(
        "ReceiptHeading",
        parent=styles["Title"],
        fontSize=24,
        leading=29,
        textColor=teal,
        alignment=TA_CENTER,
    )

    subtitle_style = ParagraphStyle(
        "ReceiptSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        leading=16,
        alignment=TA_CENTER,
        textColor=slate,
    )

    body_style = ParagraphStyle(
        "ReceiptBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=15,
        textColor=slate,
        splitLongWords=True,
    )

    amount_style = ParagraphStyle(
        "ReceiptAmount",
        parent=styles["Title"],
        fontSize=22,
        leading=28,
        alignment=TA_CENTER,
        textColor=teal,
    )

    def safe_paragraph(value):
        return Paragraph(
            escape(str(value)),
            body_style,
        )

    story = [
        Paragraph(
            "EduFinance ERP",
            heading_style,
        ),
        Paragraph(
            "Fee and Financial Management System",
            subtitle_style,
        ),
        Spacer(1, 8 * mm),
        Paragraph(
            "FEE PAYMENT RECEIPT",
            subtitle_style,
        ),
        Spacer(1, 6 * mm),
    ]

    receipt_info = [
        [
            "Receipt Number",
            receipt.receipt_number,
        ],
        [
            "Issued On",
            format_datetime(receipt.issued_at),
        ],
        [
            "Transaction Reference",
            receipt.transaction_reference,
        ],
        [
            "Payment Date",
            format_datetime(receipt.payment_date),
        ],
        [
            "Payment Method",
            receipt.payment_method.replace("_", " ").upper(),
        ],
        [
            "Payment Status",
            "SUCCESSFUL",
        ],
    ]

    student_info = [
        [
            "Student ID",
            receipt.student_id,
        ],
        [
            "Student Name",
            receipt.student_name,
        ],
        [
            "Student Email",
            receipt.student_email,
        ],
        [
            "Program",
            receipt.program,
        ],
        [
            "Academic Year",
            receipt.academic_year,
        ],
        [
            "Semester",
            receipt.semester,
        ],
        [
            "Fee Structure",
            receipt.fee_structure_name,
        ],
    ]

    def create_table(rows):
        data = [
            [
                safe_paragraph(label),
                safe_paragraph(value),
            ]
            for label, value in rows
        ]

        table = Table(
            data,
            colWidths=[
                55 * mm,
                115 * mm,
            ],
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (0, -1),
                        light,
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        9,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        9,
                    ),
                    (
                        "LINEBELOW",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.HexColor("#E2E8F0"),
                    ),
                ]
            )
        )

        return table

    story.append(
        Paragraph(
            "Transaction Information",
            styles["Heading2"],
        )
    )

    story.append(create_table(receipt_info))

    story.append(Spacer(1, 5 * mm))

    story.append(
        Paragraph(
            "Student and Fee Information",
            styles["Heading2"],
        )
    )

    story.append(create_table(student_info))

    story.append(Spacer(1, 7 * mm))

    story.append(
        Paragraph(
            "Amount Paid",
            subtitle_style,
        )
    )

    story.append(
        Paragraph(
            f"INR {receipt.amount:,.2f}",
            amount_style,
        )
    )

    story.append(Spacer(1, 7 * mm))

    story.append(
        Paragraph(
            "This is a computer-generated demonstration "
            "receipt for a simulated payment. "
            "No real money was transferred.",
            subtitle_style,
        )
    )

    document.build(story)

    pdf_content = buffer.getvalue()

    buffer.close()

    return pdf_content
