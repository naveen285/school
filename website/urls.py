from django.urls import path
from . import views

urlpatterns = [
    # ==================== PUBLIC PAGES ====================
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('facilities/', views.facilities, name='facilities'),
    path('teachers/', views.teachers, name='teachers'),
    path('gallery/', views.gallery, name='gallery'),
    path('notices/', views.notices_view, name='notices'),
    path('contact/', views.contact, name='contact'),
    path('admissions/', views.admissions, name='admissions'),
    path('holidays/', views.holiday_calendar, name='holiday_calendar'),

    # ==================== NEW PUBLIC PAGES ====================
    path('academics/', views.academics_page, name='academics'),
    path('classes-courses/', views.classes_courses_page, name='classes_courses'),
    path('results/', views.results_page, name='results'),
    path('downloads/', views.downloads_page, name='downloads'),
    path('academic-calendar/', views.academic_calendar_page, name='academic_calendar'),
    path('school-rules/', views.school_rules_page, name='school_rules'),
    path('exam-details/', views.exam_details_page, name='exam_details'),
    path('management/', views.management_page, name='management'),
    path('mission-vision/', views.mission_vision_page, name='mission_vision'),
    path('affiliation/', views.affiliation_page, name='affiliation'),
    path('transport/', views.transport_page, name='transport'),
    path('library/', views.library_page, name='library'),
    path('alumni/', views.alumni_page, name='alumni'),
    path('careers/', views.careers_page, name='careers'),
    path('faq/', views.faq_page, name='faq'),
    path('privacy-policy/', views.privacy_policy_page, name='privacy_policy'),
    path('terms/', views.terms_page, name='terms'),

    # ==================== AUTH ====================
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ==================== ADMIN DASHBOARD ====================
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/dashboard/', views.dashboard_charts, name='dashboard_charts'),

    # ==================== STUDENTS ====================
    path('admin-panel/students/', views.student_list, name='student_list'),
    path('admin-panel/students/add/', views.student_add, name='student_add'),
    path('admin-panel/students/<int:pk>/edit/', views.student_edit, name='student_edit'),
    path('admin-panel/students/<int:pk>/archive/', views.student_archive, name='student_archive'),

    # ==================== NOTICES ====================
    path('admin-panel/notices/', views.notice_list_admin, name='notice_list_admin'),
    path('admin-panel/notices/add/', views.notice_add, name='notice_add'),
    path('admin-panel/notices/<int:pk>/delete/', views.notice_delete, name='notice_delete'),

    # ==================== ATTENDANCE ====================
    path('admin-panel/attendance/', views.attendance_mark, name='attendance_mark'),
    path('admin-panel/attendance/report/', views.attendance_report, name='attendance_report'),
    path('admin-panel/attendance/report/<int:student_id>/pdf/', views.attendance_report_pdf, name='attendance_report_pdf'),

    # ==================== FEES ====================
    path('admin-panel/fees/', views.fees_list, name='fees_list'),
    path('admin-panel/fees/collect/', views.fees_collect, name='fees_collect'),
    path('admin-panel/fees/receipt/<int:payment_id>/pdf/', views.fee_receipt_pdf, name='fee_receipt_pdf'),
    path('admin-panel/fees/pending/', views.pending_fees, name='pending_fees'),

    # ==================== EXAMS ====================
    path('admin-panel/exams/', views.exam_list, name='exam_list'),
    path('admin-panel/exams/add/', views.exam_add, name='exam_add'),
    path('admin-panel/exams/<int:exam_id>/marks/', views.marks_entry, name='marks_entry'),
    path('admin-panel/exams/<int:exam_id>/report/<int:student_id>/', views.report_card, name='report_card'),
    path('admin-panel/exams/<int:exam_id>/report/<int:student_id>/pdf/', views.report_card_pdf, name='report_card_pdf'),

    # ==================== EXPORT ====================
    path('admin-panel/export/students/', views.export_students, name='export_students'),

    # ==================== TRANSPORT ====================
    path('admin-panel/transport/', views.transport_list, name='transport_list'),
    path('admin-panel/transport/bus/add/', views.bus_add, name='bus_add'),
    path('admin-panel/transport/assign/', views.assign_transport, name='assign_transport'),

    # ==================== LIBRARY ====================
    path('admin-panel/library/', views.library_list, name='library_list'),
    path('admin-panel/library/book/add/', views.book_add, name='book_add'),
    path('admin-panel/library/issue/', views.issue_book, name='issue_book'),
    path('admin-panel/library/return/<int:issue_id>/', views.return_book, name='return_book'),

    # ==================== AUDIT ====================
    path('admin-panel/audit-log/', views.audit_log_view, name='audit_log'),

    # ==================== TIMETABLE ====================
    path('admin-panel/timetable/', views.timetable_view, name='timetable_view'),
    path('admin-panel/timetable/add/', views.timetable_add, name='timetable_add'),
    path('admin-panel/timetable/<int:entry_id>/delete/', views.timetable_delete, name='timetable_delete'),
    path('admin-panel/timetable/period/add/', views.period_add, name='period_add'),
    path('admin-panel/timetable/class/<int:class_id>/pdf/', views.timetable_pdf, name='timetable_pdf'),

    # ==================== ID CARDS ====================
    path('admin-panel/id-card/<int:student_id>/', views.id_card_generate, name='id_card_generate'),
    path('admin-panel/id-cards/bulk/', views.id_card_bulk, name='id_card_bulk'),

    # ==================== NOTIFICATIONS ====================
    path('admin-panel/notifications/', views.notification_log, name='notification_log'),
    path('admin-panel/notifications/send/', views.send_manual_notification, name='send_manual_notification'),

    # ==================== HOLIDAYS ====================
    path('admin-panel/holidays/add/', views.holiday_add, name='holiday_add'),
    path('admin-panel/holidays/<int:pk>/delete/', views.holiday_delete, name='holiday_delete'),

    # ==================== FEE REMINDERS ====================
    path('admin-panel/fee-reminders/', views.fee_reminder_log, name='fee_reminder_log'),
    path('admin-panel/fee-reminders/trigger/', views.trigger_fee_reminders, name='trigger_fee_reminders'),

    # ==================== RAZORPAY ====================
    path('pay/<int:student_id>/', views.fee_payment_page, name='fee_payment_page'),
    path('payment/success/', views.payment_success, name='payment_success'),
    path('admin-panel/online-payments/', views.online_payment_list, name='online_payment_list'),

    # ==================== WHATSAPP ====================
    path('whatsapp/webhook/', views.whatsapp_webhook, name='whatsapp_webhook'),
    path('admin-panel/chatbot-log/', views.chatbot_log_view, name='chatbot_log'),

    # ==================== PARENT ACCOUNTS ====================
    path('admin-panel/parent-accounts/', views.parent_accounts_list, name='parent_accounts_list'),
    path('admin-panel/parent-accounts/generate/', views.generate_parent_accounts_bulk, name='generate_parent_accounts'),
    path('admin-panel/parent-accounts/download-excel/', views.download_credentials_excel, name='download_credentials_excel'),
    path('admin-panel/parent-accounts/<int:cred_id>/send/', views.send_credentials_to_parent, name='send_credentials'),
    path('admin-panel/parent-accounts/create/<int:student_id>/', views.parent_account_create_single, name='parent_account_create_single'),

    # ==================== PARENT PORTAL ====================
    path('portal/', views.parent_portal, name='parent_portal'),
]