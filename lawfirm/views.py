from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login, logout
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from datetime import datetime, timedelta
from .models import (
    AttorneyProfile, PracticeArea, Case, CaseUpdate, Message, 
    Appointment, BlogPost, LegalTerm, Testimonial, CaseStudy
)
from .forms import (
    ClientRegistrationForm, ClientLoginForm, ConsultationForm, 
    CaseUpdateForm, MessageForm, ContactForm
)
from django.contrib.auth.models import User

# Helper function to check if user is client
def is_client(user):
    return not user.is_staff and user.is_authenticated

# Helper function to check if user is attorney (staff)
def is_attorney(user):
    return user.is_staff and user.is_authenticated

def home(request):
    practice_areas = PracticeArea.objects.all()[:6]
    testimonials = Testimonial.objects.filter(is_featured=True)[:3]
    latest_blog = BlogPost.objects.filter(is_published=True).order_by('-published_date')[:3]
    attorney = AttorneyProfile.objects.first()
    
    context = {
        'practice_areas': practice_areas,
        'testimonials': testimonials,
        'latest_blog': latest_blog,
        'attorney': attorney,
    }
    return render(request, 'home.html', context)

def attorney_profile(request):
    attorney = get_object_or_404(AttorneyProfile, pk=1)  # Assuming single attorney
    practice_areas = PracticeArea.objects.all()
    return render(request, 'attorney/profile.html', {
        'attorney': attorney,
        'practice_areas': practice_areas
    })

def services_list(request):
    practice_areas = PracticeArea.objects.all()
    return render(request, 'services/list.html', {'practice_areas': practice_areas})

def service_detail(request, slug):
    practice_area = get_object_or_404(PracticeArea, slug=slug)
    faqs = practice_area.faqs.all()
    related_cases = CaseStudy.objects.filter(
        practice_area=practice_area, 
        is_published=True
    ).order_by('-date')[:3]
    
    return render(request, 'services/detail.html', {
        'practice_area': practice_area,
        'faqs': faqs,
        'related_cases': related_cases
    })

# Client Portal Views
def client_login(request):
    if request.user.is_authenticated and not request.user.is_staff:
        return redirect('client_dashboard')
    
    if request.method == 'POST':
        form = ClientLoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            # Verify this is a client account (not staff)
            if not user.is_staff:
                login(request, user)
                messages.success(request, f"Welcome back, {user.get_full_name()}!")
                return redirect('client_dashboard')
            else:
                messages.error(request, "Attorney accounts must use the admin portal.")
    else:
        form = ClientLoginForm()
    
    return render(request, 'client_portal/login.html', {'form': form})

def client_register(request):
    if request.method == 'POST':
        form = ClientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Account created successfully! Please login.")
            return redirect('client_login')
    else:
        form = ClientRegistrationForm()
    
    return render(request, 'client_portal/register.html', {'form': form})

@login_required
@user_passes_test(is_client)
def client_dashboard(request):
    client_profile = get_object_or_404(ClientProfile, user=request.user)
    cases = Case.objects.filter(client=client_profile).order_by('-created_date')
    upcoming_appointments = Appointment.objects.filter(
        Q(client_email=request.user.email) | Q(status='confirmed'),
        date__gte=timezone.now().date()
    ).order_by('date', 'time')[:3]
    
    # Get unread messages
    unread_count = Message.objects.filter(
        recipient=request.user,
        read=False
    ).count()
    
    context = {
        'client': client_profile,
        'cases': cases,
        'upcoming_appointments': upcoming_appointments,
        'unread_count': unread_count,
    }
    return render(request, 'client_portal/dashboard.html', context)

