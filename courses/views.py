from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
import random
from .models import Enrollment
from .models import (
    Course,
    Lesson,
    Quiz,
    Question,
    QuizQuestion,
    QuizAttempt,
    StudentAnswer,
    Doubt,
    QuizIssue,
    LessonCompletion
)

from .forms import (
    CourseForm,
    LessonForm,
    QuizForm,
    QuestionForm
)

from users.models import User


# =========================================================
# COURSE MANAGEMENT (TUTOR)
# =========================================================

@login_required(login_url='login')
def create_course(request):

    if request.user.role != "tutor":
        return render(request, "denied.html")

    tutor = User.objects.get(id=request.user.id)

    form = CourseForm(request.POST or None)
    form.fields["subject"].queryset = tutor.subjects.all()

    if request.method == "POST" and form.is_valid():

        subject = form.cleaned_data["subject"]

        if subject not in tutor.subjects.all():
            return render(request, "denied.html")

        course = form.save(commit=False)
        course.tutor = tutor
        course.save()

        return redirect("add_lesson", course_id=course.id)

    return render(request, "courses/create_course.html", {"form": form})


@login_required(login_url='login')
def edit_course(request, course_id):

    course = get_object_or_404(Course, id=course_id)

    if course.tutor != request.user:
        return render(request, "denied.html")

    form = CourseForm(request.POST or None, instance=course)

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("course_list")

    return render(request, "courses/edit_course.html", {
        "form": form,
        "course": course
    })


# =========================================================
# LESSON MANAGEMENT
# =========================================================

@login_required(login_url='login')
def add_lesson(request, course_id):

    course = get_object_or_404(Course, id=course_id)
    lessons = Lesson.objects.filter(course=course)

    if lessons.count() >= course.num_lessons:
        return render(request, "courses/limit_reached.html", {"course": course})

    form = LessonForm(request.POST or None, request.FILES or None)

    if request.method == "POST" and form.is_valid():

        lesson = form.save(commit=False)
        lesson.course = course
        lesson.save()

        course.total_duration = sum(l.duration for l in lessons)
        course.save()

        return redirect("add_lesson", course_id=course.id)

    return render(request, "courses/add_lesson.html", {
        "form": form,
        "course": course,
        "lessons": lessons
    })


@login_required(login_url='login')
def edit_lesson(request, lesson_id):

    lesson = get_object_or_404(Lesson, id=lesson_id)

    if lesson.course.tutor != request.user:
        return render(request, "denied.html")

    form = LessonForm(request.POST or None, request.FILES or None, instance=lesson)

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("add_lesson", course_id=lesson.course.id)

    return render(request, "courses/edit_lesson.html", {
        "form": form,
        "lesson": lesson
    })


# =========================================================
# COURSE VIEW (ALL USERS)
# =========================================================
@login_required(login_url='login')
def course_list(request):

    if request.user.role == "ta":
        courses = request.user.assigned_courses.all()

    elif request.user.role == "tutor":
        courses = Course.objects.filter(tutor=request.user)

    else:
        courses = Course.objects.all()

    # ✅ ADD THIS
    enrolled_courses = []

    if request.user.role == "student":
        enrolled_courses = Enrollment.objects.filter(
            student=request.user
        ).values_list("course_id", flat=True)

    return render(request, "courses/course_list.html", {
        "courses": courses,
        "enrolled_courses": enrolled_courses
    })
from .models import Enrollment   # ✅ ADD THIS IMPORT

