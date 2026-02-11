# lawfirm/urls.py
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views  # 👈 Added for LogoutView
from . import views

urlpatterns = [
    # Public pages
    path('', views.home, name='home'),
    path('attorney/profile/', views.attorney_profile, name='attorney_profile'),
    path('services/', views.services_list, name='services_list'),
    path('services/<slug:slug>/', views.service_detail, name='service_detail'),
    path('contact/', views.contact, name='contact'),
    
    # Client Portal
    path('client-portal/login/', views.client_login, name='client_login'),
    path('client-portal/register/', views.client_register, name='client_register'),
    path('client-portal/dashboard/', views.client_dashboard, name='client_dashboard'),
    path('client-portal/case/<int:pk>/', views.case_detail, name='case_detail'),
    
    # ✅ FIXED: Use Django's built-in LogoutView
    path('client-portal/logout/', 
         auth_views.LogoutView.as_view(next_page='home'), 
         name='client_logout'),
    
    # Booking
    path('book-consultation/', views.book_consultation, name='book_consultation'),
    path('booking/confirmation/<int:pk>/', views.booking_confirmation, name='booking_confirmation'),
    path('api/available-times/', views.get_available_times, name='available_times'),
    path('api/calendar-events/', views.calendar_events, name='calendar_events'),
    
    # Resources
    path('resources/blog/', views.blog_list, name='blog_list'),
    path('resources/blog/<slug:slug>/', views.blog_detail, name='blog_detail'),
    path('resources/glossary/', views.glossary, name='glossary'),
    
    # Testimonials
    path('testimonials/', views.testimonials_list, name='testimonials_list'),
    path('testimonials/case-study/<slug:slug>/', views.case_study_detail, name='case_study_detail'),
    
    # Chatbot
    path('api/chatbot/', views.chatbot_response, name='chatbot_response'),
    
    # Attorney-specific (for integration with admin)
    path('attorney/case/<int:case_id>/updates/', views.attorney_case_updates, name='attorney_case_updates'),
]

# Serve media files in DEBUG mode
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)