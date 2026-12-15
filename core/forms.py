from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Classroom, Profile, AcademicRecord, Intervention

class RegistrationForm(UserCreationForm):
    first_name=forms.CharField(max_length=150,label='Full name')
    email=forms.EmailField(required=True)
    role=forms.ChoiceField(choices=Profile.ROLES)
    classroom=forms.ModelChoiceField(queryset=Classroom.objects.all())
    child_username=forms.CharField(required=False,help_text='Parents only: enter your child’s registered username.')
    class Meta:
        model=User
        fields=['username','first_name','email','role','classroom','child_username','password1','password2']
    def clean(self):
        data=super().clean()
        if data.get('role')=='parent':
            child=User.objects.filter(username=data.get('child_username'),profile__role='student',profile__classroom=data.get('classroom')).first()
            if not child: self.add_error('child_username','Enter a registered student username in this class.')
            else: data['child']=child
        elif data.get('child_username'): self.add_error('child_username','Only parents should complete this field.')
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
