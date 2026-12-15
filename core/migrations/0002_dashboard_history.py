from django.conf import settings
from django.db import migrations,models
import django.db.models.deletion

def baseline(apps,schema_editor):
    Record=apps.get_model('core','AcademicRecord')
    Snapshot=apps.get_model('core','AcademicSnapshot')
    for record in Record.objects.all().iterator():
        # No invented teacher or historical timestamp: old records remain in the current-record table.
        pass

class Migration(migrations.Migration):
    dependencies=[('core','0001_initial'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='AcademicSnapshot',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('conducted',models.PositiveIntegerField()),('attended',models.PositiveIntegerField()),
            ('internal',models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True)),
            ('assignment',models.DecimalField(max_digits=5,decimal_places=2,null=True,blank=True)),
            ('created_at',models.DateTimeField(auto_now_add=True)),
            ('student',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='academic_history',to=settings.AUTH_USER_MODEL)),
            ('recorded_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
        ],options={'ordering':['created_at','pk']}),
        migrations.CreateModel(name='ClassEvent',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('title',models.CharField(max_length=120)),('kind',models.CharField(max_length=20,choices=[('exam','Exam'),('assignment','Assignment'),('class','Class event')])),
            ('due_date',models.DateField()),('created_at',models.DateTimeField(auto_now_add=True)),
            ('classroom',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='events',to='core.classroom')),
            ('teacher',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
        ],options={'ordering':['due_date','pk']}),
    ]
