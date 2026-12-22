from celery import shared_task
from datetime import date, timedelta


@shared_task
def send_absent_sms_task(attendance_id):
    from .models import Attendance
    from .utils import notify_absent_student
    try:
        att = Attendance.objects.get(id=attendance_id)
        if att.status == 'absent':
            result = notify_absent_student(att)
            return f"Absent SMS sent for {att.student.full_name}: {result}"
    except Attendance.DoesNotExist:
        return "Attendance not found"
    return "Not absent — skipped"


@shared_task
def send_fee_reminders_task():
    from .models import Student, FeePayment, FeeReminderLog
    from .utils import send_fee_reminder
    today = date.today()
    current_month = today.strftime('%Y-%m')
    paid_ids = FeePayment.objects.filter(
        paid_date__year=today.year, paid_date__month=today.month
    ).values_list('student_id', flat=True)
    pending_students = Student.objects.filter(status='active').exclude(id__in=paid_ids)
    sent_count = 0
    for student in pending_students:
        if FeeReminderLog.objects.filter(student=student, month=current_month,
                                         sent_at__date=today).exists():
            continue
        result = send_fee_reminder(student, current_month, 1500)
        if result.get('success'):
            sent_count += 1
    return f"Fee reminders: {sent_count} sent"


@shared_task
def send_holiday_reminder_task():
    from .models import Holiday, Student
    from .utils import send_sms
    tomorrow = date.today() + timedelta(days=1)
    holidays = Holiday.objects.filter(date=tomorrow, is_active=True)
    for h in holidays:
        for student in Student.objects.filter(status='active'):
            if student.parent_mobile:
                sms = (f"Dear Parent, tomorrow ({tomorrow.strftime('%d-%m-%Y')}) "
                       f"is a holiday: {h.name}. School will remain closed. - School")
                send_sms(student.parent_mobile, sms)
    return f"Holiday reminders sent for {holidays.count()} holidays"


@shared_task
def send_monthly_attendance_emails_task():
    from .models import Student
    from .utils import send_monthly_attendance_email
    today = date.today()
    if today.month == 1:
        prev_month = f"{today.year - 1}-12"
    else:
        prev_month = f"{today.year}-{today.month - 1:02d}"
    students = Student.objects.filter(status='active')
    sent_count = 0
    for student in students:
        result = send_monthly_attendance_email(student, prev_month)
        if result.get('success'):
            sent_count += 1
    return f"Monthly attendance emails: {sent_count} sent"
