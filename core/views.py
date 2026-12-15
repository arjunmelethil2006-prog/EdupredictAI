from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden, HttpResponse
from django.core.paginator import Paginator
from urllib.parse import urlencode
from django.utils import timezone
from collections import defaultdict
import csv
from django.contrib import messages
from django.db import transaction, IntegrityError
from django.views.decorators.http import require_POST
from .models import Profile, Classroom, AcademicRecord, Intervention, AcademicSnapshot, ClassEvent
from .forms import RegistrationForm, AcademicForm, ClassroomForm, RuleForm, InterventionForm, EventForm, ProfileForm, AttendanceForm, MarksForm
from .prediction import predict_many, forecast, metrics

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

def summaries(students):
    students=list(students)
    records=[getattr(s,'academic',None) for s in students]
    risks=predict_many(records)
    result=[]
    for student,rec,risk in zip(students,records,risks):
        c=student.profile.classroom
        f=forecast(rec.conducted,rec.attended,c.planned_classes,c.target,c.condonation_min) if rec else None
        result.append({'student':student,'record':rec,'risk':risk,'forecast':f,'classroom':c})
    return result


def scoped_events(user):
    r=role(user)
    qs=ClassEvent.objects.select_related('classroom','teacher')
    if r=='admin': return qs
    if r in ('teacher','student','parent'): return qs.filter(classroom=user.profile.classroom)
    return qs.none()

def mark_percent(record):
    if record and record.internal is not None and record.assignment is not None:
        return round(float(record.internal+record.assignment)/60*100,1)
    return None

def chart_data(student_ids):
    # Each day's latest update for each student, then daily averages of recorded updates.
    snapshots=AcademicSnapshot.objects.filter(student_id__in=student_ids).select_related('student').order_by('-created_at','-pk')[:2000]
    per_day={}
    for s in snapshots:
        day=timezone.localtime(s.created_at).date().isoformat()
        per_day.setdefault((day,s.student_id),s)
    grouped=defaultdict(list)
    for (day,_),s in per_day.items(): grouped[day].append(s)
    data={'labels':[],'attendance':[],'marks':[]}
    for day,records in sorted(grouped.items())[-14:]:
        attendance=[100*s.attended/s.conducted for s in records if s.conducted]
        marks=[mark_percent(s) for s in records if mark_percent(s) is not None]
        data['labels'].append(day)
        data['attendance'].append(round(sum(attendance)/len(attendance),1) if attendance else None)
        data['marks'].append(round(sum(marks)/len(marks),1) if marks else None)
    return data

@login_required
def dashboard(request):
    r=role(request.user)
    if r=='pending': return render(request,'core/pending.html',{'role':'pending'})
    students=students_for(request.user)
    selected_class=request.GET.get('semester','')
    if r=='admin' and selected_class.isdigit(): students=students.filter(profile__classroom_id=int(selected_class))
    rows=summaries(students.order_by('first_name','pk'))
    for row in rows: row['marks_pct']=mark_percent(row['record'])
    counts={k:sum(x['risk']['label']==k for x in rows) for k in ['At Risk','Needs Attention','Not at Risk']}
    scored=sum(counts.values())
    values=[x['record'].attendance for x in rows if x['record'] and x['record'].attendance is not None]
    marks=[x['marks_pct'] for x in rows if x['marks_pct'] is not None]
    ids=[x['student'].pk for x in rows]
    context={'role':r,'rows':rows,'total':len(rows),'at_risk':counts['At Risk'],'attention':counts['Needs Attention'],'safe':counts['Not at Risk'],'scored':scored,'unscored':len(rows)-scored,'risk_pct':round(100*counts['At Risk']/scored) if scored else 0,'attention_pct':round(100*counts['Needs Attention']/scored) if scored else 0,'safe_pct':round(100*counts['Not at Risk']/scored) if scored else 0,'average':round(sum(values)/len(values),1) if values else None,'average_marks':round(sum(marks)/len(marks),1) if marks else None,'pending_count':pending_for(request.user).count(),'teacher_count':Profile.objects.filter(role='teacher',approved=True).count() if r=='admin' else None,'metrics':metrics() if r=='admin' else {},'personal':rows[0] if r in ('student','parent') and rows else None,'chart':chart_data(ids),'recent':AcademicSnapshot.objects.filter(student_id__in=ids).select_related('student','recorded_by').order_by('-created_at')[:5],'events':scoped_events(request.user).filter(due_date__gte=timezone.localdate())[:5],'classes':Classroom.objects.all() if r=='admin' else [],'selected_class':selected_class,'top_students':sorted([x for x in rows if x['marks_pct'] is not None],key=lambda x:x['marks_pct'],reverse=True)[:5]}
    if r in ('student','parent') and rows: context['notes']=rows[0]['student'].interventions.select_related('teacher')[:10]
    if r in ('admin','teacher'):
        query=request.GET.get('q','').strip()[:150]
        filtered=rows
        if query:
            needle=query.casefold()
            filtered=[x for x in rows if needle in (' '.join([x['student'].get_full_name(),x['student'].email,str(x['classroom']),x['risk']['label']])).casefold()]
        page=Paginator(filtered,50).get_page(request.GET.get('page'))
        context.update(rows=page.object_list,page_obj=page,search_query=query,page_query=urlencode({'semester':selected_class,'q':query}))
    return render(request,'core/dashboard.html',context)

