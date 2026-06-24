import io
import csv
from datetime import datetime
from decimal import Decimal
from django.http import HttpResponse
from django.db.models import Sum, Q
from django.utils import timezone

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
)
from reportlab.lib.units import mm


class ReportGenerator:
    @staticmethod
    def export_transactions_csv(queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="transactions_{datetime.now():%Y%m%d}.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Transaction ID', 'Type', 'Amount', 'Source Account',
            'Destination Account', 'Status', 'Description',
            'Processed By', 'Date'
        ])

        for t in queryset:
            writer.writerow([
                t.transaction_id,
                t.get_transaction_type_display(),
                t.amount,
                t.source_account.account_number if t.source_account else 'N/A',
                t.destination_account.account_number if t.destination_account else 'N/A',
                t.get_status_display(),
                t.description,
                t.processed_by.get_full_name() if t.processed_by else 'System',
                t.created_at.strftime('%Y-%m-%d %H:%M'),
            ])

        return response

    @staticmethod
    def export_customers_csv(queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="customers_{datetime.now():%Y%m%d}.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Full Name', 'CIN', 'Date of Birth', 'Gender', 'Phone',
            'Email', 'Profession', 'Address', 'Registration Date', 'Status'
        ])

        for c in queryset:
            writer.writerow([
                c.full_name, c.cin, c.date_of_birth, c.get_gender_display(),
                c.phone, c.email, c.profession, c.address,
                c.registration_date.strftime('%Y-%m-%d'),
                'Active' if c.is_active else 'Inactive'
            ])

        return response

    @staticmethod
    def export_transactions_excel(queryset):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Transactions'

        header_font = Font(bold=True, color='FFFFFF', size=12)
        header_fill = PatternFill(start_color='1B3A5C', end_color='1B3A5C', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        headers = ['ID', 'Type', 'Amount', 'Source', 'Destination', 'Status', 'Date']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = thin_border

        for row, t in enumerate(queryset, 2):
            values = [
                t.transaction_id,
                t.get_transaction_type_display(),
                float(t.amount),
                t.source_account.account_number if t.source_account else 'N/A',
                t.destination_account.account_number if t.destination_account else 'N/A',
                t.get_status_display(),
                t.created_at.strftime('%Y-%m-%d %H:%M'),
            ]
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row, column=col, value=val)
                cell.border = thin_border
                if col == 3:
                    cell.number_format = '#,##0.00'

        for col in range(1, 8):
            ws.column_dimensions[get_column_letter(col)].width = 25

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="transactions_{datetime.now():%Y%m%d}.xlsx"'
        wb.save(response)
        return response

    @staticmethod
    def export_statement_pdf(account, transactions, date_from, date_to):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=20*mm, leftMargin=20*mm,
            topMargin=20*mm, bottomMargin=20*mm
        )

        styles = getSampleStyleSheet()
        elements = []

        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=20,
            spaceAfter=6,
            textColor=colors.HexColor('#1B3A5C'),
        )
        elements.append(Paragraph('AGENCE BANCAIRE', title_style))
        elements.append(Paragraph('Account Statement', styles['Heading2']))
        elements.append(Spacer(1, 10*mm))

        # Account Info
        info_style = ParagraphStyle('Info', parent=styles['Normal'], fontSize=10)
        elements.append(Paragraph(f'Account: {account.account_number}', info_style))
        elements.append(Paragraph(f'IBAN: {account.iban}', info_style))
        elements.append(Paragraph(f'Customer: {account.customer.full_name}', info_style))
        elements.append(Paragraph(f'Period: {date_from} to {date_to}', info_style))
        elements.append(Paragraph(f'Balance: {account.formatted_balance}', info_style))
        elements.append(Spacer(1, 5*mm))

        # Transactions Table
        data = [['Date', 'Description', 'Type', 'Amount', 'Balance']]
        running_balance = account.balance
        for t in transactions:
            data.append([
                t.created_at.strftime('%Y-%m-%d'),
                t.description[:40],
                t.get_transaction_type_display(),
                f'{t.amount:,.2f}',
                f'{running_balance:,.2f}',
            ])
            if t.source_account == account:
                running_balance += t.amount
            else:
                running_balance -= t.amount

        table = Table(data, colWidths=[60, 120, 60, 60, 60])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1B3A5C')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (3, 0), (4, -1), 'RIGHT'),
        ]))
        elements.append(table)

        doc.build(elements)
        buffer.seek(0)
        return buffer
