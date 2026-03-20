from django import forms
from django.contrib.auth.password_validation import validate_password
from .models import User
from courses.models import Subject


class RegisterForm(forms.ModelForm):

    password = forms.CharField(widget=forms.PasswordInput)

    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        widget=forms.SelectMultiple(attrs={"class": "select2"})
    )

    class Meta:
        model = User
        fields = [
            'full_name',
            'username',
            'email',
            'password',
            'role',

            'grade',
            'school_name',
            'parent_name',
            'parent_phone',

            'qualification',
            'experience',
            'subjects',

            'degree',
            'availability_hours',
        ]

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists")
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password')
        validate_password(password)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)

        if user.role == "student":
            user.approved = True
        else:
            user.is_staff = True
            user.approved = False

        if commit:
            user.save()
            self.save_m2m()

        return user