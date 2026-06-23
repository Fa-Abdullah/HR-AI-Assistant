from django.db import models

def cv_upload_path(instance, filename):
    return f"cvs/{instance.id or 'new'}/{filename}"

class Candidate(models.Model):
    STAGE_CHOICES = [
        ('initial', 'Initial'),
        ('hr_interview_pending', 'HR Interview - Pending'),
        ('hr_interview_passed', 'HR Interview - Passed'),
        ('hr_interview_failed', 'HR Interview - Failed'),
        ('technical_interview_pending', 'Technical Interview - Pending'),
        ('technical_interview_passed', 'Technical Interview - Passed'),
        ('technical_interview_failed', 'Technical Interview - Failed'),
        ('final_interview_pending', 'Final Interview - Pending'),
        ('final_interview_passed', 'Final Interview - Passed'),
        ('final_interview_failed', 'Final Interview - Failed'),
        ('offer_pending', 'Offer - Pending'),
        ('offer_accepted', 'Offer - Accepted'),
        ('offer_rejected', 'Offer - Rejected'),
        ('hired', 'Hired'),
        ('rejected', 'Rejected'),
    ]

    name = models.CharField(max_length=255, blank=True, null=True)
    position = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone_number = models.CharField(max_length=50, blank=True, null=True)
    skills = models.JSONField(default=list, blank=True)          # e.g. ["AutoCAD","HVAC"]
    education = models.JSONField(default=list, blank=True)       # e.g. ["B.Sc ....","..."]
    experience = models.TextField(blank=True, null=True)         # multiline text
    summary = models.TextField(blank=True, null=True)
    insights = models.JSONField(default=dict, blank=True)        # {"score":87,"strengths":[...],...}
    years_experience = models.IntegerField(default=0)
    cv_file = models.FileField(upload_to=cv_upload_path, blank=True, null=True)
    referred_by = models.CharField(max_length=255, blank=True, null=True)  # Who referred this candidate
    current_stage = models.CharField(max_length=50, choices=STAGE_CHOICES, default='initial')  # Current hiring stage
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name or f"Candidate {self.pk}"

class Job(models.Model):
    title = models.CharField(max_length=255)
    department = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField()
    required_skills = models.JSONField(default=list, blank=True)
    min_experience = models.IntegerField(default=0)
    education_level = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