@login_required(login_url='login')
def course_detail(request, course_id):

    course = get_object_or_404(Course, id=course_id)

    lessons = Lesson.objects.filter(course=course)
    quizzes = Quiz.objects.filter(course=course)

    # 🔥 FETCH TAs
    tas = User.objects.filter(
        role="ta",
        assigned_courses=course
    )

    # =========================
    # ENROLLMENT CHECK
    # =========================
    is_enrolled = False

    if request.user.role == "student":
        is_enrolled = Enrollment.objects.filter(
            student=request.user,
            course=course
        ).exists()

    # =========================
    # QUIZ SCORES (STUDENT)
    # =========================
    quiz_scores = {}

    if request.user.role == "student" and is_enrolled:

        for quiz in quizzes:

            attempts = QuizAttempt.objects.filter(
                quiz=quiz,
                student=request.user,
                completed=True
            ).order_by("-ended_at")

            if attempts.exists():

                total_attempts = attempts.count()

                if total_attempts >= quiz.attempts_allowed:
                    best = attempts.order_by("-score").first()
                    quiz_scores[quiz.id] = best.score
                else:
                    latest = attempts.first()
                    quiz_scores[quiz.id] = latest.score

            else:
                quiz_scores[quiz.id] = None

    # =========================
    # BASE CONTEXT
    # =========================
    context = {
        "course": course,
        "lessons": lessons,
        "quizzes": quizzes,
        "tas": tas,
        "quiz_scores": quiz_scores,
        "is_enrolled": is_enrolled
    }

    # =========================
    # STUDENT PROGRESS
    # =========================
    if request.user.role == "student" and is_enrolled:

        completed_lessons = LessonCompletion.objects.filter(
            student=request.user,
            lesson__course=course
        )

        total_lessons = lessons.count()
        completed_count = completed_lessons.count()

        progress_percent = int((completed_count / total_lessons) * 100) if total_lessons else 0

        context.update({
            "completed_lessons": completed_lessons.values_list("lesson_id", flat=True),
            "completed_count": completed_count,
            "total_lessons": total_lessons,
            "progress_percent": progress_percent
        })

    # =========================
    # TUTOR ANALYTICS (UPDATED)
    # =========================
    elif request.user.role == "tutor" and course.tutor == request.user:

        from django.db.models import Avg

        total_lessons = lessons.count()
        total_quizzes = quizzes.count()

        # ✅ CORRECT STUDENT COUNT
        total_students = Enrollment.objects.filter(
            course=course
        ).count()

        # ✅ BONUS: STUDENT LIST (for future use)
        enrolled_students = Enrollment.objects.filter(
            course=course
        ).select_related("student")

        # Avg score (keep same for now)
        attempts = QuizAttempt.objects.filter(
            quiz__course=course,
            completed=True
        )

        avg_score = attempts.aggregate(avg=Avg("score"))["avg"] or 0

        context.update({
            "total_lessons": total_lessons,
            "total_quizzes": total_quizzes,
            "avg_score": int(avg_score),
            "total_students": total_students,
            "enrolled_students": enrolled_students   # 🔥 BONUS
        })

    return render(request, "courses/course_detail.html", context)

# =========================================================
# LESSON VIEW + DOUBTS
# =========================================================

@login_required(login_url='login')
def lesson_detail(request, lesson_id):

    lesson = get_object_or_404(Lesson, id=lesson_id)

    if request.user.role == "ta":
        if lesson.course not in request.user.assigned_courses.all():
            return render(request, "denied.html")

    lessons = list(Lesson.objects.filter(course=lesson.course).order_by("id"))

    try:
        index = lessons.index(lesson)
    except ValueError:
        index = 0

    prev_lesson = lessons[index - 1] if index > 0 else None
    next_lesson = lessons[index + 1] if index < len(lessons) - 1 else None

    if request.user.role == "student":
        LessonCompletion.objects.get_or_create(
            student=request.user,
            lesson=lesson
        )

    doubts = Doubt.objects.filter(lesson=lesson).order_by("-created_at")

    return render(request, "courses/lesson_detail.html", {
        "lesson": lesson,
        "prev_lesson": prev_lesson,
        "next_lesson": next_lesson,
        "doubts": doubts
    })


# =========================================================
# QUIZ MANAGEMENT
# =========================================================

@login_required(login_url='login')
def create_quiz(request, course_id):

    course = get_object_or_404(Course, id=course_id)

    form = QuizForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        quiz = form.save(commit=False)
        quiz.course = course
        quiz.save()

        form.save_m2m()

        return redirect("add_question", quiz_id=quiz.id)

    form.fields["required_lessons"].queryset = Lesson.objects.filter(course=course)

    return render(request, "courses/create_quiz.html", {
        "form": form,
        "course": course
    })


