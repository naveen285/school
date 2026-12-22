from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    ROLE_CHOICES = [
        ('super_admin', 'Super Admin'), ('principal', 'Principal'),
        ('teacher', 'Teacher'), ('accountant', 'Accountant'),
        ('parent', 'Parent'), ('receptionist', 'Receptionist'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='parent')
    phone = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"


class SchoolInfo(models.Model):
    name = models.CharField(max_length=200, default="Sunrise Public School")
    tagline = models.CharField(max_length=300, default="Excellence in Education")
    logo = models.ImageField(upload_to='school/', blank=True, null=True)
    banner = models.ImageField(upload_to='school/', blank=True, null=True)
    address = models.TextField(default="123 School Road, City")
    phone = models.CharField(max_length=15, default="+91-XXXXXXXXXX")
    email = models.EmailField(default="info@school.com")
    whatsapp = models.CharField(max_length=15, default="91XXXXXXXXXX")
    principal_name = models.CharField(max_length=100, default="Dr. Principal")
    principal_message = models.TextField(default="Welcome to our school.")
    map_embed = models.TextField(blank=True, default="")
    facebook = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    github = models.URLField(blank=True)          # 👈 NEW — GitHub link

    class Meta:
        verbose_name = "School Info"

    def __str__(self):
        return self.name


class ClassRoom(models.Model):
    name = models.CharField(max_length=50)
    order_index = models.IntegerField(default=0)

    class Meta:
        ordering = ['order_index']

    def __str__(self):
        return self.name


class Section(models.Model):
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name='sections')
    name = models.CharField(max_length=10)
    class_teacher = models.ForeignKey('Teacher', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.class_room.name} - {self.name}"


class Student(models.Model):
    STATUS_CHOICES = [('active', 'Active'), ('inactive', 'Inactive'), ('archived', 'Archived')]
    GENDER_CHOICES = [('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')]

    student_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=100)
    photo = models.ImageField(upload_to='students/', blank=True, null=True)
    dob = models.DateField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES)
    class_room = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True)
    roll_number = models.CharField(max_length=10, blank=True)
    admission_date = models.DateField(default=timezone.now)
    father_name = models.CharField(max_length=100)
    mother_name = models.CharField(max_length=100, blank=True)
    parent_mobile = models.CharField(max_length=15)
    parent_email = models.EmailField(blank=True, default='')
    address = models.TextField(blank=True)
    previous_school = models.CharField(max_length=200, blank=True)
    medical_info = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    parent_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='children')

    def __str__(self):
        return f"{self.full_name} ({self.student_id})"


class Teacher(models.Model):
    employee_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=100)
    photo = models.ImageField(upload_to='teachers/', blank=True, null=True)
    qualification = models.CharField(max_length=200)
    subject = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15)
    email = models.EmailField()
    joining_date = models.DateField()
    salary = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.full_name


class Attendance(models.Model):
    STATUS = [('present', 'Present'), ('absent', 'Absent'), ('leave', 'Leave')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS)
    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        unique_together = ('student', 'date')


class FeeStructure(models.Model):
    FEE_TYPES = [('admission', 'Admission'), ('tuition', 'Tuition'),
                 ('transport', 'Transport'), ('exam', 'Exam')]
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE)
    fee_type = models.CharField(max_length=20, choices=FEE_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    frequency = models.CharField(max_length=20, default='monthly')


class FeePayment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    fee_type = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_date = models.DateField(default=timezone.now)
    receipt_number = models.CharField(max_length=50, unique=True)
    late_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_mode = models.CharField(max_length=20, default='cash')
    collected_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)


class Exam(models.Model):
    name = models.CharField(max_length=100)
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()


class Mark(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.CharField(max_length=100)
    max_marks = models.IntegerField(default=100)
    obtained_marks = models.IntegerField()
    grade = models.CharField(max_length=5, blank=True)

    def save(self, *args, **kwargs):
        pct = (self.obtained_marks / self.max_marks) * 100
        if pct >= 90: self.grade = 'A+'
        elif pct >= 80: self.grade = 'A'
        elif pct >= 70: self.grade = 'B+'
        elif pct >= 60: self.grade = 'B'
        elif pct >= 50: self.grade = 'C'
        elif pct >= 33: self.grade = 'D'
        else: self.grade = 'F'
        super().save(*args, **kwargs)


class Notice(models.Model):
    TYPES = [('holiday', 'Holiday'), ('exam', 'Exam'), ('admission', 'Admission'),
             ('meeting', 'Meeting'), ('event', 'Event'), ('general', 'General')]
    title = models.CharField(max_length=200)
    content = models.TextField()
    notice_type = models.CharField(max_length=20, choices=TYPES, default='general')
    publish_date = models.DateField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['-publish_date']

    def __str__(self):
        return self.title


class Homework(models.Model):
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE)
    subject = models.CharField(max_length=100)
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    attachment = models.FileField(upload_to='homework/', blank=True, null=True)
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)


class AdmissionApplication(models.Model):
    STATUS = [('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')]
    student_name = models.CharField(max_length=100)
    dob = models.DateField()
    parent_name = models.CharField(max_length=100)
    parent_mobile = models.CharField(max_length=15)
    class_applied = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True)
    photo = models.ImageField(upload_to='admissions/', blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS, default='pending')
    applied_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)


