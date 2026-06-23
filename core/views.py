import os
from django.conf import settings
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.http import JsonResponse

from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status

from .models import Candidate, Job
from .serializers import CandidateSerializer, JobSerializer
from .utils.parser import parse_cv_file, guess_years_experience
from .utils.insights import generate_insights, find_best_job_match

@api_view(['GET'])
def candidate_list(request):
    qs = Candidate.objects.order_by('-created_at')
    return Response(CandidateSerializer(qs, many=True).data)

@api_view(['GET'])
def candidate_detail(request, pk):
    try:
        obj = Candidate.objects.get(pk=pk)
    except Candidate.DoesNotExist:
        return Response({'detail': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
    return Response(CandidateSerializer(obj).data)

@api_view(['DELETE'])
def delete_candidate(request, pk):
    try:
        candidate = Candidate.objects.get(pk=pk)
        candidate.delete()
        return Response({'detail': 'Candidate deleted successfully'}, status=status.HTTP_200_OK)
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
@parser_classes([MultiPartParser, FormParser])
def upload_cv(request):
    file = request.FILES.get('file')
    if not file:
        return Response({'detail': 'file is required'}, status=status.HTTP_400_BAD_REQUEST)

    print(f"📥 Received file: {file.name}, size: {file.size}, type: {file.content_type}")

    with transaction.atomic():
        cand = Candidate.objects.create()
        
        # save file
        filename = default_storage.save(f"cvs/{cand.id}/{file.name}", ContentFile(file.read()))
        cand.cv_file.name = filename
        print(f"💾 File saved: {filename}")

        # parse
        try:
            file_path = os.path.join(settings.MEDIA_ROOT, filename)
            print(f"🔍 Starting CV parsing: {file_path}")
            
            parsed = parse_cv_file(file_path)
            print(f"📊 Parsing results: {parsed}")
            
        except Exception as e:
            print(f"❌ Parsing error: {e}")
            parsed = {}

        # Fill candidate data
        cand.name = parsed.get('name') or f"Candidate {cand.id}"
        cand.position = parsed.get('position') or ''
        cand.email = parsed.get('email') or ''
        cand.phone_number = parsed.get('phone') or ''
        cand.skills = parsed.get('skills') or []
        cand.education = parsed.get('education') or []
        cand.experience = parsed.get('experience') or ''
        cand.summary = parsed.get('summary') or 'CV uploaded successfully.'
        cand.years_experience = parsed.get('years_experience') or 0
        cand.referred_by = ''  # Will be set later in the UI
        cand.current_stage = 'initial'  # Default stage
        
        # Generate basic insights without job comparison
        cand.insights = {
            'score': 0,
            'strengths': ["CV uploaded - No job comparison yet"],
            'weaknesses': ["Select a job to see match analysis"],
            'recommendation': "Uploaded - Please compare with a job"
        }
        
        cand.save()
        print(f"✅ Candidate saved: {cand.name}")

    return Response({'id': cand.id}, status=status.HTTP_201_CREATED)

@api_view(['POST'])
def job_create(request):
    ser = JobSerializer(data=request.data)
    if ser.is_valid():
        ser.save()
        return Response(ser.data, status=status.HTTP_201_CREATED)
    return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def job_list(request):
    jobs = Job.objects.all().order_by('-created_at')
    return Response(JobSerializer(jobs, many=True).data)

@api_view(['GET'])
def job_detail(request, pk):
    try:
        job = Job.objects.get(pk=pk)
        return Response(JobSerializer(job).data)
    except Job.DoesNotExist:
        return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['DELETE'])
def delete_job(request, pk):
    try:
        job = Job.objects.get(pk=pk)
        job.delete()
        return Response({'detail': 'Job deleted successfully'}, status=status.HTTP_200_OK)
    except Job.DoesNotExist:
        return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['PUT'])
def update_job(request, pk):
    try:
        job = Job.objects.get(pk=pk)
    except Job.DoesNotExist:
        return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

    serializer = JobSerializer(job, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['PUT'])
