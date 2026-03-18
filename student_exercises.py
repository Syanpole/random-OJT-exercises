student_info = input("Student information: ")
exercise_data = input("Exercises completed: ")

# Read student names keyed by id
students = {}
with open(student_info) as f:
    next(f)  # skip header
    for line in f:
        parts = line.strip().split(";")
        sid, first, last = parts[0], parts[1], parts[2]
        students[sid] = f"{first.capitalize()} {last.capitalize()}"

# Read exercises and sum totals per student id
exercises = {}
with open(exercise_data) as f:
    next(f)  # skip header
    for line in f:
        parts = line.strip().split(";")
        sid = parts[0]
        total = sum(int(x) for x in parts[1:])
        exercises[sid] = total

# Sort students by total exercises descending and print with rank
ranked = sorted(students.items(), key=lambda item: exercises.get(item[0], 0), reverse=True)
print(f"\n{'Rank':<6} {'Name':<25} {'Exercises':>9}")
print("-" * 42)
for rank, (sid, name) in enumerate(ranked, start=1):
    total = exercises.get(sid, 0)
    print(f"{rank:<6} {name:<25} {total:>9}")

# Search for a specific student's score
print()
search = input("Search student name (or press Enter to skip): ").strip().lower()
if search:
    found = [(name, exercises.get(sid, 0))
             for sid, name in students.items()
             if search in name.lower()]
    if found:
        for name, total in found:
            print(f"{name}: {total} exercises")
    else:
        print("No student found matching that name.")
