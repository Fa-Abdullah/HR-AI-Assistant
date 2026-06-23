from django.urls import path
from . import views

urlpatterns = [
    path('candidates/', views.candidate_list, name='candidate-list'),
    path('candidates/<int:pk>/', views.candidate_detail, name='candidate-detail'),
    path('candidates/<int:pk>/update/', views.update_candidate, name='update-candidate'),
    path('candidates/<int:pk>/delete/', views.delete_candidate, name='delete-candidate'),
    path('upload-cv/', views.upload_cv, name='upload-cv'),
    path('jobs/', views.job_create, name='job-create'),
    path('jobs/list/', views.job_list, name='job-list'),
    path('jobs/<int:pk>/', views.job_detail, name='job-detail'),
    path('jobs/<int:pk>/delete/', views.delete_job, name='delete-job'),
    path('jobs/<int:pk>/update/', views.update_job, name='update-job'),
    path('match/<int:candidate_id>/<int:job_id>/', views.candidate_job_match, name='candidate-job-match'),
    path('auto-match/<int:candidate_id>/', views.auto_match_candidate, name='auto-match-candidate'),
    path('auto-match-score/<int:candidate_id>/', views.get_auto_match_score, name='auto-match-score'),
    path('send-whatsapp/', views.send_whatsapp, name='send-whatsapp'),
    path('send-email/', views.send_email, name='send-email'),
]