def update_candidate(request, pk):
    try:
        candidate = Candidate.objects.get(pk=pk)
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)

    serializer = CandidateSerializer(candidate, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def candidate_job_match(request, candidate_id, job_id):
    try:
        candidate = Candidate.objects.get(id=candidate_id)
        job = Job.objects.get(id=job_id)
        
        match_insights = generate_insights(
            candidate_skills=candidate.skills,
            candidate_experience=candidate.years_experience,
            candidate_position=candidate.position,
            job_required_skills=job.required_skills,
            job_min_experience=job.min_experience,
            job_title=job.title
        )
        
        return Response({
            'candidate': CandidateSerializer(candidate).data,
            'job': JobSerializer(job).data,
            'match_analysis': match_insights
        })
        
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)
    except Job.DoesNotExist:
        return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def auto_match_candidate(request, candidate_id):
    """
    Automatically find the best job match for a candidate
    """
    try:
        candidate = Candidate.objects.get(id=candidate_id)
        jobs = Job.objects.all()
        
        best_job, best_score = find_best_job_match(candidate, jobs)
        
        if best_job:
            match_insights = generate_insights(
                candidate_skills=candidate.skills,
                candidate_experience=candidate.years_experience,
                candidate_position=candidate.position,
                job_required_skills=best_job.required_skills,
                job_min_experience=best_job.min_experience,
                job_title=best_job.title
            )
            
            return Response({
                'candidate': CandidateSerializer(candidate).data,
                'best_job': JobSerializer(best_job).data,
                'match_score': best_score,
                'match_analysis': match_insights,
                'message': f'Best match found: {best_job.title}'
            })
        else:
            return Response({
                'candidate': CandidateSerializer(candidate).data,
                'best_job': None,
                'match_score': 0,
                'message': 'No suitable job matches found'
            })
            
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def get_auto_match_score(request, candidate_id):
    """
    Get auto-match score for candidate without full comparison
    """
    try:
        candidate = Candidate.objects.get(id=candidate_id)
        jobs = Job.objects.all()
        
        best_job, best_score = find_best_job_match(candidate, jobs)
        
        return Response({
            'best_score': best_score,
            'best_job_id': best_job.id if best_job else None,
            'best_job_title': best_job.title if best_job else None
        })
        
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def send_whatsapp(request):
    candidate_id = request.data.get('candidate_id')
    message = request.data.get('message')
    
    if not candidate_id or not message:
        return Response({'detail': 'candidate_id and message required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        candidate = Candidate.objects.get(id=candidate_id)
        if not candidate.phone_number:
            return Response({'detail': 'Candidate has no phone number'}, status=status.HTTP_400_BAD_REQUEST)
        
        # تنظيف رقم الهاتف
        phone = candidate.phone_number.replace(' ', '').replace('-', '').replace('+', '')
        
        # إنشاء رابط واتساب
        whatsapp_url = f"https://wa.me/{phone}?text={message}"
        
        return Response({
            'whatsapp_url': whatsapp_url,
            'phone': candidate.phone_number,
            'message': 'WhatsApp link generated successfully'
        }, status=status.HTTP_200_OK)
        
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def send_email(request):
    candidate_id = request.data.get('candidate_id')
    subject = request.data.get('subject', 'Job Application Update')
    message = request.data.get('message')
    
    if not candidate_id or not message:
        return Response({'detail': 'candidate_id and message required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        candidate = Candidate.objects.get(id=candidate_id)
        if not candidate.email:
            return Response({'detail': 'Candidate has no email address'}, status=status.HTTP_400_BAD_REQUEST)
        
        # في البيئة الحقيقية، هتحتاج إعدادات email
        # send_mail(
        #     subject,
        #     message,
        #     'noreply@enppi.com',
        #     [candidate.email],
        #     fail_silently=False,
        # )
        
        # حالياً بنرجع رسالة تجريبية
        return Response({
            'success': True,
            'email': candidate.email,
            'subject': subject,
            'message': 'Email would be sent in production environment'
        }, status=status.HTTP_200_OK)
        
    except Candidate.DoesNotExist:
        return Response({'detail': 'Candidate not found'}, status=status.HTTP_404_NOT_FOUND)
