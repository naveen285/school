from .models import SchoolInfo

def school_info(request):
    try:
        return {'school': SchoolInfo.objects.first() or SchoolInfo()}
    except Exception:
        return {'school': SchoolInfo()}