@login_required
def report(request):
    if role(request.user)=='pending': return HttpResponseForbidden()
    students=students_for(request.user)
    semester=request.GET.get('semester','')
    if role(request.user)=='admin' and semester.isdigit(): students=students.filter(profile__classroom_id=int(semester))
    response=HttpResponse(content_type='text/csv')
    response['Content-Disposition']='attachment; filename="edupredict-academic-report.csv"'
    writer=csv.writer(response)
    writer.writerow(['Student','Semester','Attendance %','Internal /40','Assignment /20','Academic risk','Projected attendance %'])
    def cell(value):
        value=str(value) if value is not None else ''
        return "'"+value if value.startswith(('=','+','-','@','\t','\r')) else value
    for item in summaries(students):
        student=item['student']; rec=item['record']; forecast_data=item['forecast']
        writer.writerow([cell(student.get_full_name()),cell(item['classroom']),round(rec.attendance,1) if rec and rec.attendance is not None else '',rec.internal if rec else '',rec.assignment if rec else '',item['risk']['label'],forecast_data['trend'] if forecast_data else ''])
    return response

@login_required
def events(request):
    r=role(request.user)
    if r=='pending': return HttpResponseForbidden()
    form=EventForm(request.POST or None) if r=='teacher' else None
    if request.method=='POST':
        if r!='teacher': return HttpResponseForbidden()
        if form.is_valid():
            event=form.save(commit=False)
            event.teacher=request.user
            event.classroom=request.user.profile.classroom
            event.save()
            messages.success(request,'Class event published.')
            return redirect('events')
    return render(request,'core/events.html',{'role':r,'form':form,'events':scoped_events(request.user)})

@login_required
@require_POST
def delete_event(request,pk):
    if role(request.user)!='teacher': return HttpResponseForbidden()
    event=get_object_or_404(scoped_events(request.user),pk=pk,teacher=request.user)
    event.delete()
    messages.success(request,'Event removed.')
    return redirect('events')

@login_required
def profile_settings(request):
    r=role(request.user)
    form=ProfileForm(request.POST or None,instance=request.user)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Profile updated.'); return redirect('profile_settings')
    return render(request,'core/profile.html',{'role':r,'form':form})

@login_required
def change_password(request):
    form=PasswordChangeForm(request.user,request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=form.save()
        update_session_auth_hash(request,user)
        messages.success(request,'Password changed.')
        return redirect('profile_settings')
    return render(request,'core/form.html',{'role':role(request.user),'form':form,'heading':'Change password'})

@login_required
def teachers(request):
    if role(request.user)!='admin': return HttpResponseForbidden()
    return render(request,'core/teachers.html',{'role':'admin','teachers':Profile.objects.filter(role='teacher').select_related('user','classroom')})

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
    mode=request.GET.get('mode','all')
    form_class={'attendance':AttendanceForm,'marks':MarksForm}.get(mode,AcademicForm)
    form=form_class(request.POST or None,instance=record)
    if request.method=='POST' and form.is_valid():
        if form.cleaned_data.get('conducted',record.conducted)>student.profile.classroom.planned_classes:
            form.add_error('conducted' if 'conducted' in form.fields else None,'Cannot exceed the planned classes. Ask admin to update the class plan.')
        else:
            with transaction.atomic():
                saved=form.save()
                AcademicSnapshot.objects.create(student=student,recorded_by=request.user,conducted=saved.conducted,attended=saved.attended,internal=saved.internal,assignment=saved.assignment)
            messages.success(request,'Academic record saved. Risk recalculated.')
            return redirect('dashboard')
    return render(request,'core/form.html',{'role':'teacher','form':form,'heading':f'Update {mode if mode in ("attendance","marks") else "academics"} — {student.get_full_name() or student.email}'})

@login_required
def intervention(request,pk):
    if role(request.user)!='teacher': return HttpResponseForbidden()
    student=get_object_or_404(students_for(request.user),pk=pk)
    form=InterventionForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        note=form.save(commit=False); note.student=student; note.teacher=request.user; note.save(); messages.success(request,'Support note shared with student and approved parent.'); return redirect('dashboard')
    return render(request,'core/form.html',{'role':'teacher','form':form,'heading':f'Support note — {student.get_full_name() or student.username}'})

@login_required
@require_POST
def teacher_status(request,pk):
    if role(request.user)!='admin': return HttpResponseForbidden()
    teacher=get_object_or_404(Profile,pk=pk,role='teacher')
    teacher.approved=request.POST.get('approved')=='1'
    teacher.save(update_fields=['approved'])
    messages.success(request,'Teacher access updated.')
    return redirect('teachers')
