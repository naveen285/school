from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count
from django.utils import timezone
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from functools import wraps
from datetime import date, datetime
from io import BytesIO
import json
from django.conf import settings

from .models import *
from .forms import *
from .utils import *


def role_required(*allowed):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if request.user.role not in allowed and request.user.role != 'super_admin':
                messages.error(request, "Access denied.")
                return redirect('home')
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def log_action(request, action, model_name, object_id='', description=''):
    ip = request.META.get('REMOTE_ADDR', '')
    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action, model_name=model_name,
        object_id=str(object_id), description=description, ip_address=ip
    )


# ==================== PUBLIC PAGES ====================

def home(request):
    notices = Notice.objects.filter(is_active=True)[:5]
    return render(request, 'home.html', {'notices': notices})


def about(request):
    return render(request, 'about.html')


def facilities(request):
    return render(request, 'facilities.html')


def teachers(request):
    return render(request, 'teachers.html', {'teachers': Teacher.objects.all()})


def gallery(request):
    cat = request.GET.get('cat', '')
    images = GalleryImage.objects.all()
    if cat:
        images = images.filter(category=cat)
    return render(request, 'gallery.html', {'images': images, 'selected_cat': cat})


def notices_view(request):
    return render(request, 'notices.html', {'notices': Notice.objects.filter(is_active=True)})


def contact(request):
    if request.method == 'POST':
        messages.success(request, "Message sent!")
        return redirect('contact')
    return render(request, 'contact.html')


def admissions(request):
    if request.method == 'POST':
        form = AdmissionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Application submitted!")
            return redirect('admissions')
    else:
        form = AdmissionForm()
    return render(request, 'admissions.html', {'form': form})


# ==================== AUTH ====================

