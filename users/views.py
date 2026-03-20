from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group
from .forms import RegisterForm
from .models import User
from courses.models import (
    Course,
    Lesson,                # ✅ ADD THIS LINE
    QuizIssue,
    LessonCompletion,
    QuizAttempt,
    QuizQuestion,
    Quiz
)
from courses.models import Enrollment
from django.db.models import Avg
from django.contrib.auth import get_user_model
from django.http import HttpResponse

def create_admin(request):
    User = get_user_model()
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser(
            username='admin',
            email='deekshitha11.kuna@gmail.com',
            password='admin123'
        )
        return HttpResponse("Admin created")
    return HttpResponse("Admin already exists")
# =========================
# HOME
# =========================
def home(request):
    return render(request, "home.html")


# =========================
# ADMIN CHECK
# =========================
def is_admin(user):
    return user.is_superuser or user.role == "admin"


# =========================
# APPROVALS
# =========================
@login_required(login_url='login')
@user_passes_test(is_admin)
def approvals(request):

    pending_users = User.objects.filter(
        approved=False
    ).exclude(role__in=["student", "admin"]).exclude(is_superuser=True)

    return render(request, "admin/approvals.html", {
        "pending_users": pending_users
    })


# =========================
# APPROVE USER
# =========================
@login_required(login_url='login')
@user_passes_test(is_admin)
def approve_user(request, user_id):

    user = get_object_or_404(User, id=user_id)

    if user.role == "tutor":
        user.approved = True
        user.save()
        return redirect("approvals")

    if user.role == "ta":
        return redirect("assign_courses", user_id=user.id)

    return redirect("approvals")


# =========================
# ASSIGN COURSES (TA)
# =========================
@login_required(login_url='login')
@user_passes_test(is_admin)
def assign_courses(request, user_id):

    user = get_object_or_404(User, id=user_id)

    if user.role != "ta":
        return redirect("approvals")

    courses = Course.objects.filter(
        subject__in=user.subjects.all()
    )

    if request.method == "POST":

        selected = request.POST.getlist("courses")

        valid_courses = Course.objects.filter(
            id__in=selected,
            subject__in=user.subjects.all()
        )

        user.assigned_courses.set(valid_courses)
        user.approved = True
        user.save()

        return redirect("approvals")

    return render(request, "admin/assign_courses.html", {
        "ta": user,
        "courses": courses
    })


# =========================
# REGISTER
# =========================
def register(request):

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        user = form.save(commit=False)
        user.set_password(form.cleaned_data["password"])
        user.save()
        form.save_m2m()

        group, _ = Group.objects.get_or_create(name=user.role)
        user.groups.add(group)

        return redirect("login")

    return render(request, "register.html", {"form": form})


# =========================
# DASHBOARD
# =========================



@login_required(login_url='login')
def dashboard(request):

    user = request.user

    if not user.approved and user.role in ["tutor", "ta"]:
        return render(request, "denied.html")

    pending_count = User.objects.filter(
        approved=False
    ).exclude(role__in=["student", "admin"]).exclude(is_superuser=True).count()

    # =========================
    # STUDENT DASHBOARD
    # =========================
    if user.role == "student":

        courses = Course.objects.all()
        total_courses = courses.count()

        total_lessons = Lesson.objects.count()

        completed_lessons = LessonCompletion.objects.filter(
            student=user
        ).count()

        remaining_lessons = total_lessons - completed_lessons

        course_progress = []

        global_total_score = 0
        global_total_max = 0

        for course in courses:

            course_total_lessons = Lesson.objects.filter(course=course).count()

            completed = LessonCompletion.objects.filter(
                student=user,
                lesson__course=course
            ).count()

            lesson_percent = int((completed / course_total_lessons) * 100) if course_total_lessons > 0 else 0

            quizzes = Quiz.objects.filter(course=course)

            total_score = 0
            total_max = 0

            for quiz in quizzes:

                questions = QuizQuestion.objects.filter(quiz=quiz)
                max_marks = sum(q.question.marks for q in questions)

                attempt = QuizAttempt.objects.filter(
                    student=user,
                    quiz=quiz,
                    completed=True
                ).order_by("-ended_at").first()

                if attempt and max_marks > 0:
                    total_score += attempt.score
                    total_max += max_marks

            avg = int((total_score / total_max) * 100) if total_max > 0 else 0

            global_total_score += total_score
            global_total_max += total_max

            course_progress.append({
                "course": course,
                "completed": completed,
                "total": course_total_lessons,
                "lesson_percent": lesson_percent,
                "avg_score": avg
            })

        avg_score = int((global_total_score / global_total_max) * 100) if global_total_max > 0 else 0

        return render(request, "dashboard/student_dashboard.html", {
            "total_courses": total_courses,
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "remaining_lessons": remaining_lessons,
            "course_progress": course_progress,
            "avg_score": avg_score
        })

    # =========================
    # TUTOR DASHBOARD (FINAL)
    # =========================
    elif user.role == "tutor":

        my_courses = Course.objects.filter(tutor=user.id)

        total_courses = my_courses.count()

        # ✅ GLOBAL UNIQUE STUDENTS
        total_students = Enrollment.objects.filter(
            course__in=my_courses
        ).values("student").distinct().count()

        course_labels = []
        course_scores = []
        course_student_counts = []
        course_data = []   
        global_total_score = 0
        global_total_max = 0

        for course in my_courses:

            # ✅ PER COURSE STUDENTS
            student_count = Enrollment.objects.filter(
                course_id=course.id
            ).count()

            course_student_counts.append(student_count)

            quizzes = Quiz.objects.filter(course=course)

            total_score = 0
            total_max = 0

            for quiz in quizzes:

                questions = QuizQuestion.objects.filter(quiz=quiz)
                max_marks = sum(q.question.marks for q in questions)

                attempts = QuizAttempt.objects.filter(
                    quiz=quiz,
                    completed=True
                )

                for attempt in attempts:
                    if max_marks > 0:
                        total_score += attempt.score
                        total_max += max_marks

            avg = int((total_score / total_max) * 100) if total_max > 0 else 0

            course_labels.append(course.title)
            course_scores.append(avg)
            course_data.append({
                "title": course.title,
                "students": student_count
                })
            global_total_score += total_score
            global_total_max += total_max

        avg_score = int((global_total_score / global_total_max) * 100) if global_total_max > 0 else 0

        return render(request, "dashboard/tutor_dashboard.html", {
            "total_courses": total_courses,
            "total_students": total_students,
            "avg_score": avg_score,
            "course_labels": course_labels,
            "course_scores": course_scores,
            "course_student_counts": course_student_counts,
            "course_data": course_data
        })

    # =========================
    # TA DASHBOARD
    # =========================
    elif user.role == "ta":

        courses = user.assigned_courses.all()

        issues_count = QuizIssue.objects.filter(
            question__course__in=courses,
            status="pending"
        ).count()

        resolved = QuizIssue.objects.filter(
            reviewed_by=user,
            status="resolved"
        ).count()
        pending = issues_count
        resolved_count = resolved
        has_data = (pending + resolved_count) > 0
        return render(request, "dashboard/ta_dashboard.html", {
            "issues_count": issues_count,
            "resolved": resolved,
            "has_data": has_data
        })

    # =========================
    # ADMIN DASHBOARD
    # =========================
    total_users = User.objects.count()
    total_courses = Course.objects.count()

    return render(request, "dashboard/admin_dashboard.html", {
        "pending_count": pending_count,
        "total_users": total_users,
        "total_courses": total_courses
    })