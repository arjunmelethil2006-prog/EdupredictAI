from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Classroom',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('course',models.CharField(choices=[('BCA','BCA'),('BSc Computer Science','BSc Computer Science'),('BCom','BCom'),('BBA','BBA')],max_length=40)),
            ('semester',models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(6)])),
            ('target',models.PositiveSmallIntegerField(default=75,validators=[MinValueValidator(1),MaxValueValidator(100)])),
            ('condonation_min',models.PositiveSmallIntegerField(default=65,validators=[MinValueValidator(0),MaxValueValidator(100)])),
            ('planned_classes',models.PositiveIntegerField(default=120,validators=[MinValueValidator(1)])),
        ],options={'ordering':['course','semester'],'constraints':[models.UniqueConstraint(fields=('course','semester'),name='unique_class')]}),
        migrations.CreateModel(name='Profile',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('role',models.CharField(choices=[('teacher','Teacher'),('student','Student'),('parent','Parent')],max_length=12)),
            ('approved',models.BooleanField(default=False)),
            ('child',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.PROTECT,related_name='guardians',to=settings.AUTH_USER_MODEL)),
            ('classroom',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='members',to='core.classroom')),
            ('user',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='profile',to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='AcademicRecord',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('conducted',models.PositiveIntegerField(default=0)),('attended',models.PositiveIntegerField(default=0)),
            ('internal',models.DecimalField(blank=True,null=True,max_digits=5,decimal_places=2,validators=[MinValueValidator(0),MaxValueValidator(40)])),
            ('assignment',models.DecimalField(blank=True,null=True,max_digits=5,decimal_places=2,validators=[MinValueValidator(0),MaxValueValidator(20)])),
            ('updated_at',models.DateTimeField(auto_now=True)),
            ('student',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='academic',to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name='Intervention',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('message',models.TextField(max_length=1000)),('created_at',models.DateTimeField(auto_now_add=True)),
            ('student',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='interventions',to=settings.AUTH_USER_MODEL)),
            ('teacher',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='written_interventions',to=settings.AUTH_USER_MODEL)),
        ],options={'ordering':['-created_at']}),
    ]
