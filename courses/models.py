from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


# =========================================================
# 1. CORE MODELS
# =========================================================

class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


# =========================================================
# 2. COURSE STRUCTURE
# =========================================================

class Course(models.Model):

    tutor = models.ForeignKey(User, on_delete=models.CASCADE)

    title = models.CharField(max_length=200)
    description = models.TextField()

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)

    total_duration = models.IntegerField(default=0)
    num_lessons = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Lesson(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="lessons"
    )

    title = models.CharField(max_length=200)
    duration = models.IntegerField()

    text_content = models.TextField(blank=True, null=True)

    pdf_file = models.FileField(
        upload_to="lesson_pdfs/",
        blank=True,
        null=True
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.title

class Enrollment(models.Model):
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "course")

    def __str__(self):
        return f"{self.student} -> {self.course}"
# =========================================================
# 3. QUIZ SYSTEM
# =========================================================

class Quiz(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="quizzes"
    )

    title = models.CharField(max_length=200)

    required_lessons = models.ManyToManyField(
        Lesson,
        blank=True,
        help_text="Lessons required before attempting quiz"
    )

    time_limit = models.IntegerField(help_text="Time in minutes")
    total_questions = models.IntegerField()

    attempts_allowed = models.IntegerField(default=1)
    is_final = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Question(models.Model):

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    text = models.TextField()

    option1 = models.CharField(max_length=200)
    option2 = models.CharField(max_length=200)
    option3 = models.CharField(max_length=200)
    option4 = models.CharField(max_length=200)

    correct_option = models.IntegerField()
    marks = models.IntegerField(default=1)

    explanation = models.TextField(blank=True)

    difficulty = models.CharField(
        max_length=10,
        choices=[
            ("easy", "Easy"),
            ("medium", "Medium"),
            ("hard", "Hard"),
        ],
        default="medium"
    )

    created_by = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.text[:50]


class QuizQuestion(models.Model):

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.quiz.title} - {self.question.text[:30]}"


# =========================================================
# 4. STUDENT TRACKING
# =========================================================

class LessonCompletion(models.Model):

    student = models.ForeignKey(User, on_delete=models.CASCADE)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)

    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student", "lesson")


class QuizAttempt(models.Model):

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE)

    student = models.ForeignKey(User, on_delete=models.CASCADE)

    score = models.IntegerField(default=0)

    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.student} - {self.quiz.title}"


class StudentAnswer(models.Model):

    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)

    selected_option = models.IntegerField()

    is_correct = models.BooleanField(default=False)
    marks_awarded = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.attempt.student} - {self.question.text[:30]}"


class CourseReport(models.Model):

    student = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)

    quiz_score = models.IntegerField(default=0)
    assignment_score = models.IntegerField(default=0)
    final_score = models.IntegerField(default=0)

    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} - {self.course.title}"


# =========================================================
# 5. INTERACTION SYSTEM (TA + STUDENT)
# =========================================================

class Doubt(models.Model):

    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="doubts"
    )

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="student_doubts"
    )

    question = models.TextField()
    answer = models.TextField(blank=True)

    answered_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="answered_doubts"
    )

    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("answered", "Answered"),
        ],
        default="pending",
        db_index=True
    )

    answered_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student} - {self.question[:30]}"


class QuizIssue(models.Model):

    attempt = models.ForeignKey(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name="issues"
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="issues"
    )

    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="quiz_issues"
    )

    issue_text = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("resolved", "Resolved"),
            ("rejected", "Rejected"),
        ],
        default="pending",
        db_index=True
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_issues"
    )

    resolution_note = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("attempt", "question", "student")

    def __str__(self):
        return f"Issue - {self.question.text[:30]}"