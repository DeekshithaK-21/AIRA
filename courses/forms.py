from django import forms
from .models import Course, Lesson, Quiz, Question


# ================================
# COURSE FORM
# ================================
class CourseForm(forms.ModelForm):

    class Meta:
        model = Course
        fields = [
            "title",
            "description",
            "subject",
            "num_lessons"
        ]


# ================================
# LESSON FORM
# ================================
class LessonForm(forms.ModelForm):

    class Meta:
        model = Lesson
        fields = [
            "title",
            "duration",
            "text_content",
            "pdf_file",
        ]


# ================================
# QUIZ FORM
# ================================
class QuizForm(forms.ModelForm):

    class Meta:
        model = Quiz
        fields = [
            "title",
            "required_lessons",
            "time_limit",
            "total_questions",
            "attempts_allowed",
            "is_final",
        ]

        widgets = {
            "required_lessons": forms.SelectMultiple(attrs={
                "class": "select2"
            })
        }


# ================================
# QUESTION FORM
# ================================
class QuestionForm(forms.ModelForm):

    class Meta:
        model = Question
        fields = [
            "text",
            "option1",
            "option2",
            "option3",
            "option4",
            "correct_option",
            "marks",
            "explanation",
            "difficulty"
        ]

        widgets = {
            "text": forms.Textarea(attrs={"rows": 3}),
            "explanation": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_correct_option(self):
        value = self.cleaned_data.get("correct_option")
        if value not in [1, 2, 3, 4]:
            raise forms.ValidationError("Correct option must be 1–4")
        return value