@login_required
@user_passes_test(is_client)
def case_detail(request, pk):
    client_profile = get_object_or_404(ClientProfile, user=request.user)
    case = get_object_or_404(Case, pk=pk, client=client_profile)
    updates = case.updates.filter(is_visible_to_client=True).order_by('-created_date')
    messages = Message.objects.filter(case=case).order_by('-sent_date')
    
    # Mark messages as read
    Message.objects.filter(
        case=case, 
        recipient=request.user, 
        read=False
    ).update(read=True)
    
    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.case = case
            message.sender = request.user
            # Get attorney user (first staff user)
            attorney_user = User.objects.filter(is_staff=True).first()
            message.recipient = attorney_user
            message.save()
            messages.success(request, "Message sent to your attorney!")
            return redirect('case_detail', pk=pk)
    else:
        form = MessageForm()
    
    return render(request, 'client_portal/case_detail.html', {
        'case': case,
        'updates': updates,
        'messages': messages,
        'form': form
    })

# Booking Views
def book_consultation(request):
    if request.method == 'POST':
        form = ConsultationForm(request.POST)
        if form.is_valid():
            appointment = form.save()
            messages.success(
                request, 
                "Consultation request submitted successfully! We'll confirm your appointment shortly."
            )
            return redirect('booking_confirmation', pk=appointment.pk)
    else:
        form = ConsultationForm()
    
    # Get available dates (next 30 days)
    today = timezone.now().date()
    available_dates = []
    for i in range(30):
        date = today + timedelta(days=i)
        # Check if there are available slots (simplified)
        appointments_count = Appointment.objects.filter(date=date).count()
        if appointments_count < 5:  # Max 5 appointments per day
            available_dates.append(date.isoformat())
    
    return render(request, 'booking/consultation.html', {
        'form': form,
        'available_dates': available_dates
    })

def get_available_times(request):
    """AJAX view to get available times for a selected date"""
    date_str = request.GET.get('date')
    if not date_str:
        return JsonResponse({'error': 'No date provided'}, status=400)
    
    try:
        date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
    
    # Business hours: 9 AM to 5 PM, excluding lunch 12-1 PM
    all_slots = [
        "09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"
    ]
    
    # Get booked times for this date
    booked_times = Appointment.objects.filter(
        date=date,
        status__in=['pending', 'confirmed']
    ).values_list('time', flat=True)
    
    # Convert booked times to strings for comparison
    booked_strings = [t.strftime('%H:%M') for t in booked_times]
    
    # Filter available slots
    available_slots = [
        slot for slot in all_slots 
        if slot not in booked_strings
    ]
    
    return JsonResponse({'available_times': available_slots})

# Resources Views
def blog_list(request):
    posts = BlogPost.objects.filter(is_published=True).order_by('-published_date')
    paginator = Paginator(posts, 9)  # 9 posts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get popular topics (practice areas with most posts)
    popular_topics = PracticeArea.objects.annotate(
        post_count=models.Count('blogpost')
    ).filter(post_count__gt=0).order_by('-post_count')[:5]
    
    return render(request, 'resources/blog.html', {
        'page_obj': page_obj,
        'popular_topics': popular_topics
    })

def blog_detail(request, slug):
    post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    related_posts = BlogPost.objects.filter(
        categories__in=post.categories.all(),
        is_published=True
    ).exclude(pk=post.pk).distinct()[:3]
    
    return render(request, 'resources/article_detail.html', {
        'post': post,
        'related_posts': related_posts
    })

def glossary(request):
    terms = LegalTerm.objects.all().order_by('term')
    paginator = Paginator(terms, 20)  # 20 terms per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'resources/glossary.html', {'page_obj': page_obj})

# Testimonials Views
def testimonials_list(request):
    testimonials = Testimonial.objects.all().order_by('-date')
    case_studies = CaseStudy.objects.filter(is_published=True).order_by('-date')[:6]
    
    return render(request, 'testimonials/list.html', {
        'testimonials': testimonials,
        'case_studies': case_studies
    })

def case_study_detail(request, slug):
    case_study = get_object_or_404(CaseStudy, slug=slug, is_published=True)
    related_cases = CaseStudy.objects.filter(
        practice_area=case_study.practice_area,
        is_published=True
    ).exclude(pk=case_study.pk)[:3]
    
    return render(request, 'testimonials/case_study.html', {
        'case_study': case_study,
        'related_cases': related_cases
    })

