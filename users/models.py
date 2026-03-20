from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    ROLE_CHOICES = (
        ('student', 'Student'),
        ('tutor', 'Tutor'),
        ('ta', 'TA'),
    )

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    approved = models.BooleanField(default=False)

    full_name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)

    # =========================
    # STUDENT
    # =========================
    grade = models.IntegerField(null=True, blank=True)
    school_name = models.CharField(max_length=200, blank=True)
    parent_name = models.CharField(max_length=200, blank=True)
    parent_phone = models.CharField(max_length=15, blank=True)

    # =========================
    # TUTOR / TA
    # =========================
    qualification = models.CharField(max_length=200, blank=True)
    experience = models.IntegerField(null=True, blank=True)

    subjects = models.ManyToManyField(
        "courses.Subject",
        blank=True,
        related_name="users"
    )

    assigned_courses = models.ManyToManyField(
        "courses.Course",
        blank=True,
        related_name="assigned_tas"
    )

    # =========================
    # TA EXTRA
    # =========================
    degree = models.CharField(max_length=200, blank=True)
    availability_hours = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.username