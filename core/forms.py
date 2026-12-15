from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Classroom, Profile, AcademicRecord, Intervention

class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label='Full name')
    email = forms.EmailField(required=False, label='Email (optional)')
    role = forms.ChoiceField(choices=[('', 'Choose your role')] + Profile.ROLES)
    classroom = forms.ModelChoiceField(queryset=Classroom.objects.all(), required=False, empty_label='Choose your class')
    child_username = forms.CharField(required=False, label='Student username', max_length=150)
    class Meta:
        model = User
        fields = ['role', 'first_name', 'username', 'classroom', 'child_username', 'email', 'password1', 'password2']

    def clean(self):
        data = super().clean()
        selected = data.get('role')
        if selected == 'parent':
            child = User.objects.select_related('profile__classroom').filter(
                username=data.get('child_username', '').strip(), profile__role='student'
            ).first()
            if not child:
                self.add_error('child_username', 'Enter your child’s registered student username.')
            else:
                data['child'] = child
                data['classroom'] = child.profile.classroom
        elif selected in ('teacher', 'student'):
            if not data.get('classroom'):
                self.add_error('classroom', 'Choose your class.')
            if data.get('child_username'):
                self.add_error('child_username', 'Only parents should enter a student username.')
        return data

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