class GalleryImage(models.Model):
    CATEGORY = [('general', 'General'), ('annual', 'Annual Function'),
                ('sports', 'Sports Day'), ('cultural', 'Cultural Program')]
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to='gallery/')
    category = models.CharField(max_length=20, choices=CATEGORY, default='general')
    uploaded_at = models.DateTimeField(auto_now_add=True)


class Bus(models.Model):
    bus_number = models.CharField(max_length=20)
    driver_name = models.CharField(max_length=100)
    driver_contact = models.CharField(max_length=15)
    route = models.CharField(max_length=200)
    capacity = models.IntegerField(default=40)


class Book(models.Model):
    book_id = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=100)
    total_copies = models.IntegerField(default=1)
    available_copies = models.IntegerField(default=1)


class StudentTransport(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE)
    bus_stop = models.CharField(max_length=100)
    pickup_time = models.TimeField(blank=True, null=True)
    drop_time = models.TimeField(blank=True, null=True)
    fee_monthly = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.student.full_name} - {self.bus.bus_number}"


class BookIssue(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    issue_date = models.DateField(default=timezone.now)
    return_date = models.DateField(blank=True, null=True)
    fine = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_returned = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.book.title} → {self.student.full_name}"


class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=50)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=50, blank=True)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user} - {self.action} - {self.model_name}"


class Period(models.Model):
    name = models.CharField(max_length=50)
    start_time = models.TimeField()
    end_time = models.TimeField()
    order_index = models.IntegerField(default=0)
    is_break = models.BooleanField(default=False)

    class Meta:
        ordering = ['order_index']

    def __str__(self):
        return f"{self.name} ({self.start_time} - {self.end_time})"


class Timetable(models.Model):
    DAYS = [('mon', 'Monday'), ('tue', 'Tuesday'), ('wed', 'Wednesday'),
            ('thu', 'Thursday'), ('fri', 'Friday'), ('sat', 'Saturday')]
    class_room = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name='timetables')
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True)
    day = models.CharField(max_length=3, choices=DAYS)
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    subject = models.CharField(max_length=100)
    teacher = models.ForeignKey(Teacher, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        unique_together = ('class_room', 'section', 'day', 'period')
        ordering = ['day', 'period__order_index']

    def __str__(self):
        return f"{self.class_room} - {self.day} - {self.period.name}"


class NotificationLog(models.Model):
    TYPES = [('email', 'Email'), ('sms', 'SMS'), ('both', 'Both')]
    STATUS = [('sent', 'Sent'), ('failed', 'Failed')]
    recipient_name = models.CharField(max_length=100)
    recipient_email = models.EmailField(blank=True)
    recipient_phone = models.CharField(max_length=15, blank=True)
    notification_type = models.CharField(max_length=10, choices=TYPES)
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS, default='sent')
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']

    def __str__(self):
        return f"{self.notification_type} to {self.recipient_name}"


class Holiday(models.Model):
    TYPES = [('national', 'National Holiday'), ('religious', 'Religious Holiday'),
             ('school', 'School Event'), ('exam', 'Exam Day'), ('vacation', 'Vacation')]
    name = models.CharField(max_length=200)
    date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    holiday_type = models.CharField(max_length=20, choices=TYPES, default='national')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['date']

    def __str__(self):
        return f"{self.name} ({self.date})"

    @property
    def is_multi_day(self):
        return self.end_date and self.end_date != self.date

    @property
    def total_days(self):
        if self.end_date:
            return (self.end_date - self.date).days + 1
        return 1


class FeeReminderLog(models.Model):
    STATUS = [('sent', 'Sent'), ('failed', 'Failed')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    month = models.CharField(max_length=7)
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    sent_via = models.CharField(max_length=20, default='sms')
    status = models.CharField(max_length=10, choices=STATUS, default='sent')
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at']

    def __str__(self):
        return f"{self.student.full_name} - {self.month}"


class OnlinePayment(models.Model):
    STATUS = [('created', 'Order Created'), ('paid', 'Payment Received'),
              ('failed', 'Failed'), ('refunded', 'Refunded')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    fee_type = models.CharField(max_length=50, default='tuition')
    status = models.CharField(max_length=20, choices=STATUS, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.full_name} - ₹{self.amount} - {self.status}"


class ChatbotSession(models.Model):
    phone = models.CharField(max_length=15, unique=True)
    state = models.CharField(max_length=50, default='start')
    context = models.JSONField(default=dict)
    last_message_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.phone} - {self.state}"


class ChatbotLog(models.Model):
    DIRECTION = [('in', 'Incoming'), ('out', 'Outgoing')]
    phone = models.CharField(max_length=15)
    direction = models.CharField(max_length=5, choices=DIRECTION)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.direction} - {self.phone}"


class ParentCredential(models.Model):
    """Store generated login credentials for parents"""
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name='parent_credential')
    username = models.CharField(max_length=50, unique=True)
    password_plain = models.CharField(max_length=50, help_text="Plain password for admin reference")
    is_sent = models.BooleanField(default=False, help_text="Credentials sent via SMS/Email?")
    sent_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student.full_name} → {self.username}"