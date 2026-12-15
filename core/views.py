from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from django.contrib import messages
from django.db import transaction, IntegrityError
from django.views.decorators.http import require_POST
from .models import Profile, Classroom, AcademicRecord, Intervention
from .forms import RegistrationForm, AcademicForm, ClassroomForm, RuleForm, InterventionForm
from .prediction import predict, forecast, metrics

def role(user):
    if user.is_superuser: return 'admin'
    p=getattr(user,'profile',None)
    return p.role if p and p.approved else 'pending'

def register(request):
    if request.user.is_authenticated: return redirect('dashboard')
    form=RegistrationForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        try:
            with transaction.atomic():
                user=form.save()
                Profile.objects.create(user=user,role=form.cleaned_data['role'],classroom=form.cleaned_data['classroom'],child=form.cleaned_data.get('child'))
        except IntegrityError:
            if User.objects.filter(email__iexact=form.cleaned_data['email']).exists():
                form.add_error('email','An account already uses this email.')
            else:
                raise
        else:
            messages.success(request,'Account created. Sign in to check your approval status.')
            return redirect('login')
    return render(request,'registration/register.html',{'form':form})

def students_for(user):
    qs=User.objects.filter(profile__role='student',profile__approved=True).select_related('profile__classroom','academic')
    r=role(user)
    if r=='admin': return qs
    if r=='teacher': return qs.filter(profile__classroom=user.profile.classroom)
    if r=='student': return qs.filter(pk=user.pk)
    if r=='parent': return qs.filter(pk=user.profile.child_id,profile__classroom=user.profile.classroom)
    return qs.none()

def pending_for(user):
    qs=Profile.objects.filter(approved=False).select_related('user','classroom','child')
    if role(user)=='admin': return qs.filter(role='teacher')
    if role(user)=='teacher': return qs.filter(classroom=user.profile.classroom,role__in=['student','parent'])
    return qs.none()

def summary(student):
    rec=getattr(student,'academic',None); c=student.profile.classroom
    f=forecast(rec.conducted,rec.attended,c.planned_classes,c.target,c.condonation_min) if rec else None
    return {'student':student,'record':rec,'risk':predict(rec),'forecast':f,'classroom':c}

@login_required
def dashboard(request):
    r=role(request.user)
    if r=='pending': return render(request,'core/pending.html',{'role':'pending'})
    rows=[summary(s) for s in students_for(request.user)]
    counts={k:sum(x['risk']['label']==k for x in rows) for k in ['At Risk','Needs Attention','Not at Risk']}
    values=[x['record'].attendance for x in rows if x['record'] and x['record'].attendance is not None]
    context={'role':r,'rows':rows,'total':len(rows),'at_risk':counts['At Risk'],'attention':counts['Needs Attention'],'safe':counts['Not at Risk'],'risk_pct':round(100*counts['At Risk']/len(rows)) if rows else 0,'attention_pct':round(100*counts['Needs Attention']/len(rows)) if rows else 0,'safe_pct':round(100*counts['Not at Risk']/len(rows)) if rows else 0,'average':round(sum(values)/len(values),1) if values else None,'pending_count':pending_for(request.user).count(),'teacher_count':Profile.objects.filter(role='teacher',approved=True).count() if r=='admin' else None,'metrics':metrics() if r=='admin' else {},'personal':rows[0] if r in ('student','parent') and rows else None}
    if r in ('student','parent') and rows: context['notes']=rows[0]['student'].interventions.select_related('teacher')[:10]
    return render(request,'core/dashboard.html',context)

@login_required
def approvals(request):
    if role(request.user) not in ('admin','teacher'): return HttpResponseForbidden()
    return render(request,'core/approvals.html',{'role':role(request.user),'pending':pending_for(request.user)})

@login_required
@require_POST
def approve(request,pk):
    p=get_object_or_404(pending_for(request.user),pk=pk)
    if p.role=='parent' and not Profile.objects.filter(user=p.child,role='student',classroom=p.classroom,approved=True).exists():
        messages.error(request,'Approve the linked student first.'); return redirect('approvals')
    p.approved=True; p.save(update_fields=['approved']); messages.success(request,'Account approved.'); return redirect('approvals')

@login_required
def classrooms(request):
    if role(request.user)!='admin': return HttpResponseForbidden()
    form=ClassroomForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        form.save(); return redirect('classrooms')
    return render(request,'core/classes.html',{'role':'admin','form':form,'classes':Classroom.objects.all()})

@login_required
def rules(request,pk):
    if role(request.user)!='admin': return HttpResponseForbidden()
    c=get_object_or_404(Classroom,pk=pk); form=RuleForm(request.POST or None,instance=c)
    if request.method=='POST' and form.is_valid(): form.save(); return redirect('classrooms')
    return render(request,'core/form.html',{'role':'admin','form':form,'heading':f'Attendance rules — {c}'})

@login_required
def edit_record(request,pk):
    if role(request.user)!='teacher': return HttpResponseForbidden()
    student=get_object_or_404(students_for(request.user),pk=pk)
    record=getattr(student,'academic',None) or AcademicRecord(student=student)
    form=AcademicForm(request.POST or None,instance=record)
    if request.method=='POST' and form.is_valid():
        if form.cleaned_data['conducted']>student.profile.classroom.planned_classes:
            form.add_error('conducted','Cannot exceed the planned classes. Ask admin to update the class plan.')
        else:
            form.save(); messages.success(request,'Academic record saved. Risk recalculated.'); return redirect('dashboard')
    return render(request,'core/form.html',{'role':'teacher','form':form,'heading':f'Update academics — {student.get_full_name() or student.username}'})

@login_required
def intervention(request,pk):
    if role(request.user)!='teacher': return HttpResponseForbidden()
    student=get_object_or_404(students_for(request.user),pk=pk)
    form=InterventionForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        note=form.save(commit=False); note.student=student; note.teacher=request.user; note.save(); messages.success(request,'Support note shared with student and approved parent.'); return redirect('dashboard')
    return render(request,'core/form.html',{'role':'teacher','form':form,'heading':f'Support note — {student.get_full_name() or student.username}'})
