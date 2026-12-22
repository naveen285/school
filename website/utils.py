from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A5, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                Paragraph, Spacer, Image as RLImage)
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.conf import settings
from django.core.mail import send_mail, EmailMessage
from django.utils import timezone
from PIL import Image as PILImage
import requests
import qrcode
import razorpay
import random
import string
from django.contrib.auth import get_user_model

User = get_user_model()


def generate_fee_receipt(payment):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A5, topMargin=10*mm, bottomMargin=10*mm)
    styles = getSampleStyleSheet()
    story = []
    title = ParagraphStyle('title', parent=styles['Title'], fontSize=16, textColor=colors.HexColor('#1e3a8a'))
    story.append(Paragraph("FEE RECEIPT", title))
    story.append(Spacer(1, 6*mm))
    data = [
        ['Receipt No:', payment.receipt_number],
        ['Student:', payment.student.full_name],
        ['Student ID:', payment.student.student_id],
        ['Class:', str(payment.student.class_room or '-')],
        ['Fee Type:', payment.fee_type],
        ['Payment Date:', str(payment.paid_date)],
        ['Payment Mode:', payment.payment_mode],
        ['Amount:', f'₹ {payment.amount}'],
        ['Late Fee:', f'₹ {payment.late_fee}'],
        ['Discount:', f'₹ {payment.discount}'],
        ['TOTAL:', f'₹ {payment.amount + payment.late_fee - payment.discount}'],
    ]
    table = Table(data, colWidths=[40*mm, 60*mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e0e7ff')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_report_card(student, exam):
    from .models import Mark
    marks = Mark.objects.filter(student=student, exam=exam)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    story = []
    title = ParagraphStyle('title', parent=styles['Title'], fontSize=18, textColor=colors.HexColor('#1e3a8a'))
    story.append(Paragraph("REPORT CARD", title))
    story.append(Spacer(1, 5*mm))
    info = [
        ['Student Name:', student.full_name], ['Student ID:', student.student_id],
        ['Class:', str(student.class_room or '-')], ['Section:', str(student.section or '-')],
        ['Roll No:', student.roll_number or '-'], ['Exam:', exam.name],
        ['Father:', student.father_name],
    ]
    info_table = Table(info, colWidths=[40*mm, 80*mm])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 6*mm))
    data = [['Subject', 'Max Marks', 'Obtained', 'Grade']]
    total_max, total_obt = 0, 0
    for m in marks:
        data.append([m.subject, m.max_marks, m.obtained_marks, m.grade])
        total_max += m.max_marks
        total_obt += m.obtained_marks
    pct = (total_obt / total_max * 100) if total_max else 0
    data.append(['TOTAL', total_max, total_obt, f'{pct:.1f}%'])
    marks_table = Table(data, colWidths=[60*mm, 30*mm, 30*mm, 30*mm])
    marks_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e0e7ff')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(marks_table)
    story.append(Spacer(1, 8*mm))
    result = 'PASS' if pct >= 33 else 'FAIL'
    story.append(Paragraph(f"<b>Result: {result}</b>", styles['Normal']))
    story.append(Paragraph(f"<b>Percentage: {pct:.2f}%</b>", styles['Normal']))
    doc.build(story)
    buffer.seek(0)
    return buffer


def export_students_excel(students):
    wb = Workbook()
    ws = wb.active
    ws.title = "Students"
    headers = ['Student ID', 'Name', 'Class', 'Section', 'Roll No',
               'DOB', 'Gender', 'Father', 'Mother', 'Parent Mobile', 'Status']
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(start_color='1e3a8a', end_color='1e3a8a', fill_type='solid')
        cell.alignment = Alignment(horizontal='center')
    for s in students:
        ws.append([s.student_id, s.full_name, str(s.class_room or '-'),
                   str(s.section or '-'), s.roll_number, str(s.dob), s.gender,
                   s.father_name, s.mother_name, s.parent_mobile, s.status])
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


