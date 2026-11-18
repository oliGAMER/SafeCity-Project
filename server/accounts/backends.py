from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .phone import normalize_phone

User = get_user_model()


class EmailOrPhoneBackend(ModelBackend):
    """Log in with an email or a phone number instead of a username (US-1.1).

    Django calls authenticate() for every login, including the Django admin's.
    Accounts the team makes by hand (like superusers) can still use their username.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None

        login = username.strip()
        phone = normalize_phone(login)
        if phone:
            matches = User.objects.filter(phone=phone)
        elif "@" in login:
            matches = User.objects.filter(email__iexact=login)
        else:
            matches = User.objects.filter(username=login)

        users = list(matches[:2])
        if len(users) != 1:
            # No account, or two old accounts sharing the same email or phone.
            # Hash the password anyway so a failed login takes as long as a real one.
            User().set_password(password)
            return None

        user = users[0]
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
