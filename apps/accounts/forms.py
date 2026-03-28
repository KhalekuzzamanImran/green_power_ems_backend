from django import forms
from django.contrib.auth.forms import ReadOnlyPasswordHashField

from apps.accounts.models import CustomUser


class UserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Password confirmation", widget=forms.PasswordInput)

    class Meta:
        model = CustomUser
        fields = ("email", "first_name", "last_name", "is_staff", "is_superuser")

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match.")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        cleaned_data = self.cleaned_data
        email = cleaned_data["email"]
        password = cleaned_data["password1"]
        extra_fields = {
            "first_name": cleaned_data.get("first_name"),
            "last_name": cleaned_data.get("last_name"),
            "is_staff": cleaned_data.get("is_staff", False),
            "is_superuser": cleaned_data.get("is_superuser", False),
        }

        if commit:
            if extra_fields["is_superuser"]:
                user = CustomUser.objects.create_superuser(email=email, password=password, **extra_fields)
            else:
                extra_fields["is_verified"] = False
                user = CustomUser.objects.create_user(email=email, password=password, **extra_fields)
            self.instance = user
            self.save_m2m = lambda: None
            return user

        user.email = email
        user.first_name = extra_fields["first_name"]
        user.last_name = extra_fields["last_name"]
        user.is_staff = extra_fields["is_staff"]
        user.is_superuser = extra_fields["is_superuser"]
        user.set_password(password)
        return user


class UserChangeForm(forms.ModelForm):
    password = ReadOnlyPasswordHashField(
        label="Password",
        help_text=(
            "Raw passwords are not stored, so there is no way to see this user's password. "
            "You can change the password using <a href=\"../password/\">this form</a>."
        ),
    )

    class Meta:
        model = CustomUser
        fields = (
            "email",
            "password",
            "first_name",
            "last_name",
            "is_active",
            "is_staff",
            "is_superuser",
        )