def generate_attendance_report(student, records):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph(f"Attendance Report — {student.full_name}", styles['Title']))
    story.append(Spacer(1, 4*mm))
    present = sum(1 for r in records if r.status == 'present')
    absent = sum(1 for r in records if r.status == 'absent')
    leave = sum(1 for r in records if r.status == 'leave')
    total = len(records)
    pct = (present / total * 100) if total else 0
    summary = [['Total Days:', total], ['Present:', present], ['Absent:', absent],
               ['Leave:', leave], ['Attendance %:', f'{pct:.2f}%']]
    summary_table = Table(summary, colWidths=[50*mm, 50*mm])
    summary_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 6*mm))
    data = [['Date', 'Status']]
    for r in records:
        data.append([str(r.date), r.status.title()])
    t = Table(data, colWidths=[50*mm, 50*mm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_id_card(student, school_info):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=(86*mm, 54*mm),
                            topMargin=3*mm, bottomMargin=3*mm,
                            leftMargin=4*mm, rightMargin=4*mm)
    styles = getSampleStyleSheet()
    story = []
    header_style = ParagraphStyle('header', parent=styles['Normal'],
                                  fontSize=8, textColor=colors.white, alignment=1)
    school_name = school_info.name if school_info else "School Name"
    header_data = [[Paragraph(f"<b>{school_name}</b>", header_style)]]
    header_table = Table(header_data, colWidths=[78*mm])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#1e3a8a')),
        ('PADDING', (0, 0), (-1, -1), 4),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 2*mm))
    photo_path = student.photo.path if student.photo else None
    if photo_path:
        try:
            img = PILImage.open(photo_path)
            img.thumbnail((18*mm, 22*mm))
            img_buffer = BytesIO()
            img.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            photo = RLImage(img_buffer, width=18*mm, height=22*mm)
        except Exception:
            photo = Paragraph("[Photo]", styles['Normal'])
    else:
        photo = Paragraph("[No Photo]", styles['Normal'])
    qr_data = f"STUDENT:{student.student_id}|NAME:{student.full_name}|CLASS:{student.class_room}"
    qr_img = qrcode.make(qr_data)
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    qr = RLImage(qr_buffer, width=16*mm, height=16*mm)
    info_style = ParagraphStyle('info', parent=styles['Normal'], fontSize=7, leading=9)
    info_text = f"""<b>ID:</b> {student.student_id}<br/><b>Name:</b> {student.full_name}<br/>
    <b>Class:</b> {student.class_room or '-'} {student.section or ''}<br/>
    <b>DOB:</b> {student.dob}<br/><b>Father:</b> {student.father_name}<br/>
    <b>Mobile:</b> {student.parent_mobile}"""
    info = Paragraph(info_text, info_style)
    layout_data = [[photo, info, qr]]
    layout_table = Table(layout_data, colWidths=[20*mm, 38*mm, 20*mm])
    layout_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
        ('PADDING', (0, 0), (-1, -1), 2),
    ]))
    story.append(layout_table)
    story.append(Spacer(1, 1*mm))
    footer_style = ParagraphStyle('footer', parent=styles['Normal'],
                                  fontSize=6, textColor=colors.grey, alignment=1)
    story.append(Paragraph(f"Valid for Academic Year | {school_info.phone if school_info else ''}", footer_style))
    doc.build(story)
    buffer.seek(0)
    return buffer


# ==================== SMS / EMAIL / WHATSAPP ====================

def send_sms(phone, message):
    from .models import NotificationLog
    if not settings.SMS_ENABLED:
        NotificationLog.objects.create(
            recipient_name='SMS Test', recipient_phone=phone,
            notification_type='sms', message=message, status='sent'
        )
        return {'success': True, 'message': 'SMS disabled — logged only'}
    try:
        url = "https://www.fast2sms.com/dev/bulkV2"
        headers = {"authorization": settings.SMS_API_KEY, "Content-Type": "application/json"}
        payload = {"route": "q", "message": message[:1000],
                   "numbers": phone.replace('+91', '').replace(' ', '')}
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        data = response.json()
        status = 'sent' if data.get('return') else 'failed'
        NotificationLog.objects.create(
            recipient_name='SMS Recipient', recipient_phone=phone,
            notification_type='sms', message=message, status=status,
            error_message='' if status == 'sent' else str(data)
        )
        return {'success': status == 'sent', 'data': data}
    except Exception as e:
        NotificationLog.objects.create(
            recipient_name='SMS Recipient', recipient_phone=phone,
            notification_type='sms', message=message, status='failed', error_message=str(e)
        )
        return {'success': False, 'error': str(e)}


