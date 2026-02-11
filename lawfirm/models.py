from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse
from django.db.models import TextField as RichTextField  # Install django-ckeditor for rich text

class AttorneyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, limit_choices_to={'is_staff': True})
    bio = RichTextField()
    expertise = models.TextField(help_text="Comma-separated areas of expertise")
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    photo = models.ImageField(upload_to='attorneys/', default='attorneys/default.jpg')
    years_experience = models.PositiveIntegerField()
    education = models.TextField()
    bar_admission = models.CharField(max_length=100)
    
    def get_expertise_list(self):
        return [x.strip() for x in self.expertise.split(',')]
    
    def __str__(self):
        return f"{self.user.get_full_name()} - Attorney Profile"

class PracticeArea(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = RichTextField()
    process_overview = RichTextField(help_text="Step-by-step process description")
    icon = models.CharField(max_length=50, default='fas fa-gavel')  # Font Awesome icon class
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = "Practice Areas"
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('service_detail', kwargs={'slug': self.slug})

class FAQ(models.Model):
    practice_area = models.ForeignKey(PracticeArea, on_delete=models.CASCADE, related_name='faqs')
    question = models.CharField(max_length=255)
    answer = RichTextField()
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order', 'question']
    
    def __str__(self):
        return f"{self.practice_area.name} - {self.question}"

class ClientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, limit_choices_to={'is_staff': False})
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    date_joined = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Client: {self.user.get_full_name()}"

class Case(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('pending', 'Pending'),
        ('closed', 'Closed'),
        ('won', 'Won'),
        ('lost', 'Lost'),
    ]
    
    client = models.ForeignKey(ClientProfile, on_delete=models.CASCADE, related_name='cases')
    practice_area = models.ForeignKey(PracticeArea, on_delete=models.SET_NULL, null=True)
    case_number = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=200)
    description = RichTextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    attorney_notes = RichTextField(blank=True, help_text="Internal notes visible only to attorney")
    
    class Meta:
        ordering = ['-created_date']
    
    def __str__(self):
        return f"{self.case_number} - {self.title}"
    
    def get_absolute_url(self):
        return reverse('case_detail', kwargs={'pk': self.pk})

class CaseUpdate(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='updates')
    title = models.CharField(max_length=200)
    content = RichTextField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)  # Attorney creating update
    created_date = models.DateTimeField(auto_now_add=True)
    is_visible_to_client = models.BooleanField(default=True, help_text="Uncheck to hide from client portal")
    
    class Meta:
        ordering = ['-created_date']
    
    def __str__(self):
        return f"Update for {self.case.case_number} - {self.title}"

class Message(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    subject = models.CharField(max_length=200)
    body = RichTextField()
    sent_date = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-sent_date']
    
    def __str__(self):
        return f"{self.sender} to {self.recipient} - {self.subject}"

class Appointment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Confirmation'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    client_name = models.CharField(max_length=100)
    client_email = models.EmailField()
    client_phone = models.CharField(max_length=20, blank=True)
    practice_area = models.ForeignKey(PracticeArea, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField()
    time = models.TimeField()
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    attorney = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, limit_choices_to={'is_staff': True})
    
    class Meta:
        ordering = ['date', 'time']
        unique_together = ['date', 'time']  # Prevent double-booking same slot
    
    def __str__(self):
        return f"{self.client_name} - {self.date} {self.time}"

class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'is_staff': True})
    content = RichTextField()
    excerpt = models.TextField(max_length=300, blank=True)
    featured_image = models.ImageField(upload_to='blog/', blank=True)
    categories = models.ManyToManyField(PracticeArea, blank=True)
    published_date = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-published_date']
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('blog_detail', kwargs={'slug': self.slug})

class LegalTerm(models.Model):
    term = models.CharField(max_length=100, unique=True)
    definition = RichTextField()
    related_terms = models.ManyToManyField('self', blank=True)
    
    class Meta:
        ordering = ['term']
        verbose_name = "Legal Term"
        verbose_name_plural = "Legal Glossary"
    
    def __str__(self):
        return self.term

class Testimonial(models.Model):
    client_name = models.CharField(max_length=100)
    case_type = models.CharField(max_length=100)
    testimonial = RichTextField()
    rating = models.PositiveIntegerField(default=5, choices=[(i, i) for i in range(1, 6)])
    date = models.DateField(default=timezone.now)
    is_featured = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.client_name} - {self.case_type}"

class CaseStudy(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    practice_area = models.ForeignKey(PracticeArea, on_delete=models.CASCADE)
    challenge = RichTextField()
    solution = RichTextField()
    outcome = RichTextField()
    client_anonymized = models.CharField(max_length=100, help_text="Anonymous client identifier")
    date = models.DateField(default=timezone.now)
    is_published = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('case_study_detail', kwargs={'slug': self.slug})

class ChatbotQuery(models.Model):
    query = models.TextField()
    response = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    def __str__(self):
        return f"Query: {self.query[:50]}..."
