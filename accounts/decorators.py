from django.contrib.auth.decorators import user_passes_test


def role_required(*roles):
    """Restrict a view to users whose `role` is in the given list.

    Usage::

        @role_required('admin')
        def register(request):
            ...

        @role_required('teacher', 'admin')
        def class_dashboard(request):
            ...

    Superusers always pass, regardless of role, so a Django superuser
    can manage everything without needing role='admin'.
    Anonymous users are redirected to the login page.
    """

    def check(user):
        return user.is_authenticated and (user.is_superuser or user.role in roles)

    return user_passes_test(check, login_url="login")
