from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

class Classroom(models.Model):
    COURSE = [('BCA','BCA'),('BSc Computer Science','BSc Computer Science'),('BCom','BCom'),('BBA','BBA')]
    course=models.CharField(max_length=40,choices=COURSE)
    semester=models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(6)])
    target=models.PositiveSmallIntegerField(default=75,validators=[MinValueValidator(1),MaxValueValidator(100)])
    condonation_min=models.PositiveSmallIntegerField(default=65,validators=[MinValueValidator(0),MaxValueValidator(100)])
    planned_classes=models.PositiveIntegerField(default=120,validators=[MinValueValidator(1)])
    class Meta:
        constraints=[models.UniqueConstraint(fields=['course','semester'],name='unique_class')]
        ordering=['course','semester']
    def clean(self):
        if self.condonation_min is not None and self.target is not None and self.condonation_min >= self.target:
            raise ValidationError('Condonation minimum must be below the regular attendance target.')
    def __str__(self): return f'{dict(BCom="BCOM", **{"BSc Computer Science":"CS"}).get(self.course,self.course)}{self.semester}'

class Profile(models.Model):
    ROLES=[('teacher','Teacher'),('student','Student'),('parent','Parent')]
    user=models.OneToOneField(User,on_delete=models.CASCADE,related_name='profile')
    role=models.CharField(max_length=12,choices=ROLES)
    classroom=models.ForeignKey(Classroom,on_delete=models.PROTECT,related_name='members')
    approved=models.BooleanField(default=False)
    child=models.ForeignKey(User,on_delete=models.PROTECT,null=True,blank=True,related_name='guardians')
    def __str__(self): return f'{self.user.username} ({self.role})'

class AcademicRecord(models.Model):
    student=models.OneToOneField(User,on_delete=models.CASCADE,related_name='academic')
    conducted=models.PositiveIntegerField(default=0)
    attended=models.PositiveIntegerField(default=0)
    internal=models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True,validators=[MinValueValidator(0),MaxValueValidator(40)])
    assignment=models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True,validators=[MinValueValidator(0),MaxValueValidator(20)])
    updated_at=models.DateTimeField(auto_now=True)
    def clean(self):
        if self.attended is not None and self.conducted is not None and self.attended > self.conducted:
            raise ValidationError('Attended classes cannot exceed conducted classes.')
    @property
    def attendance(self): return 100*self.attended/self.conducted if self.conducted else None
    def __str__(self): return self.student.username

class Intervention(models.Model):
    student=models.ForeignKey(User,on_delete=models.CASCADE,related_name='interventions')
    teacher=models.ForeignKey(User,on_delete=models.PROTECT,related_name='written_interventions')
    message=models.TextField(max_length=1000)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['-created_at']

class AcademicSnapshot(models.Model):
    student=models.ForeignKey(User,on_delete=models.CASCADE,related_name='academic_history')
    recorded_by=models.ForeignKey(User,on_delete=models.PROTECT)
    conducted=models.PositiveIntegerField()
    attended=models.PositiveIntegerField()
    internal=models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True)
    assignment=models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['created_at','pk']

class ClassEvent(models.Model):
    classroom=models.ForeignKey(Classroom,on_delete=models.PROTECT,related_name='events')
    teacher=models.ForeignKey(User,on_delete=models.PROTECT)
    title=models.CharField(max_length=120)
    kind=models.CharField(max_length=20,choices=[('exam','Exam'),('assignment','Assignment'),('class','Class event')])
    due_date=models.DateField()
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['due_date','pk']