# Contact View
def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            # In production: send email to firm
            messages.success(request, "Thank you for contacting us! We'll respond shortly.")
            return redirect('contact')
    else:
        form = ContactForm()
    
    attorney = AttorneyProfile.objects.first()
    return render(request, 'contact.html', {
        'form': form,
        'attorney': attorney
    })

# Chatbot Views
def chatbot_response(request):
    """Simple rule-based chatbot responses"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    user_query = request.POST.get('query', '').lower().strip()
    
    # Basic keyword matching responses
    responses = {
        'hours': "Our office hours are Monday to Friday, 8:30 AM to 5:00 PM EAT. We offer weekend consultations by appointment.",
        'consultation': "We offer free initial consultations for most case types. You can book online through our website or call our office.",
        'fees': "Our fee structure varies by case type. We offer contingency fees for personal injury cases, hourly rates for business matters, and flat fees for document preparation. We'll discuss fees during your consultation.",
        'contact': "You can reach us at +254 20 1234567, email info@manandaadvocates.co.ke, or visit our office at 123 Justice Avenue, Nairobi.",
        'emergency': "For urgent legal matters requiring immediate attention, please call our office directly at +254 700 123456. For life-threatening emergencies, contact local authorities first.",
        'divorce': "We handle divorce and family law matters including child custody, support, and property division. Our approach focuses on amicable resolutions where possible.",
        'injury': "We represent clients in personal injury cases including car accidents, medical malpractice, and workplace injuries. We work on contingency basis - you pay nothing unless we win.",
        'business': "Our business law services include entity formation, contracts, employment law, and dispute resolution. We help businesses of all sizes navigate legal challenges.",
        'immigration': "We assist with visa applications, work permits, citizenship applications, and deportation defense. Our team stays updated on changing immigration policies.",
        'criminal': "We provide vigorous defense for criminal charges including DUI, theft, assault, and drug offenses. We protect your rights at every stage of the legal process."
    }
    
    # Find best match
    response = "I'm still learning about legal topics. For specific advice, please schedule a consultation with our attorneys. How can I help you today?"
    for keyword, reply in responses.items():
        if keyword in user_query:
            response = reply
            break
    
    # Save query for attorney review
    ChatbotQuery.objects.create(
        query=user_query,
        response=response,
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    return JsonResponse({'response': response})

# Booking confirmation
def booking_confirmation(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    return render(request, 'booking/confirmation.html', {'appointment': appointment})

# Attorney-specific views (simplified)
@login_required
@user_passes_test(is_attorney)
def attorney_case_updates(request, case_id):
    case = get_object_or_404(Case, pk=case_id)
    if request.method == 'POST':
        form = CaseUpdateForm(request.POST)
        if form.is_valid():
            update = form.save(commit=False)
            update.case = case
            update.created_by = request.user
            update.save()
            messages.success(request, "Case update added successfully!")
            return redirect('admin:lawfirm_case_change', case_id)  # Redirect to admin
    else:
        form = CaseUpdateForm()
    
    return render(request, 'attorney/case_updates.html', {
        'case': case,
        'form': form
    })

# Calendar data for frontend
def calendar_events(request):
    """Return appointments as JSON for calendar display"""
    start = request.GET.get('start')
    end = request.GET.get('end')
    
    appointments = Appointment.objects.filter(
        date__range=[start, end],
        status__in=['confirmed', 'completed']
    ).values('id', 'client_name', 'date', 'time', 'practice_area__name', 'status')
    
    events = []
    for appt in appointments:
        events.append({
            'id': appt['id'],
            'title': f"{appt['client_name']} - {appt['practice_area__name'] or 'Consultation'}",
            'start': f"{appt['date']}T{appt['time']}",
            'backgroundColor': '#29AB87' if appt['status'] == 'confirmed' else '#001F3F',
            'borderColor': '#1a7a5e' if appt['status'] == 'confirmed' else '#000a14',
            'extendedProps': {
                'status': appt['status']
            }
        })
    
    return JsonResponse(events, safe=False)