@login_required(login_url='login')
def add_question(request, quiz_id):

    quiz = get_object_or_404(Quiz, id=quiz_id)

    if quiz.course.tutor != request.user:
        return render(request, "denied.html")

    questions = QuizQuestion.objects.filter(quiz=quiz)

    if questions.count() >= quiz.total_questions:
        return render(request, "courses/add_question.html", {
            "quiz": quiz,
            "questions": questions,
            "limit_reached": True
        })

    form = QuestionForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        question = form.save(commit=False)
        question.course = quiz.course
        question.created_by = request.user
        question.save()

        QuizQuestion.objects.create(quiz=quiz, question=question)

        return redirect("add_question", quiz_id=quiz.id)

    return render(request, "courses/add_question.html", {
        "quiz": quiz,
        "form": form,
        "questions": questions
    })


# =========================================================
# QUIZ ATTEMPT
# =========================================================

@login_required(login_url='login')
def start_quiz(request, quiz_id):
    if request.user.role != "student":
        return render(request, "denied.html")
    quiz = get_object_or_404(Quiz, id=quiz_id)

    required_lessons = quiz.required_lessons.all()

    completed = LessonCompletion.objects.filter(
        student=request.user,
        lesson__in=required_lessons
    ).count()

    if completed < required_lessons.count():
        return render(request, "courses/quiz_locked.html", {
            "quiz": quiz,
            "required": required_lessons.count(),
            "completed": completed
        })

    if quiz.is_final:
        total = Lesson.objects.filter(course=quiz.course)
        completed_total = LessonCompletion.objects.filter(
            student=request.user,
            lesson__in=total
        ).count()

        if completed_total < total.count():
            return render(request, "courses/quiz_locked.html", {
                "quiz": quiz,
                "required": total.count(),
                "completed": completed_total
            })

    attempts = QuizAttempt.objects.filter(
        quiz=quiz,
        student=request.user
    ).count()

    if attempts >= quiz.attempts_allowed:
        return render(request, "courses/quiz_limit.html", {
            "quiz": quiz,
            "attempts": attempts
        })

    attempt = QuizAttempt.objects.create(
        quiz=quiz,
        student=request.user
    )

    questions = list(QuizQuestion.objects.filter(quiz=quiz))
    random.shuffle(questions)
    questions = questions[:quiz.total_questions]

    return render(request, "courses/start_quiz.html", {
        "quiz": quiz,
        "questions": questions,
        "attempt": attempt
    })


@login_required(login_url='login')
def submit_quiz(request, attempt_id):
    if request.user.role != "student":
        return render(request, "denied.html")

    attempt = get_object_or_404(QuizAttempt, id=attempt_id)

    if request.method == "POST":

        total_score = 0

        for key, value in request.POST.items():

            if key.startswith("question_"):

                qid = key.split("_")[1]
                question = Question.objects.get(id=qid)

                selected = int(value)
                is_correct = selected == question.correct_option

                marks = question.marks if is_correct else 0

                StudentAnswer.objects.create(
                    attempt=attempt,
                    question=question,
                    selected_option=selected,
                    is_correct=is_correct,
                    marks_awarded=marks
                )

                total_score += marks

        attempt.score = total_score
        attempt.completed = True
        attempt.ended_at = timezone.now()
        attempt.save()

        return redirect("quiz_result", attempt_id=attempt.id)


@login_required(login_url='login')
def quiz_result(request, attempt_id):
    if request.user.role != "student":
        return render(request, "denied.html")

    attempt = get_object_or_404(QuizAttempt, id=attempt_id)

    answers = StudentAnswer.objects.filter(attempt=attempt)

    return render(request, "courses/quiz_result.html", {
        "attempt": attempt,
        "answers": answers
    })


# =========================================================
# QUESTIONS MANAGEMENT
# =========================================================

@login_required(login_url='login')
def delete_question(request, question_id):

    question = get_object_or_404(Question, id=question_id)
    quiz_question = QuizQuestion.objects.get(question=question)

    if quiz_question.quiz.course.tutor != request.user:
        return render(request, "denied.html")

    quiz_id = quiz_question.quiz.id

    quiz_question.delete()
    question.delete()

    return redirect("add_question", quiz_id=quiz_id)


@login_required(login_url='login')
def edit_question(request, question_id):

    question = get_object_or_404(Question, id=question_id)

    if question.created_by != request.user:
        return render(request, "denied.html")

    quiz_question = QuizQuestion.objects.get(question=question)
    quiz_id = quiz_question.quiz.id

    form = QuestionForm(request.POST or None, instance=question)

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("add_question", quiz_id=quiz_id)

    return render(request, "courses/edit_question.html", {
        "form": form,
        "question": question
    })


