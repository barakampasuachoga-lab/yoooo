from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    AttorneyProfile, PracticeArea, FAQ, ClientProfile, Case, CaseUpdate,
    Message, Appointment, BlogPost, LegalTerm, Testimonial, CaseStudy, ChatbotQuery
)
from django.utils.html import format_html
from django.urls import reverse

# Inline models
class FAQInline(admin.TabularInline):
    model = FAQ
    extra = 1
    ordering = ['order']

class CaseUpdateInline(admin.StackedInline):
    model = CaseUpdate
    extra = 0
    readonly_fields = ['created_by', 'created_date']
    fields = ['title', 'content', 'is_visible_to_client', 'created_by', 'created_date']

@admin.register(PracticeArea)
class PracticeAreaAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'get_faq_count']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'description']
    inlines = [FAQInline]
    
    def get_faq_count(self, obj):
        return obj.faqs.count()
    get_faq_count.short_description = 'FAQs'

@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ['case_number', 'client', 'practice_area', 'status', 'created_date']
    list_filter = ['status', 'practice_area', 'created_date']
    search_fields = ['case_number', 'title', 'client__user__username', 'client__user__email']
    readonly_fields = ['created_date', 'updated_date']
    inlines = [CaseUpdateInline]
    fieldsets = (
        ('Case Information', {
            'fields': ('client', 'practice_area', 'case_number', 'title', 'description', 'status')
        }),
        ('Internal Notes', {
            'fields': ('attorney_notes',),
            'classes': ('collapse',)
        }),
        ('Dates', {
            'fields': ('created_date', 'updated_date'),
            'classes': ('collapse',)
        }),
    )
    
    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for instance in instances:
            if not instance.pk:  # New update
                instance.created_by = request.user
            instance.save()
        formset.save_m2m()

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['client_name', 'date', 'time', 'practice_area', 'status', 'created_at']
    list_filter = ['status', 'date', 'practice_area']
    search_fields = ['client_name', 'client_email', 'message']
    date_hierarchy = 'date'
    actions = ['confirm_appointments', 'cancel_appointments']
    
    def confirm_appointments(self, request, queryset):
        updated = queryset.update(status='confirmed')
        self.message_user(request, f'{updated} appointments confirmed.')
    confirm_appointments.short_description = "Confirm selected appointments"
    
    def cancel_appointments(self, request, queryset):
        updated = queryset.update(status='cancelled')
        self.message_user(request, f'{updated} appointments cancelled.')
    cancel_appointments.short_description = "Cancel selected appointments"

@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'published_date', 'is_published']
    list_filter = ['is_published', 'published_date', 'categories']
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ['title', 'content', 'author__username']
    date_hierarchy = 'published_date'

@admin.register(CaseStudy)
class CaseStudyAdmin(admin.ModelAdmin):
    list_display = ['title', 'practice_area', 'client_anonymized', 'date', 'is_published']
    list_filter = ['is_published', 'date', 'practice_area']
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ['title', 'challenge', 'solution', 'outcome']

# Attorney Profile Admin
class AttorneyProfileInline(admin.StackedInline):
    model = AttorneyProfile
    can_delete = False
    verbose_name_plural = 'Attorney Profile'

class UserAdmin(BaseUserAdmin):
    inlines = [AttorneyProfileInline]
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active']
    list_filter = ['is_staff', 'is_active', 'date_joined']

admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# Register remaining models
admin.site.register(ClientProfile)
admin.site.register(Message)
admin.site.register(LegalTerm)
admin.site.register(Testimonial)
admin.site.register(ChatbotQuery)

# Customize admin site header
admin.site.site_header = "M ANANDA & Co. ADVOCATES Admin Portal"
admin.site.site_title = "M ANANDA & Co. ADVOCATES Admin"
admin.site.index_title = "Attorney Dashboard"