def send_email_notification(to_email, subject, message, recipient_name=''):
    from .models import NotificationLog
    try:
        send_mail(subject=subject, message=message,
                  from_email=settings.DEFAULT_FROM_EMAIL,
                  recipient_list=[to_email], fail_silently=False)
        NotificationLog.objects.create(
            recipient_name=recipient_name or to_email, recipient_email=to_email,
            notification_type='email', subject=subject, message=message, status='sent'
        )
        return {'success': True}
    except Exception as e:
        NotificationLog.objects.create(
            recipient_name=recipient_name or to_email, recipient_email=to_email,
            notification_type='email', subject=subject, message=message,
            status='failed', error_message=str(e)
        )
        return {'success': False, 'error': str(e)}


def send_whatsapp_message(phone, template_name, language_code='en_US',
                          body_params=None, header_image_url=None):
    from .models import NotificationLog
    if not settings.WHATSAPP_ENABLED:
        NotificationLog.objects.create(
            recipient_name='WhatsApp Test', recipient_phone=phone,
            notification_type='sms',
            message=f"[WA] Template: {template_name} | Params: {body_params}", status='sent'
        )
        return {'success': True, 'message': 'WhatsApp disabled — logged only'}
    try:
        clean_phone = phone.replace('+', '').replace(' ', '').replace('-', '')
        if len(clean_phone) == 10:
            clean_phone = '91' + clean_phone
        url = (f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/"
               f"{settings.WHATSAPP_PHONE_NUMBER_ID}/messages")
        headers = {"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
                   "Content-Type": "application/json"}
        payload = {"messaging_product": "whatsapp", "to": clean_phone,
                   "type": "template", "template": {"name": template_name,
                                                    "language": {"code": language_code}}}
        if body_params:
            payload["template"]["components"] = [{
                "type": "body",
                "parameters": [{"type": "text", "text": str(p)} for p in body_params]
            }]
        if header_image_url:
            if "components" not in payload["template"]:
                payload["template"]["components"] = []
            payload["template"]["components"].insert(0, {
                "type": "header",
                "parameters": [{"type": "image", "image": {"link": header_image_url}}]
            })
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        data = response.json()
        success = response.status_code == 200 and 'messages' in data
        NotificationLog.objects.create(
            recipient_name='WhatsApp Recipient', recipient_phone=clean_phone,
            notification_type='sms', message=f"[WA] {template_name} — {body_params}",
            status='sent' if success else 'failed',
            error_message='' if success else str(data)
        )
        return {'success': success, 'data': data}
    except Exception as e:
        NotificationLog.objects.create(
            recipient_name='WhatsApp Recipient', recipient_phone=phone,
            notification_type='sms', message=f"[WA] {template_name} — FAILED",
            status='failed', error_message=str(e)
        )
        return {'success': False, 'error': str(e)}


def send_whatsapp_text(phone, text):
    import requests
    if not settings.WHATSAPP_ENABLED:
        return {'success': True, 'message': 'Disabled'}
    clean_phone = phone.replace('+', '').replace(' ', '')
    if len(clean_phone) == 10:
        clean_phone = '91' + clean_phone
    url = (f"https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/"
           f"{settings.WHATSAPP_PHONE_NUMBER_ID}/messages")
    headers = {"Authorization": f"Bearer {settings.WHATSAPP_ACCESS_TOKEN}",
               "Content-Type": "application/json"}
    payload = {"messaging_product": "whatsapp", "to": clean_phone,
               "type": "text", "text": {"body": text}}
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        return {'success': response.status_code == 200, 'data': response.json()}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def notify_fee_payment(payment):
    student = payment.student
    sms_text = (f"Dear Parent, Fee payment of Rs.{payment.amount} received for "
                f"{student.full_name} (ID: {student.student_id}). "
                f"Receipt: {payment.receipt_number}. Thank you!")
    if student.parent_mobile:
        send_sms(student.parent_mobile, sms_text)


