from django.urls import path
from . import views

urlpatterns = [

    # ================================
    # COURSE
    # ================================
    path('', views.course_list, name="course_list"),
    path('create/', views.create_course, name="create_course"),
    path('<int:course_id>/', views.course_detail, name="course_detail"),
    path('edit-course/<int:course_id>/', views.edit_course, name="edit_course"),
    path('enroll/<int:course_id>/', views.enroll_course, name='enroll_course'),
    # ================================
    # LESSON
    # ================================
    path('add-lesson/<int:course_id>/', views.add_lesson, name="add_lesson"),
    path('edit-lesson/<int:lesson_id>/', views.edit_lesson, name="edit_lesson"),
    path('lesson/<int:lesson_id>/', views.lesson_detail, name="lesson_detail"),

    # ================================
    # QUIZ
    # ================================
    path('create-quiz/<int:course_id>/', views.create_quiz, name="create_quiz"),
    path('add-question/<int:quiz_id>/', views.add_question, name="add_question"),
    path('edit-question/<int:question_id>/', views.edit_question, name="edit_question"),
    path('delete-question/<int:question_id>/', views.delete_question, name="delete_question"),
    path("quiz/<int:quiz_id>/view/", views.view_quiz, name="view_quiz"),
    path('quiz/<int:quiz_id>/start/', views.start_quiz, name="start_quiz"),
    path('quiz/submit/<int:attempt_id>/', views.submit_quiz, name="submit_quiz"),
    path('quiz/result/<int:attempt_id>/', views.quiz_result, name="quiz_result"),

    # ================================
    # DOUBTS
    # ================================
    path('add-doubt/<int:lesson_id>/', views.add_doubt, name="add_doubt"),
    path('answer-doubt/<int:doubt_id>/', views.answer_doubt, name="answer_doubt"),

    # ================================
    # ISSUES (TA)
    # ================================
    path('raise-issue/<int:attempt_id>/<int:question_id>/', views.raise_issue, name="raise_issue"),
    path('ta/issues/', views.ta_issues, name="ta_issues"),
    path('resolve-issue/<int:issue_id>/', views.resolve_issue, name="resolve_issue"),
]