# =========================================================
# DOUBTS (STUDENT ↔ TA)
# =========================================================

@login_required(login_url='login')
def add_doubt(request, lesson_id):

    if request.user.role != "student":
        return render(request, "denied.html")

    lesson = get_object_or_404(Lesson, id=lesson_id)

    if request.method == "POST":
        Doubt.objects.create(
            lesson=lesson,
            student=request.user,
            question=request.POST.get("question")
        )

    return redirect("lesson_detail", lesson_id=lesson.id)


@login_required(login_url='login')
def answer_doubt(request, doubt_id):

    if request.user.role != "ta":
        return render(request, "denied.html")

    doubt = get_object_or_404(Doubt, id=doubt_id)

    if doubt.lesson.course not in request.user.assigned_courses.all():
        return render(request, "denied.html")

    if request.method == "POST":

        doubt.answer = request.POST.get("answer")
        doubt.answered_by = request.user
        doubt.status = "answered"
        doubt.answered_at = timezone.now()
        doubt.save()

    return redirect("lesson_detail", lesson_id=doubt.lesson.id)


# =========================================================
# QUIZ ISSUE SYSTEM (TA REVIEW)
# =========================================================

@login_required(login_url='login')
def raise_issue(request, attempt_id, question_id):

    if request.user.role != "student":
        return render(request, "denied.html")

    attempt = get_object_or_404(QuizAttempt, id=attempt_id, student=request.user)
    question = get_object_or_404(Question, id=question_id)

    if request.method == "POST":

        issue_text = request.POST.get("issue_text", "").strip()

        # ❌ empty check
        if not issue_text:
            messages.error(request, "Please enter issue description.")
            return redirect("quiz_result", attempt_id=attempt.id)

        # ❌ duplicate check
        existing_issue = QuizIssue.objects.filter(
            attempt=attempt,
            question=question,
            student=request.user
        ).first()

        if existing_issue:
            messages.error(request, "Issue already reported for this question.")
        else:
            QuizIssue.objects.create(
                attempt=attempt,
                question=question,
                student=request.user,
                issue_text=issue_text
            )
            messages.success(request, "Issue reported successfully.")

    return redirect("quiz_result", attempt_id=attempt.id)

@login_required(login_url='login')
def ta_issues(request):

    if request.user.role != "ta":
        return render(request, "denied.html")

    courses = request.user.assigned_courses.all()

    issues = QuizIssue.objects.filter(
        question__course__in=courses,
        status="pending"
    ).select_related("question", "student", "attempt").order_by("-created_at")

    # attach student answer to each issue
    for issue in issues:
        issue.student_answer = StudentAnswer.objects.filter(
            attempt=issue.attempt,
            question=issue.question
        ).first()

    return render(request, "dashboard/ta_issues.html", {
        "issues": issues
    })

@login_required(login_url='login')
def resolve_issue(request, issue_id):

    if request.user.role != "ta":
        return render(request, "denied.html")

    issue = get_object_or_404(QuizIssue, id=issue_id)

    if issue.question.course not in request.user.assigned_courses.all():
        return render(request, "denied.html")

    if request.method == "POST":

        action = request.POST.get("action")
        note = request.POST.get("note")

        issue.reviewed_by = request.user
        issue.resolution_note = note

        if action == "accept":
            issue.status = "resolved"

            answer = StudentAnswer.objects.filter(
                attempt=issue.attempt,
                question=issue.question
            ).first()

            if answer:
                answer.is_correct = True
                answer.marks_awarded = issue.question.marks
                answer.save()

        else:
            issue.status = "rejected"

        issue.save()

    return redirect("ta_issues")
@login_required(login_url='login')
def view_quiz(request, quiz_id):

    quiz = get_object_or_404(Quiz, id=quiz_id)

    questions = QuizQuestion.objects.filter(quiz=quiz)

    return render(request, "courses/view_quiz.html", {
        "quiz": quiz,
        "questions": questions
    })



@login_required(login_url='login')
def enroll_course(request, course_id):

    if request.user.role != "student":
        return render(request, "denied.html")

    course = get_object_or_404(Course, id=course_id)

    Enrollment.objects.get_or_create(
        student=request.user,
        course=course
    )

    return redirect("course_detail", course_id=course.id)