def notify_absent_student(attendance):
    student = attendance.student
    if not student.parent_mobile:
        return {'success': False, 'error': 'No parent mobile'}
    date_str = attendance.date.strftime('%d-%m-%Y')
    sms_text = (f"Dear Parent, your child {student.full_name} (Class {student.class_room}) "
                f"was marked ABSENT on {date_str}. "
                f"Please contact school if this is an error.")
    result = send_sms(student.parent_mobile, sms_text)
    if settings.WHATSAPP_ENABLED:
        send_whatsapp_message(student.parent_mobile, 'attendance_absent',
                              body_params=[student.full_name, date_str])
    return result


def send_fee_reminder(student, month, amount_due):
    from .models import FeeReminderLog
    sms_text = (f"Dear Parent, fee of Rs.{amount_due} for {student.full_name} "
                f"(Class {student.class_room}) for {month} is due soon. "
                f"Please pay before due date to avoid late fee. - School")
    result = send_sms(student.parent_mobile, sms_text)
    FeeReminderLog.objects.create(
        student=student, month=month, amount_due=amount_due, sent_via='sms',
        status='sent' if result.get('success') else 'failed',
        error_message='' if result.get('success') else str(result)
    )
    return result


def send_monthly_attendance_email(student, month):
    from .models import Attendance
    year, m = month.split('-')
    records = Attendance.objects.filter(student=student, date__year=year,
                                        date__month=m).order_by('date')
    if not records.exists():
        return {'success': False, 'error': 'No attendance records'}
    pdf_buffer = generate_attendance_report(student, records)
    total = records.count()
    present = records.filter(status='present').count()
    absent = records.filter(status='absent').count()
    pct = (present / total * 100) if total else 0
    parent_email = getattr(student, 'parent_email', None)
    if not parent_email:
        return {'success': False, 'error': 'No parent email configured'}
    subject = f"Monthly Attendance Report — {student.full_name} ({month})"
    body = f"""Dear Parent,

Please find attached the monthly attendance report for your child.

Student: {student.full_name}
Student ID: {student.student_id}
Class: {student.class_room or '-'}
Month: {month}

Summary:
- Total Days: {total}
- Present: {present}
- Absent: {absent}
- Attendance Percentage: {pct:.2f}%

Regards,
School Administration
"""
    try:
        email = EmailMessage(subject=subject, body=body,
                             from_email=settings.DEFAULT_FROM_EMAIL, to=[parent_email])
        email.attach(f'attendance_{student.student_id}_{month}.pdf',
                     pdf_buffer.getvalue(), 'application/pdf')
        email.send(fail_silently=False)
        return {'success': True, 'message': f'Email sent to {parent_email}'}
    except Exception as e:
        return {'success': False, 'error': str(e)}


# ==================== RAZORPAY ====================

def get_razorpay_client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def create_razorpay_order(student, amount, fee_type='tuition'):
    client = get_razorpay_client()
    amount_paise = int(float(amount) * 100)
    order_data = {
        'amount': amount_paise,
        'currency': settings.RAZORPAY_CURRENCY,
        'receipt': f'fee_{student.student_id}_{fee_type}',
        'notes': {'student_id': str(student.id), 'student_name': student.full_name,
                  'fee_type': fee_type}
    }
    return client.order.create(order_data)


