from django.core.management.base import BaseCommand
from core.models import Classroom
class Command(BaseCommand):
    help='Create 24 standard semester groups, preserving existing rules.'
    def handle(self,*args,**kwargs):
        for course,_ in Classroom.COURSE:
            for semester in range(1,7):
                Classroom.objects.get_or_create(course=course,semester=semester)
        self.stdout.write('Standard semesters ready.')
