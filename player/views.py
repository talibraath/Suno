from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.db import IntegrityError
from .models import Song, Comment, Like
from django.db.models import Q
from django.contrib.auth.decorators import login_required

from .helper import compose_track,generate_lyrics,download_audio

from django.core.paginator import Paginator
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

# Create your views here.
@login_required
def index(request):
    query = request.GET.get('q', '')

    if query:
        songs = Song.objects.filter(
            Q(title__icontains=query) |
            Q(lyrics__icontains=query) |
            Q(artist__username__icontains=query)

        ).order_by('-created_at')
    else:
        songs = Song.objects.filter(is_published=True).order_by('-created_at')

    paginator = Paginator(songs, 6)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        'songs': page_obj,
        'page_obj': page_obj,
        'query': query,  
    }
    return render(request, 'index.html', context)

def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, 'accounts/signup.html')

        if not username or not email or not password1:
            messages.error(request, "All fields are required.")
            return render(request, 'accounts/signup.html')

        try:
            user = User.objects.create_user(username=username, email=email, password=password1)
            login(request, user)
            return redirect('home')  
        except IntegrityError:
            messages.error(request, "Username already exists.")
            return render(request, 'accounts/signup.html')

    return render(request, 'accounts/signup.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def delete_song(request, song_id):
    song = get_object_or_404(Song, id=song_id, artist=request.user)
    if request.method == 'POST':
        song.delete()
    return redirect('my_songs') 

@login_required
def my_songs(request):
    all_songs = Song.objects.filter(artist=request.user).order_by('-created_at')
    
    published_songs = all_songs.filter(is_published=True)
    draft_songs = all_songs.filter(is_published=False)
    
    paginator = Paginator(all_songs, 8)  
    page = request.GET.get('page', 1)
    
    try:
        songs = paginator.page(page)
    except PageNotAnInteger:
        songs = paginator.page(1)
    except EmptyPage:
        songs = paginator.page(paginator.num_pages)
    
    context = {
        'songs': songs,  
        'page_obj': songs,  
        'drafts': draft_songs,
        'drafts_count': draft_songs.count(),
        'published_count': published_songs.count(),
        'total_songs': all_songs.count(),
        'is_paginated': paginator.num_pages > 1,
    }
    
    return render(request, 'my_songs.html', context=context)
@login_required
def edit_song(request, song_id):
    song = get_object_or_404(Song, id=song_id, artist=request.user)

    if request.method == 'POST':
        song.title = request.POST.get('title')
        song.lyrics = request.POST.get('lyrics')

        if 'image' in request.FILES:
            song.image = request.FILES['image']

        song.save()
        return redirect('my_songs')

    return redirect('my_songs')

@login_required
def upload_song(request):
    if request.method == 'POST':
        title = request.POST.get("title")
        lyrics = request.POST.get('lyrics', '')
        image = request.FILES.get('image')
        audio = request.FILES.get('audio')
        action = request.POST.get('action')
        
        if action == "publish":
            is_published = True
        else:
            is_published = False

        if not title or not audio:
            return redirect('upload_form') 

        song = Song.objects.create(
            title=title,
            lyrics=lyrics,
            artist=request.user,
            audio=audio,
            is_published=is_published,
            image=image if image else None
        )
        song.save()
        return redirect('my_songs')

    return render(request, 'upload_song.html') 

@login_required
def generate_song(request):
    prompt = request.POST.get('prompt')
    title = request.POST.get('title')
    lyrics = generate_lyrics(prompt)
    # print(lyrics)
    track_url = compose_track(prompt)
    audio_name = download_audio(track_url, title)
    audio_name += '.mp3'
    # print(audio_name)
    user = request.user 

    action = request.POST.get('action')
        
    if action == "publish":
        is_published = True
    else:
        is_published = False

    ai_song = Song.objects.create(title=title,artist=user,lyrics=lyrics,audio=audio_name,is_published=is_published)
    ai_song.save()
    return redirect('home')

@login_required
def toggle_publish(request,song_id):
    song = get_object_or_404(Song, id=song_id, artist=request.user)
    if song.is_published:
        song.is_published = False
    else:
        song.is_published = True
    
    song.save()

    return redirect('my_songs')

@login_required
def play_song(request, song_id):
    song = get_object_or_404(Song, id=song_id)

    if request.method == 'POST':
        if 'comment_submit' in request.POST:
            comment_text = request.POST.get('content', '').strip()
            if comment_text:
                Comment.objects.create(song=song, user=request.user, content=comment_text)
                return redirect('play_song', song_id=song_id)

        elif 'like_toggle' in request.POST:
            like, created = Like.objects.get_or_create(song=song, user=request.user)
            if not created:
                like.delete()
            return redirect('play_song', song_id=song_id)

    comments = song.comments.select_related('user').order_by('-created_at')
    like_count = song.likes.count()
    is_liked = song.likes.filter(user=request.user).exists()

    recommended_songs = Song.objects.filter(
        artist=song.artist,
        is_published=True
    ).exclude(id=song.id).order_by('-created_at')[:5]

    context = {
        'song': song,
        'comments': comments,
        'like_count': like_count,
        'is_liked': is_liked,
        'recommended_songs': recommended_songs,
    }
    return render(request, 'play_song.html', context)