def verify_razorpay_payment(razorpay_order_id, razorpay_payment_id, razorpay_signature):
    client = get_razorpay_client()
    params_dict = {
        'razorpay_order_id': razorpay_order_id,
        'razorpay_payment_id': razorpay_payment_id,
        'razorpay_signature': razorpay_signature,
    }
    try:
        client.utility.verify_payment_signature(params_dict)
        return True
    except razorpay.errors.SignatureVerificationError:
        return False


# ==================== PARENT ACCOUNT CREDENTIALS ====================

def generate_username(student):
    """
    Generate unique username from student info.
    Format: firstname + last4 of student_id
    Example: rahul1234
    """
    first_name = student.full_name.split()[0].lower()
    # Remove special characters
    first_name = ''.join(c for c in first_name if c.isalnum())
    # Last 4 digits of student_id
    id_part = ''.join(c for c in student.student_id if c.isdigit())[-4:] or '0000'
    base_username = f"{first_name}{id_part}"

    # Ensure uniqueness
    username = base_username
    counter = 1
    while User.objects.filter(username=username).exists():
        username = f"{base_username}{counter}"
        counter += 1

    return username


def generate_password(length=8):
    """Generate random password (easy to read — no confusing chars)"""
    # Avoid 0, O, l, 1, I
    chars = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789'
    return ''.join(random.choice(chars) for _ in range(length))


def create_parent_account(student, send_notification=False):
    """
    Create a parent user account for a student.
    Returns (cred, password) tuple.
    """
    from .models import ParentCredential

    # Check if already exists
    if hasattr(student, 'parent_credential'):
        cred = student.parent_credential
        return cred, cred.password_plain

    # Generate credentials
    username = generate_username(student)
    password = generate_password(8)

    # Create User
    user = User.objects.create_user(
        username=username,
        password=password,
        role='parent',
        phone=student.parent_mobile,
        email=student.parent_email or '',
        first_name=student.father_name or student.full_name
    )

    # Link to student
    student.parent_user = user
    student.save()

    # Store credential record
    cred = ParentCredential.objects.create(
        student=student,
        username=username,
        password_plain=password
    )

    # Send notification (optional)
    if send_notification and student.parent_mobile:
        try:
            sms_text = (
                f"Dear Parent, your child {student.full_name} (ID: {student.student_id}) "
                f"has been enrolled. Login to parent portal:\n"
                f"URL: {settings.SITE_URL if hasattr(settings, 'SITE_URL') else 'http://127.0.0.1:8000/login/'}\n"
                f"Username: {username}\nPassword: {password}\n"
                f"Please change password after first login."
            )
            send_sms(student.parent_mobile, sms_text)
            cred.is_sent = True
            cred.sent_at = timezone.now()
            cred.save()
        except Exception as e:
            print(f"SMS failed for {student.full_name}: {e}")

    return cred, password


def bulk_create_parent_accounts(students, send_notification=False):
    """
    Bulk create parent accounts for multiple students.
    Returns list of created credentials.
    """
    results = []
    for student in students:
        try:
            cred, password = create_parent_account(student, send_notification)
            results.append({
                'student': student,
                'username': cred.username,
                'password': password,
                'success': True
            })
        except Exception as e:
            results.append({
                'student': student,
                'error': str(e),
                'success': False
            })
    return results


def export_credentials_excel(credentials):
    """
    Export credentials to Excel file.
    credentials: list of ParentCredential objects
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Parent Credentials"

    headers = ['Student ID', 'Student Name', 'Class', 'Parent Name',
               'Parent Mobile', 'Parent Email', 'Username', 'Password', 'Sent?']
    ws.append(headers)

    # Style header
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill(start_color='1e3a8a', end_color='1e3a8a', fill_type='solid')
        cell.alignment = Alignment(horizontal='center')

    for cred in credentials:
        student = cred.student
        ws.append([
            student.student_id,
            student.full_name,
            str(student.class_room or '-'),
            student.father_name,
            student.parent_mobile,
            student.parent_email or '-',
            cred.username,
            cred.password_plain,
            'Yes' if cred.is_sent else 'No'
        ])

    # Auto-width
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 30)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer