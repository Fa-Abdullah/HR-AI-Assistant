from rest_framework import serializers
from .models import Candidate, Job

class CandidateSerializer(serializers.ModelSerializer):
    skills = serializers.ListField(child=serializers.CharField(), allow_empty=True, required=False)
    education = serializers.ListField(child=serializers.CharField(), allow_empty=True, required=False)
    insights = serializers.JSONField(required=False)
    current_stage_display = serializers.CharField(source='get_current_stage_display', read_only=True)
    class Meta:
        model = Candidate
        fields = ['id','name','position','email','phone_number','skills','education','experience','summary','insights','cv_file','years_experience','referred_by','current_stage','current_stage_display','created_at']

class JobSerializer(serializers.ModelSerializer):
    required_skills = serializers.ListField(child=serializers.CharField(), allow_empty=True, required=False)
    class Meta:
        model = Job
        fields = ['id','title','department','description','required_skills','min_experience','education_level','created_at']
