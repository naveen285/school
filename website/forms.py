from django import forms
from .models import (AdmissionApplication, Student, Notice, FeePayment, Exam, Mark,
                     Bus, StudentTransport, Book, BookIssue, Timetable, Period, Holiday)


class AdmissionForm(forms.ModelForm):
    class Meta:
        model = AdmissionApplication
        fields = ['student_name', 'dob', 'parent_name', 'parent_mobile',
                  'class_applied', 'photo', 'notes']
        widgets = {'dob': forms.DateInput(attrs={'type': 'date'})}


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['student_id', 'full_name', 'photo', 'dob', 'gender',
                  'class_room', 'section', 'roll_number', 'father_name',
                  'mother_name', 'parent_mobile', 'parent_email', 'address', 'status']
        widgets = {'dob': forms.DateInput(attrs={'type': 'date'})}


class NoticeForm(forms.ModelForm):
    class Meta:
        model = Notice
        fields = ['title', 'content', 'notice_type', 'is_active']


class FeePaymentForm(forms.ModelForm):
    class Meta:
        model = FeePayment
        fields = ['student', 'fee_type', 'amount', 'paid_date',
                  'receipt_number', 'late_fee', 'discount', 'payment_mode']
        widgets = {'paid_date': forms.DateInput(attrs={'type': 'date'})}


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['name', 'class_room', 'start_date', 'end_date']
        widgets = {'start_date': forms.DateInput(attrs={'type': 'date'}),
                   'end_date': forms.DateInput(attrs={'type': 'date'})}


class MarkForm(forms.ModelForm):
    class Meta:
        model = Mark
        fields = ['subject', 'max_marks', 'obtained_marks']


class BusForm(forms.ModelForm):
    class Meta:
        model = Bus
        fields = ['bus_number', 'driver_name', 'driver_contact', 'route', 'capacity']


class StudentTransportForm(forms.ModelForm):
    class Meta:
        model = StudentTransport
        fields = ['student', 'bus', 'bus_stop', 'pickup_time', 'drop_time', 'fee_monthly']
        widgets = {'pickup_time': forms.TimeInput(attrs={'type': 'time'}),
                   'drop_time': forms.TimeInput(attrs={'type': 'time'})}


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['book_id', 'title', 'author', 'total_copies', 'available_copies']


class BookIssueForm(forms.ModelForm):
    class Meta:
        model = BookIssue
        fields = ['book', 'student', 'issue_date', 'return_date']
        widgets = {'issue_date': forms.DateInput(attrs={'type': 'date'}),
                   'return_date': forms.DateInput(attrs={'type': 'date'})}


class TimetableForm(forms.ModelForm):
    class Meta:
        model = Timetable
        fields = ['class_room', 'section', 'day', 'period', 'subject', 'teacher']


class PeriodForm(forms.ModelForm):
    class Meta:
        model = Period
        fields = ['name', 'start_time', 'end_time', 'order_index', 'is_break']
        widgets = {'start_time': forms.TimeInput(attrs={'type': 'time'}),
                   'end_time': forms.TimeInput(attrs={'type': 'time'})}


class HolidayForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = ['name', 'date', 'end_date', 'holiday_type', 'description', 'is_active']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'}),
                   'end_date': forms.DateInput(attrs={'type': 'date'}),
                   'description': forms.Textarea(attrs={'rows': 3})}
