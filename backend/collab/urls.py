from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.register),
    path("auth/login/", views.login),
    path("auth/me/", views.me),
    path("documents/", views.documents),
    path("documents/join/", views.join_document),
    path("documents/<int:document_id>/", views.document_detail),
]