def login_view(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        selected_role = request.POST.get('role', '')

        user = authenticate(request, username=u, password=p)

        if user:
            # ✅ Check: selected role matches user's actual role
            role_match = False

            if selected_role == 'parent' and user.role == 'parent':
                role_match = True
            elif selected_role == 'teacher' and user.role in ['teacher', 'principal']:
                role_match = True
            elif selected_role == 'admin' and user.role in ['super_admin', 'accountant', 'receptionist']:
                role_match = True

            if not role_match:
                messages.error(request, f"❌ You selected '{selected_role}' but your account role is '{user.role}'. Please select the correct role!")
                return render(request, 'login.html')

            # ✅ Login
            login(request, user)
            messages.success(request, f"Welcome, {user.username}!")

            # ✅ Redirect based on role
            if user.role == 'parent':
                return redirect('parent_portal')
            else:
                return redirect('admin_dashboard')

        else:
            messages.error(request, "Invalid username or password")

    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('home')


# ==================== ADMIN DASHBOARD ====================

@role_required('super_admin', 'principal', 'accountant', 'teacher', 'receptionist')
def admin_dashboard(request):
    today = timezone.now().date()
    context = {
        'total_students': Student.objects.filter(status='active').count(),
        'total_teachers': Teacher.objects.count(),
        'total_classes': ClassRoom.objects.count(),
        'today_present': Attendance.objects.filter(date=today, status='present').count(),
        'today_absent': Attendance.objects.filter(date=today, status='absent').count(),
        'fee_collection': FeePayment.objects.filter(
            paid_date__month=today.month, paid_date__year=today.year
        ).aggregate(Sum('amount'))['amount__sum'] or 0,
        'pending_admissions': AdmissionApplication.objects.filter(status='pending').count(),
        'recent_notices': Notice.objects.all()[:5],
    }
    return render(request, 'admin_dashboard.html', context)


# ==================== STUDENT MANAGEMENT ====================

@role_required('super_admin', 'principal', 'receptionist')
def student_list(request):
    students = Student.objects.all()
    q = request.GET.get('q', '')
    if q:
        students = students.filter(full_name__icontains=q) | students.filter(student_id__icontains=q)
    return render(request, 'student_list.html', {'students': students, 'q': q})


@role_required('super_admin', 'principal', 'receptionist')
def student_add(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Student added!")
            return redirect('student_list')
    else:
        form = StudentForm()
    return render(request, 'student_form.html', {'form': form})


@role_required('super_admin', 'principal', 'receptionist')
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, "Student updated!")
            return redirect('student_list')
    else:
        form = StudentForm(instance=student)
    return render(request, 'student_form.html', {'form': form})


@role_required('super_admin', 'principal')
def student_archive(request, pk):
    s = get_object_or_404(Student, pk=pk)
    s.status = 'inactive'
    s.save()
    return redirect('student_list')


# ==================== NOTICE MANAGEMENT ====================

@role_required('super_admin', 'principal')
def notice_list_admin(request):
    return render(request, 'notice_list_admin.html', {'notices': Notice.objects.all()})


@role_required('super_admin', 'principal')
def notice_add(request):
    if request.method == 'POST':
        form = NoticeForm(request.POST)
        if form.is_valid():
            n = form.save(commit=False)
            n.created_by = request.user
            n.save()
            messages.success(request, "Notice published!")
            return redirect('notice_list_admin')
    else:
        form = NoticeForm()
    return render(request, 'notice_form.html', {'form': form})


@role_required('super_admin', 'principal')
def notice_delete(request, pk):
    get_object_or_404(Notice, pk=pk).delete()
    return redirect('notice_list_admin')


# ==================== PARENT PORTAL ====================

@role_required('parent')
def parent_portal(request):
    children = Student.objects.filter(parent_user=request.user)
    child_id = request.GET.get('child')
    child = children.filter(id=child_id).first() if child_id else children.first()
    context = {
        'children': children, 'child': child,
        'attendance': Attendance.objects.filter(student=child).order_by('-date')[:20] if child else [],
        'fees': FeePayment.objects.filter(student=child).order_by('-paid_date') if child else [],
        'homework': Homework.objects.filter(class_room=child.class_room).order_by('-due_date')[:10] if child else [],
        'notices': Notice.objects.filter(is_active=True)[:5],
    }
    return render(request, 'parent_portal.html', context)


# ==================== ATTENDANCE ====================

@role_required('super_admin', 'teacher', 'principal')
def attendance_mark(request):
    classes = ClassRoom.objects.all()
    selected_class = request.GET.get('class')
    selected_date = request.GET.get('date', str(date.today()))
    students = []
    if selected_class:
        students = Student.objects.filter(class_room_id=selected_class, status='active')
        if request.method == 'POST':
            absent_students = []
            for s in students:
                status = request.POST.get(f'status_{s.id}', 'present')
                att, created = Attendance.objects.update_or_create(
                    student=s, date=selected_date,
                    defaults={'status': status, 'marked_by': request.user}
                )
                if status == 'absent':
                    absent_students.append(att.id)
            for att_id in absent_students:
                try:
                    from .tasks import send_absent_sms_task
                    send_absent_sms_task.delay(att_id)
                except Exception:
                    try:
                        att = Attendance.objects.get(id=att_id)
                        notify_absent_student(att)
                    except Exception:
                        pass
            log_action(request, 'CREATE', 'Attendance',
                       description=f'Marked attendance for class {selected_class}')
            messages.success(request, f"Attendance saved for {selected_date}")
            return redirect(f'/admin-panel/attendance/?class={selected_class}&date={selected_date}')
    existing = {}
    if selected_class:
        for a in Attendance.objects.filter(date=selected_date,
                                            student__class_room_id=selected_class):
            existing[a.student_id] = a.status
    return render(request, 'attendance_mark.html', {
        'classes': classes, 'selected_class': selected_class,
        'selected_date': selected_date, 'students': students, 'existing': existing,
    })


@role_required('super_admin', 'teacher', 'principal')
def attendance_report(request):
    class_id = request.GET.get('class')
    month = request.GET.get('month', datetime.now().strftime('%Y-%m'))
    data = []
    if class_id:
        students = Student.objects.filter(class_room_id=class_id, status='active')
        year, m = month.split('-')
        for s in students:
            recs = Attendance.objects.filter(student=s, date__year=year, date__month=m)
            total = recs.count()
            present = recs.filter(status='present').count()
            pct = (present / total * 100) if total else 0
            data.append({'student': s, 'total': total, 'present': present,
                         'absent': recs.filter(status='absent').count(),
                         'leave': recs.filter(status='leave').count(),
                         'pct': round(pct, 2)})
    return render(request, 'attendance_report.html', {
        'classes': ClassRoom.objects.all(), 'selected_class': class_id,
        'month': month, 'data': data,
    })


@role_required('super_admin', 'teacher', 'principal')
def attendance_report_pdf(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    records = Attendance.objects.filter(student=student).order_by('-date')
    pdf = generate_attendance_report(student, records)
    response = HttpResponse(pdf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="attendance_{student.student_id}.pdf"'
    return response


# ==================== FEES ====================

@role_required('super_admin', 'accountant', 'principal')
def fees_list(request):
    payments = FeePayment.objects.all().order_by('-paid_date')
    q = request.GET.get('q', '')
    if q:
        payments = payments.filter(student__full_name__icontains=q) | payments.filter(receipt_number__icontains=q)
    total = payments.aggregate(total=Sum('amount'))['total'] or 0
    return render(request, 'fees_list.html', {'payments': payments, 'q': q, 'total': total})


@role_required('super_admin', 'accountant')
def fees_collect(request):
    if request.method == 'POST':
        form = FeePaymentForm(request.POST)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.collected_by = request.user
            payment.save()
            log_action(request, 'CREATE', 'FeePayment', payment.id, f'₹{payment.amount}')
            try:
                notify_fee_payment(payment)
                messages.success(request, f"Payment recorded. Receipt: {payment.receipt_number}. Notification sent!")
            except Exception as e:
                messages.warning(request, f"Payment recorded but notification failed: {e}")
            return redirect('fees_list')
    else:
        last = FeePayment.objects.count() + 1
        form = FeePaymentForm(initial={
            'receipt_number': f'RCPT{datetime.now().strftime("%Y%m")}{last:04d}',
            'paid_date': date.today(),
        })
    return render(request, 'fees_collect.html', {'form': form})


@role_required('super_admin', 'accountant', 'principal')
def fee_receipt_pdf(request, payment_id):
    payment = get_object_or_404(FeePayment, id=payment_id)
    pdf = generate_fee_receipt(payment)
    response = HttpResponse(pdf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="receipt_{payment.receipt_number}.pdf"'
    return response


@role_required('super_admin', 'accountant', 'principal')
def pending_fees(request):
    current_month = datetime.now().month
    current_year = datetime.now().year
    paid_student_ids = FeePayment.objects.filter(
        paid_date__month=current_month, paid_date__year=current_year
    ).values_list('student_id', flat=True)
    pending = Student.objects.filter(status='active').exclude(id__in=paid_student_ids)
    return render(request, 'fees_list.html', {'payments': [], 'pending_students': pending, 'show_pending': True})


# ==================== EXAMS ====================

@role_required('super_admin', 'principal', 'teacher')
def exam_list(request):
    return render(request, 'exam_list.html', {'exams': Exam.objects.all().order_by('-start_date')})


@role_required('super_admin', 'principal', 'teacher')
def exam_add(request):
    if request.method == 'POST':
        form = ExamForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Exam created!")
            return redirect('exam_list')
    return render(request, 'exam_form.html', {'form': ExamForm()})


@role_required('super_admin', 'principal', 'teacher')
def marks_entry(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    students = Student.objects.filter(class_room=exam.class_room, status='active')
    if request.method == 'POST':
        subject = request.POST.get('subject')
        max_marks = int(request.POST.get('max_marks', 100))
        for s in students:
            obt = request.POST.get(f'marks_{s.id}')
            if obt:
                Mark.objects.update_or_create(
                    exam=exam, student=s, subject=subject,
                    defaults={'max_marks': max_marks, 'obtained_marks': int(obt)}
                )
        log_action(request, 'CREATE', 'Mark', exam.id, f'Marks entered for {subject}')
        messages.success(request, f"Marks saved for {subject}")
        return redirect('marks_entry', exam_id=exam_id)
    marks_by_subject = {}
    for m in Mark.objects.filter(exam=exam):
        marks_by_subject.setdefault(m.subject, {})[m.student_id] = m
    return render(request, 'marks_entry.html', {
        'exam': exam, 'students': students, 'marks_by_subject': marks_by_subject,
    })


@role_required('super_admin', 'principal', 'teacher', 'parent')
def report_card(request, student_id, exam_id):
    student = get_object_or_404(Student, id=student_id)
    exam = get_object_or_404(Exam, id=exam_id)
    marks = Mark.objects.filter(student=student, exam=exam)
    total_max = sum(m.max_marks for m in marks)
    total_obt = sum(m.obtained_marks for m in marks)
    pct = (total_obt / total_max * 100) if total_max else 0
    return render(request, 'report_card.html', {
        'student': student, 'exam': exam, 'marks': marks,
        'total_max': total_max, 'total_obt': total_obt,
        'percentage': round(pct, 2), 'result': 'PASS' if pct >= 33 else 'FAIL',
    })


@role_required('super_admin', 'principal', 'teacher', 'parent')
def report_card_pdf(request, student_id, exam_id):
    student = get_object_or_404(Student, id=student_id)
    exam = get_object_or_404(Exam, id=exam_id)
    pdf = generate_report_card(student, exam)
    response = HttpResponse(pdf.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{student.student_id}_{exam.id}.pdf"'
    return response


# ==================== EXPORT ====================

@role_required('super_admin', 'principal', 'receptionist')
def export_students(request):
    fmt = request.GET.get('format', 'excel')
    students = Student.objects.filter(status='active')
    if fmt == 'excel':
        buffer = export_students_excel(students)
        response = HttpResponse(buffer.getvalue(),
                                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="students_{date.today()}.xlsx"'
        return response
    elif fmt == 'pdf':
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
        from reportlab.lib import colors
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
        data = [['ID', 'Name', 'Class', 'Parent Mobile', 'Status']]
        for s in students:
            data.append([s.student_id, s.full_name, str(s.class_room or '-'),
                         s.parent_mobile, s.status])
        t = Table(data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
        ]))
        doc.build([t])
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="students_{date.today()}.pdf"'
        return response
    return HttpResponse("Invalid format")


# ==================== TRANSPORT ====================

@role_required('super_admin', 'principal', 'receptionist')
def transport_list(request):
    return render(request, 'transport.html', {
        'buses': Bus.objects.all(),
        'assignments': StudentTransport.objects.all().select_related('student', 'bus'),
    })


@role_required('super_admin', 'principal', 'receptionist')
def bus_add(request):
    if request.method == 'POST':
        form = BusForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Bus added!")
            return redirect('transport_list')
    return render(request, 'transport.html', {
        'buses': Bus.objects.all(), 'assignments': [],
        'bus_form': BusForm(), 'show_form': True,
    })


@role_required('super_admin', 'principal', 'receptionist')
def assign_transport(request):
    if request.method == 'POST':
        form = StudentTransportForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Student assigned!")
            return redirect('transport_list')
    return render(request, 'transport.html', {
        'buses': Bus.objects.all(), 'assignments': StudentTransport.objects.all(),
        'assignment_form': StudentTransportForm(), 'show_assign_form': True,
    })


# ==================== LIBRARY ====================

@role_required('super_admin', 'principal', 'teacher')
def library_list(request):
    return render(request, 'library.html', {
        'books': Book.objects.all(),
        'issues': BookIssue.objects.filter(is_returned=False).select_related('book', 'student'),
    })


@role_required('super_admin', 'principal', 'teacher')
def book_add(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Book added!")
            return redirect('library_list')
    return render(request, 'library.html', {
        'books': Book.objects.all(), 'issues': [],
        'book_form': BookForm(), 'show_book_form': True,
    })


@role_required('super_admin', 'principal', 'teacher')
def issue_book(request):
    if request.method == 'POST':
        form = BookIssueForm(request.POST)
        if form.is_valid():
            issue = form.save(commit=False)
            if issue.book.available_copies > 0:
                issue.book.available_copies -= 1
                issue.book.save()
                issue.save()
                messages.success(request, f"Book issued to {issue.student.full_name}")
            else:
                messages.error(request, "Book not available!")
            return redirect('library_list')
    return render(request, 'library.html', {
        'books': Book.objects.all(), 'issues': [],
        'issue_form': BookIssueForm(), 'show_issue_form': True,
    })


@role_required('super_admin', 'principal', 'teacher')
def return_book(request, issue_id):
    issue = get_object_or_404(BookIssue, id=issue_id)
    if not issue.is_returned:
        issue.is_returned = True
        issue.return_date = date.today()
        days = (date.today() - issue.issue_date).days
        if days > 14:
            issue.fine = (days - 14) * 2
        issue.book.available_copies += 1
        issue.book.save()
        issue.save()
        messages.success(request, f"Book returned. Fine: ₹{issue.fine}")
    return redirect('library_list')


# ==================== AUDIT LOG ====================

@role_required('super_admin', 'principal')
def audit_log_view(request):
    return render(request, 'audit_log.html', {'logs': AuditLog.objects.all()[:200]})


# ==================== CHARTS DASHBOARD ====================

@role_required('super_admin', 'principal', 'accountant')
def dashboard_charts(request):
    today = timezone.now().date()
    from datetime import timedelta
    months_data = []
    months_labels = []
    for i in range(5, -1, -1):
        d = today - timedelta(days=i*30)
        month_name = d.strftime('%b %Y')
        total = FeePayment.objects.filter(
            paid_date__year=d.year, paid_date__month=d.month
        ).aggregate(s=Sum('amount'))['s'] or 0
        months_labels.append(month_name)
        months_data.append(float(total))
    att_today = Attendance.objects.filter(date=today)
    att_data = [att_today.filter(status='present').count(),
                att_today.filter(status='absent').count(),
                att_today.filter(status='leave').count()]
    class_data = list(ClassRoom.objects.annotate(student_count=Count('student')).values_list('name', 'student_count'))
    male = Student.objects.filter(gender='Male', status='active').count()
    female = Student.objects.filter(gender='Female', status='active').count()
    other = Student.objects.filter(gender='Other', status='active').count()
    context = {
        'total_students': Student.objects.filter(status='active').count(),
        'total_teachers': Teacher.objects.count(),
        'total_classes': ClassRoom.objects.count(),
        'today_present': att_data[0], 'today_absent': att_data[1],
        'fee_collection': months_data[-1] if months_data else 0,
        'pending_admissions': AdmissionApplication.objects.filter(status='pending').count(),
        'months_labels': json.dumps(months_labels),
        'months_data': json.dumps(months_data),
        'att_data': json.dumps(att_data),
        'class_labels': json.dumps([c[0] for c in class_data]),
        'class_data': json.dumps([c[1] for c in class_data]),
        'gender_data': json.dumps([male, female, other]),
    }
    return render(request, 'dashboard_charts.html', context)


# ==================== TIMETABLE ====================

@role_required('super_admin', 'principal', 'teacher')
def timetable_view(request):
    class_id = request.GET.get('class')
    section_id = request.GET.get('section')
    periods = Period.objects.all()
    days = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat']
    day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    grid = {}
    if class_id:
        entries = Timetable.objects.filter(class_room_id=class_id)
        if section_id:
            entries = entries.filter(section_id=section_id)
        for e in entries:
            grid[(e.day, e.period_id)] = e
    return render(request, 'timetable.html', {
        'classes': ClassRoom.objects.all(), 'sections': Section.objects.all(),
        'periods': periods, 'days': days, 'day_names': list(zip(days, day_names)),
        'selected_class': class_id, 'selected_section': section_id, 'grid': grid,
    })


@role_required('super_admin', 'principal')
def timetable_add(request):
    if request.method == 'POST':
        form = TimetableForm(request.POST)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Timetable entry added!")
            except Exception as e:
                messages.error(request, f"Conflict: {e}")
            return redirect('timetable_view')
    return render(request, 'timetable_form.html', {'form': TimetableForm()})


@role_required('super_admin', 'principal')
def timetable_delete(request, entry_id):
    get_object_or_404(Timetable, id=entry_id).delete()
    return redirect('timetable_view')


@role_required('super_admin', 'principal')
def period_add(request):
    if request.method == 'POST':
        form = PeriodForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('timetable_view')
    return render(request, 'timetable_form.html', {'form': PeriodForm(), 'is_period_form': True})


@role_required('super_admin', 'principal', 'teacher', 'parent')
def timetable_pdf(request, class_id):
    class_room = get_object_or_404(ClassRoom, id=class_id)
    periods = Period.objects.all()
    days = [('mon', 'Monday'), ('tue', 'Tuesday'), ('wed', 'Wednesday'),
            ('thu', 'Thursday'), ('fri', 'Friday'), ('sat', 'Saturday')]
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    story = [Paragraph(f"Timetable — {class_room.name}", styles['Title'])]
    header = ['Day'] + [f"{p.name}\n{p.start_time.strftime('%H:%M')}" for p in periods]
    data = [header]
    for day_code, day_name in days:
        row = [day_name]
        for p in periods:
            if p.is_break:
                row.append('BREAK')
            else:
                entry = Timetable.objects.filter(class_room=class_room, day=day_code, period=p).first()
                row.append(entry.subject if entry else '-')
        data.append(row)
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a8a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('PADDING', (0, 0), (-1, -1), 5),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#e0e7ff')),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="timetable_{class_room.name}.pdf"'
    return response


# ==================== ID CARDS ====================

@role_required('super_admin', 'principal', 'receptionist')
def id_card_generate(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    school = SchoolInfo.objects.first()
    buffer = generate_id_card(student, school)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="idcard_{student.student_id}.pdf"'
    return response


@role_required('super_admin', 'principal', 'receptionist')
def id_card_bulk(request):
    from reportlab.platypus import SimpleDocTemplate, PageBreak, Paragraph
    class_id = request.GET.get('class')
    students = Student.objects.filter(status='active')
    if class_id:
        students = students.filter(class_room_id=class_id)
    school = SchoolInfo.objects.first()
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    story = []
    for i, student in enumerate(students):
        story.append(Paragraph(
            f"<b>{student.full_name}</b> (ID: {student.student_id}) — "
            f"<a href='/admin-panel/id-card/{student.id}/'>Download Card</a>",
            getSampleStyleSheet()['Normal']
        ))
        if i < len(students) - 1:
            story.append(PageBreak())
    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="idcards_bulk.pdf"'
    return response


# ==================== NOTIFICATIONS ====================

@role_required('super_admin', 'principal')
def notification_log(request):
    return render(request, 'notification_log.html', {'logs': NotificationLog.objects.all()[:200]})


@role_required('super_admin', 'principal')
def send_manual_notification(request):
    if request.method == 'POST':
        recipients = request.POST.get('recipients', '')
        subject = request.POST.get('subject', '')
        message = request.POST.get('message', '')
        send_type = request.POST.get('type', 'email')
        count = 0
        for line in recipients.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            if send_type in ['email', 'both'] and '@' in line:
                send_email_notification(line, subject, message)
                count += 1
            if send_type in ['sms', 'both'] and '@' not in line:
                send_sms(line, message)
                count += 1
        messages.success(request, f"Notifications sent to {count} recipients")
        return redirect('send_manual_notification')
    return render(request, 'send_notification.html')


# ==================== HOLIDAY CALENDAR ====================

def holiday_calendar(request):
    year = request.GET.get('year', date.today().year)
    try:
        year = int(year)
    except ValueError:
        year = date.today().year
    holidays = Holiday.objects.filter(date__year=year, is_active=True)
    months = {}
    for h in holidays:
        month_name = h.date.strftime('%B %Y')
        months.setdefault(month_name, []).append(h)
    return render(request, 'holiday_calendar.html', {
        'holidays': holidays, 'months': months,
        'selected_year': year, 'years': range(2024, 2031),
    })


@role_required('super_admin', 'principal')
def holiday_add(request):
    if request.method == 'POST':
        form = HolidayForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('holiday_calendar')
    return render(request, 'holiday_form.html', {'form': HolidayForm()})


@role_required('super_admin', 'principal')
def holiday_delete(request, pk):
    get_object_or_404(Holiday, pk=pk).delete()
    return redirect('holiday_calendar')


# ==================== FEE REMINDER LOG ====================

@role_required('super_admin', 'accountant', 'principal')
def fee_reminder_log(request):
    return render(request, 'fee_reminder_log.html', {'logs': FeeReminderLog.objects.all()[:200]})


@role_required('super_admin', 'accountant')
def trigger_fee_reminders(request):
    try:
        from .tasks import send_fee_reminders_task
        send_fee_reminders_task.delay()
        messages.success(request, "Fee reminder task queued!")
    except Exception:
        from .tasks import send_fee_reminders_task
        result = send_fee_reminders_task()
        messages.success(request, f"Fee reminders sent: {result}")
    return redirect('fee_reminder_log')


# ==================== RAZORPAY ====================

@role_required('parent', 'super_admin', 'accountant')
def fee_payment_page(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    amount = request.GET.get('amount', 1500)
    fee_type = request.GET.get('type', 'tuition')
    order = create_razorpay_order(student, amount, fee_type)
    payment = OnlinePayment.objects.create(
        student=student, razorpay_order_id=order['id'],
        amount=amount, fee_type=fee_type, status='created'
    )
    return render(request, 'fee_payment.html', {
        'student': student, 'order': order, 'payment': payment,
        'razorpay_key': settings.RAZORPAY_KEY_ID, 'amount': amount,
    })


@csrf_exempt
def payment_success(request):
    if request.method != 'POST':
        return HttpResponse("Method not allowed", status=405)
    razorpay_order_id = request.POST.get('razorpay_order_id')
    razorpay_payment_id = request.POST.get('razorpay_payment_id')
    razorpay_signature = request.POST.get('razorpay_signature')
    if not verify_razorpay_payment(razorpay_order_id, razorpay_payment_id, razorpay_signature):
        return HttpResponse("Invalid signature", status=400)
    try:
        payment = OnlinePayment.objects.get(razorpay_order_id=razorpay_order_id)
        payment.razorpay_payment_id = razorpay_payment_id
        payment.razorpay_signature = razorpay_signature
        payment.status = 'paid'
        payment.paid_at = timezone.now()
        payment.save()
        receipt_no = f'ONLINE{payment.id:05d}'
        FeePayment.objects.create(
            student=payment.student, fee_type=payment.fee_type,
            amount=payment.amount, paid_date=date.today(),
            receipt_number=receipt_no, payment_mode='online',
        )
        try:
            notify_fee_payment(payment)
        except Exception:
            pass
        return render(request, 'payment_success.html', {
            'payment': payment, 'receipt_no': receipt_no
        })
    except OnlinePayment.DoesNotExist:
        return HttpResponse("Payment record not found", status=404)


@role_required('super_admin', 'accountant')
def online_payment_list(request):
    return render(request, 'online_payment_list.html', {
        'payments': OnlinePayment.objects.all()[:100]
    })


# ==================== WHATSAPP CHATBOT ====================

@csrf_exempt
def whatsapp_webhook(request):
    if request.method == 'GET':
        mode = request.GET.get('hub.mode')
        token = request.GET.get('hub.verify_token')
        challenge = request.GET.get('hub.challenge')
        if mode == 'subscribe' and token == settings.WHATSAPP_VERIFY_TOKEN:
            return HttpResponse(challenge, content_type='text/plain')
        return HttpResponse("Verification failed", status=403)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            entry = data.get('entry', [{}])[0]
            changes = entry.get('changes', [{}])[0]
            value = changes.get('value', {})
            messages = value.get('messages', [])
            if messages:
                msg = messages[0]
                phone = msg.get('from')
                text = msg.get('text', {}).get('body', '').strip().lower()
                ChatbotLog.objects.create(phone=phone, direction='in', message=text)
                reply = process_chatbot_message(phone, text)
                if reply:
                    send_whatsapp_text(phone, reply)
                    ChatbotLog.objects.create(phone=phone, direction='out', message=reply)
            return HttpResponse("OK", status=200)
        except Exception as e:
            return HttpResponse(f"Error: {e}", status=500)
    return HttpResponse("Method not allowed", status=405)


def process_chatbot_message(phone, text):
    students = Student.objects.filter(parent_mobile__contains=phone[-10:])
    if not students.exists():
        return ("Welcome! 🏫 Your number is not registered. "
                "Please contact school office.")
    student = students.first()
    if text in ['hi', 'hello', 'menu', 'help', 'start']:
        return (f"Welcome, parent of {student.full_name}! 👋\n\n"
                "Available commands:\n"
                "• *attendance* — This month's attendance\n"
                "• *fees* — Fee status\n"
                "• *homework* — Recent homework\n"
                "• *holiday* — Upcoming holidays\n"
                "• *contact* — School contact info\n\n"
                "Type a command to continue.")
    elif 'attendance' in text:
        records = Attendance.objects.filter(student=student, date__year=date.today().year,
                                            date__month=date.today().month)
        total = records.count()
        present = records.filter(status='present').count()
        pct = (present / total * 100) if total else 0
        return (f"📊 *Attendance — {student.full_name}*\n"
                f"Month: {date.today().strftime('%B %Y')}\n\n"
                f"Total Days: {total}\nPresent: {present}\n"
                f"Percentage: {pct:.1f}%")
    elif 'fee' in text:
        payments = FeePayment.objects.filter(student=student)
        total_paid = payments.aggregate(s=Sum('amount'))['s'] or 0
        last = payments.order_by('-paid_date').first()
        reply = f"💰 *Fee Status — {student.full_name}*\n\nTotal Paid: ₹{total_paid}\n"
        if last:
            reply += f"Last Payment: ₹{last.amount} on {last.paid_date}\nReceipt: {last.receipt_number}\n"
        return reply
    elif 'homework' in text:
        hw = Homework.objects.filter(class_room=student.class_room).order_by('-due_date')[:5]
        if not hw:
            return "No homework assigned recently. 📚"
        reply = f"📚 *Recent Homework — {student.class_room}*\n\n"
        for h in hw:
            reply += f"• {h.subject}: {h.title} (Due: {h.due_date})\n"
        return reply
    elif 'holiday' in text:
        holidays = Holiday.objects.filter(date__gte=date.today(), is_active=True)[:5]
        if not holidays:
            return "No upcoming holidays. 🏫"
        reply = "📅 *Upcoming Holidays*\n\n"
        for h in holidays:
            reply += f"• {h.date.strftime('%d %b')}: {h.name}\n"
        return reply
    elif 'contact' in text:
        school = SchoolInfo.objects.first()
        if school:
            return (f"🏫 *{school.name}*\n📞 {school.phone}\n"
                    f"📧 {school.email}\n📍 {school.address}")
        return "Contact school office for details."
    else:
        return "Sorry, I didn't understand. 🤔\n\nType *menu* to see available commands."


@role_required('super_admin', 'principal')
def chatbot_log_view(request):
    return render(request, 'chatbot_log.html', {'logs': ChatbotLog.objects.all()[:200]})
# ==================== APPEND TO views.py ====================

def academics_page(request):
    return render(request, 'academics.html')

def classes_courses_page(request):
    return render(request, 'classes_courses.html')

def results_page(request):
    exams = Exam.objects.all()
    return render(request, 'results.html', {'exams': exams})

def downloads_page(request):
    return render(request, 'downloads.html')

def academic_calendar_page(request):
    return render(request, 'academic_calendar.html')

def school_rules_page(request):
    return render(request, 'school_rules.html')

def exam_details_page(request):
    return render(request, 'exam_details.html')

def management_page(request):
    return render(request, 'management.html')

def mission_vision_page(request):
    return render(request, 'mission_vision.html')

def affiliation_page(request):
    return render(request, 'affiliation.html')

def transport_page(request):
    return render(request, 'transport.html')

def library_page(request):
    return render(request, 'library.html')

def alumni_page(request):
    return render(request, 'alumni.html')

def careers_page(request):
    return render(request, 'careers.html')

def faq_page(request):
    return render(request, 'faq.html')

def privacy_policy_page(request):
    return render(request, 'privacy_policy.html')

def terms_page(request):
    return render(request, 'terms.html')

# ==================== APPEND TO views.py ====================
from .models import ParentCredential
from .utils import (create_parent_account, bulk_create_parent_accounts,
                    export_credentials_excel)


@role_required('super_admin', 'principal', 'receptionist')
def parent_accounts_list(request):
    """Show all parent credentials"""
    credentials = ParentCredential.objects.all().select_related('student')
    total_students = Student.objects.filter(status='active').count()
    created_count = credentials.count()
    pending_count = total_students - created_count

    return render(request, 'parent_accounts.html', {
        'credentials': credentials,
        'total_students': total_students,
        'created_count': created_count,
        'pending_count': pending_count,
    })


@role_required('super_admin', 'principal', 'receptionist')
def generate_parent_accounts_bulk(request):
    """Generate parent accounts for all students without accounts"""
    if request.method == 'POST':
        send_sms_flag = request.POST.get('send_sms') == 'on'

        # Students without parent accounts
        students = Student.objects.filter(status='active', parent_user__isnull=True)

        if not students.exists():
            messages.info(request, "All students already have parent accounts!")
            return redirect('parent_accounts_list')

        results = bulk_create_parent_accounts(students, send_notification=send_sms_flag)
        success_count = sum(1 for r in results if r['success'])
        error_count = sum(1 for r in results if not r['success'])

        messages.success(request,
            f"✅ {success_count} parent accounts created! "
            f"Failed: {error_count}. "
            f"{'SMS sent to parents.' if send_sms_flag else ''}")

        log_action(request, 'CREATE', 'ParentCredential',
                   description=f'Bulk created {success_count} parent accounts')
        return redirect('parent_accounts_list')

    # GET — show confirmation page
    students = Student.objects.filter(status='active', parent_user__isnull=True)
    return render(request, 'parent_accounts_generate.html', {
        'students': students,
        'count': students.count(),
    })


@role_required('super_admin', 'principal', 'receptionist')
def download_credentials_excel(request):
    """Download all credentials in Excel"""
    credentials = ParentCredential.objects.all().select_related('student')
    buffer = export_credentials_excel(credentials)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="parent_credentials_{date.today()}.xlsx"'
    return response


@role_required('super_admin', 'principal', 'receptionist')
def send_credentials_to_parent(request, cred_id):
    """Send credentials to a single parent via SMS"""
    cred = get_object_or_404(ParentCredential, id=cred_id)
    student = cred.student

    if not student.parent_mobile:
        messages.error(request, "No parent mobile number!")
        return redirect('parent_accounts_list')

    sms_text = (
        f"Dear Parent, your child {student.full_name} (ID: {student.student_id}) "
        f"login credentials for parent portal:\n"
        f"Username: {cred.username}\nPassword: {cred.password_plain}\n"
        f"URL: http://127.0.0.1:8000/login/"
    )

    result = send_sms(student.parent_mobile, sms_text)
    if result.get('success'):
        cred.is_sent = True
        cred.sent_at = timezone.now()
        cred.save()
        messages.success(request, f"Credentials sent to {student.parent_mobile}")
    else:
        messages.error(request, f"SMS failed: {result.get('error', 'Unknown error')}")

    return redirect('parent_accounts_list')


@role_required('super_admin', 'principal', 'receptionist')
def parent_account_create_single(request, student_id):
    """Create parent account for a single student"""
    student = get_object_or_404(Student, id=student_id)

    if hasattr(student, 'parent_credential'):
        messages.info(request, f"Account already exists for {student.full_name}")
        return redirect('parent_accounts_list')

    cred, password = create_parent_account(student, send_notification=False)
    messages.success(request,
        f"✅ Account created! Username: {cred.username}, Password: {password}")

    return redirect('parent_accounts_list')