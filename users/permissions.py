def is_student(user):
    return user.role == "student"


def is_tutor(user):
    return user.role == "tutor"


def is_ta(user):
    return user.role == "ta"


def is_admin(user):
    return user.is_superuser or user.role == "admin"