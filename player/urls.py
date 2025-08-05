from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('signup/', views.signup_view, name='signup'),
        path('login/', views.login_view, name='login'),
        path('logout/', views.logout_view, name='logout'),
        path('generate_song/',views.generate_song,name="generate_song"),
        path('delete/<int:song_id>/',views.delete_song,name="delete_song"),
        path('my_songs/', views.my_songs, name='my_songs'),
        path('edit_song/<int:song_id>/', views.edit_song, name='edit_song'),
        path('upload_song/', views.upload_song, name='upload_song'),
        path('toggle_publish/<int:song_id>/', views.toggle_publish, name='toggle_publish'),
        path('play/<int:song_id>/', views.play_song, name='play_song'),


 ]