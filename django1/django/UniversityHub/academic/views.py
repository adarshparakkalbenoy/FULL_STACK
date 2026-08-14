from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from rest_framework import viewsets
from .models import Department, Course, Student
from .forms import StudentForm
from .serializer import CourseSerializer, StudentSerializer
from rest_framework.permissions import IsAuthenticated

def hello_world(request):
    return HttpResponse("Welcome to University Hub!")


def student_create(request):
    if request.method == 'POST':
        # 1. Bind data to the form
        form = StudentForm(request.POST)

        # 2. Validation check
        if form.is_valid():
            # get login fields safely
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '').strip()
            email = request.POST.get('email', '').strip()

            # validate login fields first
            if not username or not password or not email:
                return render(request, 'academic/student_form.html', {
                    'form': form,
                    'error': 'All login fields required'
                })

            # prevent duplicate username crash
            if User.objects.filter(username=username).exists():
                return render(request, 'academic/student_form.html', {
                    'form': form,
                    'error': 'Username already exists'
                })

            # 3. Create user first
            user = User.objects.create_user(
                username=username,
                password=password,
                email=email
            )

            # THEN create student object
            student = form.save(commit=False)
            student.user = user
            student.save()
            form.save_m2m()

            # 4. Redirect (Post-Redirect-Get pattern)
            return redirect('course_list')

    else:
        # GET request: Create empty form
        form = StudentForm()

    return render(
        request,
        'academic/student_form.html',
        {'form': form}
    )


def department_detail(request, id):
    department = get_object_or_404(Department, id=id)
    courses = department.courses.all()
    return render(
        request,
        'academic/course_list.html',
        {'courses': courses, 'department': department}
    )


def register_user(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = UserCreationForm()
        
    return render(
        request, 
        'registration/register.html', 
        {'form': form}
    )


# 1. The @login_required Decorator
# If a guest tries to access this, they are redirected to the Login page automatically.
@login_required
def course_list(request):
    courses = Course.objects.all()

    return render(
        request,
        "academic/course_list.html",
        {"courses": courses}
    )


# 2. Custom Permission Checks
# Define a check function: Returns True if user is a Staff member
def is_admin(user):
    return user.is_staff


@user_passes_test(is_admin)
def delete_student(request, id):
    # Only Staff can reach this code
    student = Student.objects.get(id=id)
    if student.user:
        student.user.delete()
    else:
        student.delete()
    return redirect('course_list')


@login_required
def student_profile(request, id):
    # 1. Fetch the requested profile
    profile = Student.objects.get(id=id)
    # 2. Check if the logged-in user matches the profile owner
    # (Assuming we linked the Student model to the User model)
    if request.user != profile.user:
        return HttpResponseForbidden("You are not authorized to view this profile.")
    return HttpResponse("Profile allowed")


def api_course_list(request):
    # 1. Get data
    courses = Course.objects.all()

    # 2. Convert Python Objects to Dictionary (Serialization)
    # We cannot send Python objects directly over the internet.
    data = {
        'count': courses.count(),
        'results': list(courses.values('name', 'code', 'credits'))
    }

    # 3. Return JSON Response (Not HTML)
    return JsonResponse(data)


# This ONE class handles GET (List), GET (Detail), POST, PUT, and DELETE
class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]  


