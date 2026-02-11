from .models import PracticeArea

def global_context(request):
    """Add global context variables to all templates"""
    practice_areas = PracticeArea.objects.all().order_by('name')
    
    return {
        'practice_areas': practice_areas,
        'site_name': 'M ANANDA & Co. ADVOCATES',
        'current_year': 2026,  # Update dynamically in production
        'phone_number': '+254 20 1234567',
        'emergency_number': '+254 700 123456',
        'email': 'info@manandaadvocates.co.ke',
        'address': '123 Justice Avenue, Nairobi, Kenya'
    }