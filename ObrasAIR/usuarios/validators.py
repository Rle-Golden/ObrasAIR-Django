from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class PasswordCompositionValidator:
    message = _(
        'La contraseña debe incluir al menos una mayúscula, una minúscula, '
        'un número y un símbolo.'
    )

    def validate(self, password, user=None):
        if not (
            any(char.isupper() for char in password)
            and any(char.islower() for char in password)
            and any(char.isdigit() for char in password)
            and any(not char.isalnum() and not char.isspace() for char in password)
        ):
            raise ValidationError(self.message, code='password_not_strong')

    def get_help_text(self):
        return str(self.message)
