from django import forms
from django.contrib.auth.models import User
from teachers.models import Teacher, Subject

class TeacherForm(forms.ModelForm):
    academic_year = forms.CharField(
        max_length=20,
        initial="2082/83",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "e.g. 2082/83"})
    )
    semesters = forms.MultipleChoiceField(
        choices=[(str(i), f"Semester {i}") for i in range(1, 9)],
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        required=False
    )
    courses = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.filter(status="Active"),
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        required=False
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control form-control-sm", "placeholder": "Leave blank to generate one"}),
        required=False,
        help_text="If blank, a random password is generated and shown once."
    )

    class Meta:
        model = Teacher
        fields = [
            "teacher_id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "date_of_birth",
            "qualification",
            "department",
            "role",
            "status"
        ]
        widgets = {
            "teacher_id": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "first_name": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "last_name": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "email": forms.EmailInput(attrs={"class": "form-control form-control-sm"}),
            "phone": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "date_of_birth": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "form-control form-control-sm", "type": "date"},
            ),
            "qualification": forms.TextInput(attrs={"class": "form-control form-control-sm"}),
            "department": forms.Select(attrs={"class": "form-select form-select-sm", "id": "id_department"}),
            "role": forms.Select(attrs={"class": "form-select form-select-sm", "id": "id_role"}),
            "status": forms.Select(attrs={"class": "form-select form-select-sm"}),
        }

    def __init__(self, *args, hod=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.hod = hod
        self._original_role = self.instance.role if self.instance.pk else None
        if self.instance.pk:
            self.fields["password"].widget.attrs["placeholder"] = "Leave blank to keep current"
            self.fields["password"].help_text = "If blank, the password is unchanged."
        self.fields["date_of_birth"].required = False
        self.fields["date_of_birth"].input_formats = ["%Y-%m-%d"]
        if not hod:
            return
        self.fields["department"].initial = hod.department
        self.fields["department"].disabled = True
        self.fields["department"].required = False
        self.fields["courses"].queryset = Subject.objects.filter(
            status="Active",
            department=hod.department,
        )
        editing_self = bool(self.instance.pk and self.instance.pk == hod.pk)
        if editing_self:
            self.fields["role"].disabled = True
            self.fields["role"].required = False
        else:
            self.fields["role"].choices = [("TEACHER", "Teacher")]
            self.fields["role"].initial = "TEACHER"

    def clean_courses(self):
        courses = self.cleaned_data.get("courses") or []
        if self.hod:
            off_dept = [c for c in courses if c.department != self.hod.department]
            if off_dept:
                raise forms.ValidationError(
                    "You can only assign subjects in your department."
                )
        return courses

    def save(self, commit=True):
        teacher = super().save(commit=False)
        if self.hod:
            teacher.department = self.hod.department
            if not self._original_role:
                teacher.role = "TEACHER"
            elif self.instance.pk == self.hod.pk:
                teacher.role = "HOD"
            elif self._original_role == "SUPERVISOR":
                teacher.role = "TEACHER"
            else:
                teacher.role = self._original_role
        if commit:
            teacher.save()
            self.save_m2m()
        return teacher
