from django.contrib import admin
from .models import (
    Course,
    Lesson,
    Subject,
    Quiz,
    Question,
    QuizQuestion,
    QuizAttempt,
    StudentAnswer,
    CourseReport
)


admin.site.register(Course)
admin.site.register(Lesson)
admin.site.register(Subject)


class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "time_limit", "total_questions", "is_final")


admin.site.register(Quiz, QuizAdmin)


class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "course", "difficulty", "marks")
    search_fields = ("text",)


admin.site.register(Question, QuestionAdmin)

admin.site.register(QuizQuestion)
admin.site.register(QuizAttempt)
admin.site.register(StudentAnswer)
admin.site.register(CourseReport)