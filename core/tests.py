from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Classroom,Profile,AcademicRecord,AcademicSnapshot,ClassEvent
from .prediction import forecast

class AccessTests(TestCase):
    def setUp(self):
        self.a=Classroom.objects.create(course='BCA',semester=3)
        self.b=Classroom.objects.create(course='BCom',semester=3)
        def user(name,role,cls,approved=True,child=None):
            u=User.objects.create_user(name,email=name+'@example.com',password='testing-only-password')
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
        response=self.client.post(reverse('register'), {'role':'student','first_name':'New Student','email':'newstudent@example.com','classroom':self.a.pk,'password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,302)
        profile=Profile.objects.get(user__email='newstudent@example.com')
        self.assertEqual(profile.classroom,self.a)
        self.assertFalse(profile.approved)
    def test_parent_class_auto_selected(self):
        response=self.client.post(reverse('register'), {'role':'parent','first_name':'New Parent','email':'newparent@example.com','child_email':self.s.email,'password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,302)
        profile=Profile.objects.get(user__email='newparent@example.com')
        self.assertEqual(profile.classroom,self.a)
        self.assertEqual(profile.child,self.s)
        self.assertFalse(profile.approved)
    def test_teacher_requires_class(self):
        response=self.client.post(reverse('register'), {'role':'teacher','first_name':'New Teacher','email':'newteacher@example.com','password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,200)
        self.assertFalse(User.objects.filter(email='newteacher@example.com').exists())
    def test_parent_requires_valid_student(self):
        response=self.client.post(reverse('register'), {'role':'parent','first_name':'New Parent','email':'badparent@example.com','child_email':self.t.email,'password1':'Long-Unusual!5821','password2':'Long-Unusual!5821'})
        self.assertEqual(response.status_code,200)
        self.assertFalse(User.objects.filter(email='badparent@example.com').exists())

    def test_email_login(self):
        response=self.client.post(reverse('login'),{'username':self.s.email.upper(),'password':'testing-only-password'})
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.client.session.get('_auth_user_id'),str(self.s.pk))
    def test_seed_semesters(self):
        from django.core.management import call_command
        call_command('seed_semesters')
        call_command('seed_semesters')
        self.assertEqual(Classroom.objects.count(),24)
        self.assertEqual(str(Classroom.objects.get(course='BSc Computer Science',semester=6)),'CS6')

    def test_record_update_creates_history(self):
        self.client.force_login(self.t)
        response=self.client.post(reverse('edit_record',args=[self.s.pk]),{'conducted':40,'attended':32,'internal':30,'assignment':15})
        self.assertEqual(response.status_code,302)
        self.assertEqual(AcademicSnapshot.objects.filter(student=self.s,recorded_by=self.t).count(),1)
        response=self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['chart']['attendance'],[80.0])
    def test_reports_are_scoped(self):
        self.client.force_login(self.t)
        self.s.first_name='Visible student';self.s.save()
        self.other.first_name='Private student';self.other.save()
        response=self.client.get(reverse('report'))
        self.assertContains(response,'Visible student')
        self.assertNotContains(response,'Private student')
    def test_event_permissions(self):
        self.client.force_login(self.t)
        response=self.client.post(reverse('events'),{'title':'Maths internal exam','kind':'exam','due_date':'2027-01-10'})
        self.assertEqual(response.status_code,302)
        event=ClassEvent.objects.get(title='Maths internal exam')
        self.assertEqual(event.classroom,self.a)
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse('events')),'Maths internal exam')
        self.client.force_login(self.p)
        self.assertContains(self.client.get(reverse('events')),'Maths internal exam')
        self.assertEqual(self.client.post(reverse('delete_event',args=[event.pk])).status_code,403)
    def test_admin_dashboard_and_teacher_directory(self):
        admin=User.objects.create_superuser('admin',email='admin@example.com',password='testing-only-password')
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse('dashboard')).status_code,200)
        self.assertEqual(self.client.get(reverse('teachers')).status_code,200)
        self.client.force_login(self.s)
        self.assertEqual(self.client.get(reverse('teachers')).status_code,403)

    def test_batch_prediction_and_pagination(self):
        from unittest.mock import patch
        from .prediction import load_model, predict_many
        admin=User.objects.create_superuser('batchadmin',email='batch@example.com',password='testing-only-password')
        users=User.objects.bulk_create([User(username=f'demo_load_{i}',first_name=f'Demo Load {i:04d}',password='!',is_active=False) for i in range(1000)])
        Profile.objects.bulk_create([Profile(user=u,role='student',classroom=self.a,approved=True) for u in users])
        AcademicRecord.objects.bulk_create([AcademicRecord(student=u,conducted=100,attended=70,internal=25,assignment=15) for u in users])
        model=load_model()
        with patch.object(model,'predict_proba',wraps=model.predict_proba) as inference:
            self.client.force_login(admin)
            response=self.client.get(reverse('dashboard'))
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.context['scored'],1000)
            self.assertEqual(len(response.context['rows']),50)
            self.assertEqual(inference.call_count,1)
        response=self.client.get(reverse('dashboard'),{'q':'Demo Load 0999'})
        self.assertEqual(len(response.context['rows']),1)
        self.assertEqual(response.context['rows'][0]['student'].first_name,'Demo Load 0999')
        response=self.client.get(reverse('dashboard'),{'page':2})
        self.assertEqual(response.context['page_obj'].number,2)
