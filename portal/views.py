from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.http import JsonResponse
from django.shortcuts import redirect, render, resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST


def _is_ajax(request):
    """Return True when the client expects a JSON response without a full page reload."""
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('Accept', '')
    )


def _get_safe_redirect_url(request):
    """Validate the `next` target against the current host and fall back to LOGIN_REDIRECT_URL."""
    candidate = request.POST.get('next') or request.GET.get('next', '')
    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return resolve_url(settings.LOGIN_REDIRECT_URL)


@never_cache
@require_http_methods(['GET', 'POST'])
def login_view(request):
    """Render the login page and authenticate credentials via Django's built-in auth."""
    redirect_url = _get_safe_redirect_url(request)

    if request.user.is_authenticated:
        if _is_ajax(request):
            return JsonResponse({'ok': True, 'redirect_url': redirect_url})
        return redirect(redirect_url)

    form = AuthenticationForm(request, data=request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            auth_login(request, form.get_user())
            if _is_ajax(request):
                return JsonResponse({'ok': True, 'redirect_url': redirect_url})
            return redirect(redirect_url)

        if _is_ajax(request):
            field_errors = {
                field: [str(err) for err in errors]
                for field, errors in form.errors.items()
                if field != '__all__'
            }
            non_field_errors = [str(err) for err in form.non_field_errors()]
            return JsonResponse(
                {
                    'ok': False,
                    'errors': {
                        'non_field_errors': non_field_errors,
                        'fields': field_errors,
                    },
                },
                status=400,
            )

    next_param = request.POST.get('next') or request.GET.get('next', '')
    return render(
        request,
        'portal/login.html',
        {
            'form': form,
            'next': next_param,
        },
    )


@never_cache
@login_required
def home_view(request):
    """Display database-backed account details for the authenticated user."""
    user = request.user
    context = {
        'user_details': {
            'username': user.username,
            'email': user.email,
            'full_name': user.get_full_name(),
            'date_joined': user.date_joined,
            'last_login': user.last_login,
            'is_staff': user.is_staff,
            'is_active': user.is_active,
        }
    }
    return render(request, 'portal/home.html', context)


@require_POST
def logout_view(request):
    """Log out the current user via POST and redirect back to the login page."""
    if request.user.is_authenticated:
        auth_logout(request)
        messages.info(request, 'You have been signed out.')
    return redirect(settings.LOGOUT_REDIRECT_URL)
