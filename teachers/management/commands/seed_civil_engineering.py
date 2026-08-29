from django.core.management.base import BaseCommand
from teachers.models import Program, Semester, Subject

class Command(BaseCommand):
    help = "Seeds the Purbanchal University Bachelor of Civil Engineering 8-semester curriculum"

    def handle(self, *args, **options):
        # 1. Get or create Program
        program, created = Program.objects.get_or_create(
            name="Bachelor of Civil Engineering",
            defaults={"department": "Civil"}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Created Program: {program}"))
        else:
            self.stdout.write(self.style.WARNING(f"Program {program} already exists."))

        # 2. Get or create Semesters 1 to 8
        for num in range(1, 9):
            sem, s_created = Semester.objects.get_or_create(
                program=program,
                semester_number=num
            )
            if s_created:
                self.stdout.write(self.style.SUCCESS(f"Created Semester {num} for {program.name}"))

        # 3. Official Purbanchal University BE Civil Engineering subjects
        # Schema: (semester_num, code, name, credits, type)
        courses_data = [
            # Semester 1
            (1, "MTH101", "Engineering Mathematics I", 3, "Theory"),
            (1, "DRW101", "Engineering Drawing I", 3, "Practical"),
            (1, "CHM101", "Engineering Chemistry", 3, "Theory"),
            (1, "THM101", "Fundamentals of Thermodynamics & Heat Transfer", 3, "Theory"),
            (1, "CMP101", "Computer Programming", 3, "Lab"),
            (1, "WSP101", "Workshop Technology", 3, "Practical"),

            # Semester 2
            (2, "APM102", "Applied Mechanics", 3, "Theory"),
            (2, "MTH102", "Engineering Mathematics II", 3, "Theory"),
            (2, "PHY102", "Engineering Physics", 3, "Theory"),
            (2, "ELC102", "Basic Electronics Engineering", 3, "Theory"),
            (2, "DRW102", "Engineering Drawing II", 3, "Practical"),
            (2, "ELE102", "Basic Electrical Engineering", 3, "Theory"),

            # Semester 3
            (3, "CEM201", "Civil Engineering Materials", 3, "Theory"),
            (3, "MTH201", "Engineering Mathematics III", 3, "Theory"),
            (3, "APM201", "Applied Mechanics (Dynamics)", 3, "Theory"),
            (3, "GLG201", "Engineering Geology I", 3, "Theory"),
            (3, "STR201", "Strength of Materials", 3, "Theory"),
            (3, "SUR201", "Surveying I", 3, "Practical"),
            (3, "FLM201", "Fluid Mechanics", 3, "Theory"),

            # Semester 4
            (4, "PRB202", "Probability & Statistics", 3, "Theory"),
            (4, "SUR202", "Surveying II", 3, "Practical"),
            (4, "HYD202", "Hydraulics", 3, "Theory"),
            (4, "STR202", "Theory of Structure I", 3, "Theory"),
            (4, "CON202", "Concrete Technology and Masonry Structures", 3, "Theory"),
            (4, "DRW202", "Civil Engineering Drawing", 3, "Practical"),
            (4, "ENG202", "English for Technical Communication", 3, "Theory"),

            # Semester 5
            (5, "STR301", "Theory of Structures II", 3, "Theory"),
            (5, "WSE301", "Water Supply Engineering", 3, "Theory"),
            (5, "HDR301", "Engineering Hydrology", 3, "Theory"),
            (5, "NUM301", "Numerical Methods", 3, "Theory"),
            (5, "FND301", "Foundation Engineering", 3, "Theory"),

            # Semester 6
            (6, "STR302", "Design of Steel and Timber Structures", 3, "Theory"),
            (6, "ENG302", "Technical Communication", 3, "Theory"),
            (6, "ECN302", "Engineering Economics", 3, "Theory"),
            (6, "BLD302", "Building Technology", 3, "Theory"),
            (6, "SAN302", "Sanitary Engineering", 3, "Theory"),
            (6, "TRN302", "Transportation Engineering I", 3, "Theory"),
            (6, "IRR302", "Irrigation and Drainage", 3, "Theory"),

            # Semester 7
            (7, "HDP401", "Hydropower Engineering", 3, "Theory"),
            (7, "PRJ401", "Project Engineering", 3, "Theory"),
            (7, "TRN401", "Transportation Engineering II", 3, "Theory"),
            (7, "EST401", "Estimating & Costing", 3, "Theory"),
            (7, "RCC401", "Design of RCC Structure", 3, "Theory"),

            # Semester 8
            (8, "CMP402", "Computational Techniques in Civil Engineering", 3, "Theory"),
            (8, "PRP402", "Engineering Professional Practice", 3, "Theory"),
            (8, "ENV402", "Technology Environment and Society", 3, "Theory"),
            (8, "MNG402", "Construction Management", 3, "Theory"),
            (8, "PRJ402", "Project (Part II)", 4, "Project"),
        ]

        # 4. Insert subjects safely using get_or_create
        subj_created = 0
        for semester_num, code, name, credits, course_type in courses_data:
            subj, s_created = Subject.objects.get_or_create(
                subject_code=code,
                program=program.name,
                defaults={
                    "subject_name": name,
                    "credit_hours": credits,
                    "semester": semester_num,
                    "department": "Civil",
                    "program_ref": program,
                    "course_type": course_type,
                    "status": "Active"
                }
            )
            if s_created:
                subj_created += 1

        self.stdout.write(self.style.SUCCESS(f"Seeding finished. Created {subj_created} new subjects."))
