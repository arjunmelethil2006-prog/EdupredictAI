from django.urls import path
from . import views
urlpatterns=[path('',views.dashboard,name='dashboard'),path('register/',views.register,name='register'),path('approvals/',views.approvals,name='approvals'),path('approve/<int:pk>/',views.approve,name='approve'),path('classes/',views.classrooms,name='classrooms'),path('classes/<int:pk>/rules/',views.rules,name='rules'),path('records/<int:pk>/',views.edit_record,name='edit_record'),path('support/<int:pk>/',views.intervention,name='intervention')]
