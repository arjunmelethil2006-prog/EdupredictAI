import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.db import transaction
from core.models import Classroom, Profile, AcademicRecord, Intervention
class Command(BaseCommand):
    help='Seed fictional classroom and user records for local demonstration.'
    @transaction.atomic
    def handle(self,*args,**kwargs):
        password=os.getenv('DEMO_PASSWORD')
        if not password or len(password)<10: raise CommandError('Set DEMO_PASSWORD (10+ characters) first.')
        c,_=Classroom.objects.get_or_create(course='BCA',semester=3)
        for course in ['BCom','BSc Computer Science']:
            Classroom.objects.get_or_create(course=course,semester=3)
        def make(username,name,role,child=None):
            u,created=User.objects.get_or_create(username=username,defaults={'first_name':name})
            if not created: raise CommandError(f'{username} already exists; use a fresh demo database.')
            u.set_password(password); u.save()
            if role=='admin': u.is_superuser=u.is_staff=True;u.save()
            else: Profile.objects.create(user=u,role=role,classroom=c,approved=True,child=child)
            return u
        make('demo_admin','Administrator','admin'); t=make('demo_teacher','Sneha','teacher'); s=make('demo_student','Aarav','student'); make('demo_parent','Ravi','parent',s)
        AcademicRecord.objects.create(student=s,conducted=80,attended=68,internal=29,assignment=18)
        for i,(att,internal,assignment) in enumerate([(42,12,11),(57,22,16),(75,34,19)],1):
            u=make(f'demo_student{i}',f'Student {i}','student');AcademicRecord.objects.create(student=u,conducted=80,attended=att,internal=internal,assignment=assignment)
        Intervention.objects.create(student=s,teacher=t,message='Keep attending regularly and submit assignments on time.')
        self.stdout.write(self.style.SUCCESS('Demo accounts created. All use DEMO_PASSWORD.'))
