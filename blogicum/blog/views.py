from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, UserEditForm
from .models import Category, Comment, Post


User = get_user_model()


def filter_published_posts(posts):
    return posts.select_related('author', 'category', 'location').filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    )


def index(request):
    post_list = filter_published_posts(
        Post.objects.all()
    ).order_by('-pub_date', '-pk')

    post_list = post_list.annotate(
        comment_count=Count('comments')
    )

    paginator = Paginator(post_list, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'blog/index.html',
        {'page_obj': page_obj},
    )


def post_detail(request, id):
    post = get_post_for_user(request, id)

    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': CommentForm(),
            'comments': post.comments.select_related('author'),
        },
    )


def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', id=post.pk)

    if request.method == 'POST':
        form = PostForm(
            request.POST,
            request.FILES,
            instance=post,
        )

        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', id=post.pk)
    else:
        form = PostForm(instance=post)

    return render(
        request,
        'blog/create.html',
        {'form': form},
    )


def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', id=post.pk)

    if request.method == 'POST':
        post.delete()
        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    return render(
        request,
        'blog/create.html',
        {'form': PostForm(instance=post)},
    )


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )

    post_list = filter_published_posts(
        category.posts.all()
    ).order_by('-pub_date', '-pk')

    post_list = post_list.annotate(
        comment_count=Count('comments')
    )

    paginator = Paginator(post_list, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'blog/category.html',
        {
            'category': category,
            'page_obj': page_obj,
        },
    )


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)

    post_list = profile_user.posts.select_related(
        'author', 'category', 'location'
    )

    if request.user != profile_user:
        post_list = filter_published_posts(post_list)

    post_list = post_list.order_by('-pub_date', '-pk')

    post_list = post_list.annotate(
        comment_count=Count('comments')
    )

    paginator = Paginator(post_list, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'profile': profile_user,
        'page_obj': page_obj,
    }
    return render(request, 'blog/profile.html', context)


def get_post_for_user(request, post_id):
    public_posts = Q(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    )

    posts = Post.objects.select_related(
        'author', 'category', 'location'
    )

    if request.user.is_authenticated:
        posts = posts.filter(
            public_posts | Q(author=request.user)
        )
    else:
        posts = posts.filter(public_posts)

    return get_object_or_404(posts, pk=post_id)


@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = UserEditForm(request.POST, instance=request.user)

        if form.is_valid():
            updated_user = form.save()
            return redirect(
                'blog:profile',
                username=updated_user.username,
            )
    else:
        form = UserEditForm(instance=request.user)

    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)

        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()

            return redirect(
                'blog:profile',
                username=request.user.username,
            )
    else:
        form = PostForm()

    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_POST
def add_comment(request, post_id):
    post = get_post_for_user(request, post_id)
    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()

        return redirect('blog:post_detail', id=post.pk)

    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'form': form,
            'comments': post.comments.select_related('author'),
        },
    )


@login_required
def edit_comment(request, post_id, comment_id):
    post = get_post_for_user(request, post_id)
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post=post,
        author=request.user,
    )

    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)

        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', id=post.pk)
    else:
        form = CommentForm(instance=comment)

    return render(
        request,
        'blog/comment.html',
        {
            'comment': comment,
            'form': form,
        },
    )


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_post_for_user(request, post_id)
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post=post,
        author=request.user,
    )

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=post.pk)

    return render(
        request,
        'blog/comment.html',
        {'comment': comment},
    )
