from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Classroom,Profile,AcademicRecord
from .prediction import forecast

class AccessTests(TestCase):
    def setUp(self):
        self.a=Classroom.objects.create(course='BCA',semester=3)
        self.b=Classroom.objects.create(course='BCom',semester=3)
        def user(name,role,cls,approved=True,child=None):
            u=User.objects.create_user(name,password='testing-only-password')
            Profile.objects.create(user=u,role=role,classroom=cls,approved=approved,child=child)
            return u
        self.t=user('teacher','teacher',self.a)
        self.s=user('student','student',self.a)
        self.other=user('other','student',self.b)
        self.p=user('parent','parent',self.a,child=self.s)
        self.pending=user('pending','student',self.a,False)
    def test_cross_class_access(self):
        self.client.force_login(self.t)
        self.assertEqual(self.client.get(reverse('edit_record',args=[self.other.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('edit_record',args=[self.s.pk])).status_code,200)
    def test_parent_cannot_edit(self):
        self.client.force_login(self.p)
        self.assertEqual(self.client.get(reverse('edit_record',args=[self.s.pk])).status_code,403)
    def test_pending(self):
        self.client.force_login(self.pending)
        self.assertContains(self.client.get(reverse('dashboard')),'Approval pending')
    def test_teacher_approval(self):
        self.client.force_login(self.t)
        self.client.post(reverse('approve',args=[self.pending.profile.pk]))
        self.pending.profile.refresh_from_db()
        self.assertTrue(self.pending.profile.approved)
    def test_invalid_attendance(self):
        self.client.force_login(self.t)
        self.client.post(reverse('edit_record',args=[self.s.pk]),{'conducted':40,'attended':41,'internal':20,'assignment':12})
        self.assertFalse(AcademicRecord.objects.filter(student=self.s).exists())
    def test_forecast(self):
        self.assertEqual(forecast(80,50,120,75,65)['needed'],40)
    def test_dashboards(self):
        for user in (self.t,self.s,self.p):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse('dashboard')).status_code,200)

    def test_simple_student_registration(self):
        response=self.client.post(reverse('register'), {'role':'student','first_name':'New Student','username':'newstudent','classroom':self.a.pk,'password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,302)
        profile=Profile.objects.get(user__username='newstudent')
        self.assertEqual(profile.classroom,self.a)
        self.assertFalse(profile.approved)
    def test_parent_class_auto_selected(self):
        response=self.client.post(reverse('register'), {'role':'parent','first_name':'New Parent','username':'newparent','child_username':self.s.username,'password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,302)
        profile=Profile.objects.get(user__username='newparent')
        self.assertEqual(profile.classroom,self.a)
        self.assertEqual(profile.child,self.s)
        self.assertFalse(profile.approved)
    def test_teacher_requires_class(self):
        response=self.client.post(reverse('register'), {'role':'teacher','first_name':'New Teacher','username':'newteacher','password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,200)
        self.assertFalse(User.objects.filter(username='newteacher').exists())
    def test_parent_requires_valid_student(self):
        response=self.client.post(reverse('register'), {'role':'parent','first_name':'New Parent','username':'badparent','child_username':self.t.username,'password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,200)
        self.assertFalse(User.objects.filter(username='badparent').exists())
