from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth
from core.forms import EmailLoginForm
urlpatterns = [path('django-admin/',admin.site.urls),path('login/',auth.LoginView.as_view(template_name='registration/login.html',authentication_form=EmailLoginForm),name='login'),path('logout/',auth.LogoutView.as_view(),name='logout'),path('',include('core.urls'))]
