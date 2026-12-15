from django.urls import path
from . import views
urlpatterns=[path('',views.dashboard,name='dashboard'),path('register/',views.register,name='register'),path('approvals/',views.approvals,name='approvals'),path('approve/<int:pk>/',views.approve,name='approve'),path('classes/',views.classrooms,name='classrooms'),path('classes/<int:pk>/rules/',views.rules,name='rules'),path('records/<int:pk>/',views.edit_record,name='edit_record'),path('support/<int:pk>/',views.intervention,name='intervention')]
urlpatterns += [path('report/',views.report,name='report'),path('events/',views.events,name='events'),path('events/<int:pk>/delete/',views.delete_event,name='delete_event'),path('profile/',views.profile_settings,name='profile_settings'),path('teachers/',views.teachers,name='teachers')]

urlpatterns += [path('profile/password/',views.change_password,name='change_password')]

urlpatterns += [path('teachers/<int:pk>/status/',views.teacher_status,name='teacher_status')]
