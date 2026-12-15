import hashlib
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import Classroom, Profile, AcademicRecord, Intervention, ClassEvent

class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(label='Email ID', max_length=254, widget=forms.EmailInput(attrs={'autocomplete':'email','autofocus':True}))
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].max_length = 254
        self.fields['username'].widget.attrs['maxlength'] = 254
    def clean(self):
        email = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        if email and password:
            matches = list(User.objects.filter(email__iexact=email)[:2])
            if len(matches) == 1:
                self.user_cache = authenticate(self.request, username=matches[0].username, password=password)
            else:
                User().set_password(password)
                self.user_cache = None
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data

class RegistrationForm(forms.Form):
    role = forms.ChoiceField(choices=[('', 'Choose your role')] + Profile.ROLES)
    first_name = forms.CharField(max_length=150, label='Full name')
    email = forms.EmailField(max_length=254, label='Email ID')
    classroom = forms.ModelChoiceField(queryset=Classroom.objects.filter(semester__range=(1,6),course__in=[x[0] for x in Classroom.COURSE]), required=False, label='Semester', empty_label='Choose your semester')
    child_email = forms.EmailField(required=False, label="Child's email ID")
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}), strip=False)
    password2 = forms.CharField(label='Confirm password', widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}), strip=False)
    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account already uses this email.')
        return email
    def clean(self):
        data=super().clean()
        selected=data.get('role')
        if selected=='parent':
            matches=list(User.objects.select_related('profile__classroom').filter(email__iexact=data.get('child_email',''),profile__role='student')[:2])
            if len(matches)!=1:
                self.add_error('child_email','Enter your child’s registered email ID.')
            else:
                data['child']=matches[0]
                data['classroom']=matches[0].profile.classroom
        elif selected in ('teacher','student'):
            if not data.get('classroom'):
                self.add_error('classroom','Choose your semester.')
            if data.get('child_email'):
                self.add_error('child_email','Only parents should enter a child email.')
        p=data.get('password1')
        if p and data.get('password2'):
            if p!=data['password2']:
                self.add_error('password2','Passwords do not match.')
            else:
                try:
                    validate_password(p,User(email=data.get('email',''),first_name=data.get('first_name','')))
                except ValidationError as exc:
                    self.add_error('password1',exc)
        return data
    def save(self):
        d=self.cleaned_data
        email=d['email']
        return User.objects.create_user(username='email_'+hashlib.sha256(email.encode()).hexdigest(),email=email,first_name=d['first_name'],password=d['password1'])

class AcademicForm(forms.ModelForm):
    class Meta:
        model=AcademicRecord
        fields=['conducted','attended','internal','assignment']
        labels={'conducted':'Classes conducted (cumulative)','attended':'Classes attended (cumulative)','internal':'Internal marks / 40','assignment':'Assignment marks / 20'}

class ClassroomForm(forms.ModelForm):
    class Meta:
        model=Classroom
        fields=['course','semester','planned_classes','target','condonation_min']
        labels={'target':'Regular attendance minimum (%)','condonation_min':'Condonation minimum (%)','planned_classes':'Total planned classes'}

class RuleForm(ClassroomForm):
    class Meta(ClassroomForm.Meta): fields=['planned_classes','target','condonation_min']

class InterventionForm(forms.ModelForm):
    class Meta:
        model=Intervention
        fields=['message']
        widgets={'message':forms.Textarea(attrs={'rows':3,'placeholder':'Share a supportive academic action plan…'})}

class EventForm(forms.ModelForm):
    class Meta:
        model=ClassEvent
        fields=['title','kind','due_date']
        widgets={'due_date':forms.DateInput(attrs={'type':'date'})}

class ProfileForm(forms.ModelForm):
    class Meta:
        model=User
        fields=['first_name']
        labels={'first_name':'Full name'}

class AttendanceForm(AcademicForm):
    class Meta(AcademicForm.Meta):
        fields=['conducted','attended']

class MarksForm(AcademicForm):
    class Meta(AcademicForm.Meta):
        fields=['internal','assignment']
