from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import *

admin.site.register(User, UserAdmin)
admin.site.register(SchoolInfo)

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('student_id', 'full_name', 'class_room', 'parent_mobile', 'status')
    search_fields = ('student_id', 'full_name', 'parent_mobile')
    list_filter = ('class_room', 'status')

admin.site.register(ClassRoom)
admin.site.register(Section)
admin.site.register(Teacher)
admin.site.register(Attendance)
admin.site.register(FeeStructure)
admin.site.register(FeePayment)
admin.site.register(Exam)
admin.site.register(Mark)

@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('title', 'notice_type', 'publish_date', 'is_active')

admin.site.register(Homework)
admin.site.register(AdmissionApplication)
admin.site.register(GalleryImage)
admin.site.register(Bus)
admin.site.register(Book)
admin.site.register(StudentTransport)
admin.site.register(BookIssue)

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'model_name', 'ip_address')
    list_filter = ('action', 'model_name')

@admin.register(Period)
class PeriodAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_time', 'end_time', 'order_index', 'is_break')

@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('class_room', 'section', 'day', 'period', 'subject', 'teacher')
    list_filter = ('class_room', 'day')

@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ('sent_at', 'recipient_name', 'notification_type', 'status')
    list_filter = ('notification_type', 'status')

@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('name', 'date', 'end_date', 'holiday_type', 'is_active')
    list_filter = ('holiday_type', 'is_active')

@admin.register(FeeReminderLog)
class FeeReminderLogAdmin(admin.ModelAdmin):
    list_display = ('sent_at', 'student', 'month', 'amount_due', 'status')
    list_filter = ('status',)

@admin.register(OnlinePayment)
class OnlinePaymentAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'student', 'amount', 'status', 'razorpay_order_id')
    list_filter = ('status',)

@admin.register(ChatbotLog)
class ChatbotLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'phone', 'direction', 'message')
    list_filter = ('direction',)
