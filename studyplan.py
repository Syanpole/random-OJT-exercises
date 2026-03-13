import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta

# Create workbook
wb = openpyxl.Workbook()
ws1 = wb.active
ws1.title = "Study Schedule"

# Create additional sheets
ws2 = wb.create_sheet("Daily Time Blocks")
ws3 = wb.create_sheet("Progress Tracker")
ws4 = wb.create_sheet("Study Tips & Routine")

# ============ STYLING ============
header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
header_font = Font(bold=True, color="FFFFFF", size=12)
green_fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
yellow_fill = PatternFill(start_color="FFC000", end_color="FFC000", fill_type="solid")
blue_fill = PatternFill(start_color="5B9BD5", end_color="5B9BD5", fill_type="solid")
red_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
light_fill = PatternFill(start_color="E7E6E6", end_color="E7E6E6", fill_type="solid")
thin_border = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)

def style_header(row):
    for cell in row:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border

def style_row(row, fill_color=None):
    for cell in row:
        cell.border = thin_border
        cell.alignment = Alignment(vertical='center', wrap_text=True)
        if fill_color:
            cell.fill = fill_color

# ============ SHEET 1: STUDY SCHEDULE ============
ws1.column_dimensions['A'].width = 5
ws1.column_dimensions['B'].width = 12
ws1.column_dimensions['C'].width = 15
ws1.column_dimensions['D'].width = 35
ws1.column_dimensions['E'].width = 45
ws1.column_dimensions['F'].width = 25
ws1.column_dimensions['G'].width = 15

headers1 = ["#", "Week", "Dates", "Phase", "Focus Area", "Study Window", "Status"]
ws1.append(headers1)
style_header(ws1[1])

study_plan = [
    (1, "Week 1", "Mar 4-10", "🟢 Foundation", "Course Intro & Pre-Assessment", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (2, "Week 2", "Mar 11-17", "🟢 Foundation", "Domain 1: Security Principles", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (3, "Week 3", "Mar 18-24", "🟢 Foundation", "Domain 1 Review + Flash Cards", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (4, "Week 4", "Mar 25-31", "🟡 Core Domains", "Domain 3: Access Control Concepts", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (5, "Week 5", "Apr 1-7", "🟡 Core Domains", "Domain 3 Continued + Practice", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (6, "Week 6", "Apr 8-14", "🟡 Core Domains", "Domain 4: Network Security", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (7, "Week 7", "Apr 15-21", "🟡 Core Domains", "Domain 4 Continued + Labs", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (8, "Week 8", "Apr 22-28", "🟡 Core Domains", "Domain 2: Incident Response", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (9, "Week 9", "Apr 29-May 5", "🟡 Core Domains", "Domain 5: Security Operations", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (10, "Week 10", "May 6-12", "🔵 Application", "Case Study: JavaSip", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (11, "Week 11", "May 13-19", "🔴 Final Prep", "Practice Exams + Weak Areas", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (12, "Week 12", "May 20-26", "🔴 Final Prep", "Flash Cards + Final Review", "5:00-7:00 AM + 7:30-9:30 PM", "Not Started"),
    (13, "Buffer", "May 27-28", "🔴 Exam Prep", "Light Review + Rest", "As Needed", "Not Started"),
    (14, "EXAM", "May 29", "🎯 EXAM DAY", "Security Certification Exam", "Exam Time", "Not Started"),
]

for row in study_plan:
    ws1.append(row)
    style_row(ws1[ws1.max_row])

# Apply phase colors
for row in range(2, ws1.max_row + 1):
    phase_cell = ws1[f"D{row}"].value
    if "🟢" in str(phase_cell):
        ws1[f"D{row}"].fill = green_fill
    elif "🟡" in str(phase_cell):
        ws1[f"D{row}"].fill = yellow_fill
    elif "🔵" in str(phase_cell):
        ws1[f"D{row}"].fill = blue_fill
    elif "🔴" in str(phase_cell) or "🎯" in str(phase_cell):
        ws1[f"D{row}"].fill = red_fill

# ============ SHEET 2: DAILY TIME BLOCKS ============
ws2.column_dimensions['A'].width = 12
ws2.column_dimensions['B'].width = 15
ws2.column_dimensions['C'].width = 25
ws2.column_dimensions['D'].width = 35
ws2.column_dimensions['E'].width = 12
ws2.column_dimensions['F'].width = 20

headers2 = ["Date", "Day", "Time Block", "Activity", "Done?", "Notes"]
ws2.append(headers2)
style_header(ws2[1])

# Generate daily schedule
start_date = datetime(2025, 3, 4)
end_date = datetime(2025, 5, 29)
current_date = start_date

weekday_schedule = [
    ("04:00-04:45 AM", "🏃 Morning Run + Shower"),
    ("04:45-07:00 AM", "📚 STUDY BLOCK 1 (Fresh Mind)"),
    ("07:00-08:00 AM", "🚗 Commute/Prep for OJT"),
    ("08:00-06:00 PM", "💼 OJT (On-the-Job Training)"),
    ("06:00-07:30 PM", "🍽️ Dinner + Rest"),
    ("07:30-09:30 PM", "📚 STUDY BLOCK 2 (Review/Practice)"),
    ("09:30-10:30 PM", "😴 Wind Down + Sleep"),
]

weekend_schedule = [
    ("04:00-04:45 AM", "🏃 Morning Run + Shower"),
    ("05:00-08:00 AM", "📚 Deep Study Block 1"),
    ("08:00-09:00 AM", "🍳 Breakfast + Break"),
    ("09:00-12:00 PM", "📚 Practice Questions"),
    ("12:00-02:00 PM", "🍽️ Lunch + Rest"),
    ("02:00-04:00 PM", "📚 Weak Area Focus"),
    ("04:00 PM+", "🎯 Free Time / Light Review"),
]

while current_date <= end_date:
    day_name = current_date.strftime("%A")
    is_weekend = day_name in ["Saturday", "Sunday"]
    
    schedule = weekend_schedule if is_weekend else weekday_schedule
    
    for time_block, activity in schedule:
        ws2.append([
            current_date.strftime("%Y-%m-%d") if time_block == schedule[0][0] else "",
            day_name if time_block == schedule[0][0] else "",
            time_block,
            activity,
            "☐",
            ""
        ])
        row = ws2.max_row
        style_row(ws2[row], light_fill if is_weekend else None)
    
    # Add separator row
    ws2.append(["", "", "", "", "", ""])
    
    current_date += timedelta(days=1)

# ============ SHEET 3: PROGRESS TRACKER ============
ws3.column_dimensions['A'].width = 40
ws3.column_dimensions['B'].width = 15
ws3.column_dimensions['C'].width = 15
ws3.column_dimensions['D'].width = 15
ws3.column_dimensions['E'].width = 20

headers3 = ["Domain/Topic", "Target Date", "Actual Date", "Confidence (1-5)", "Status"]
ws3.append(headers3)
style_header(ws3[1])

domains = [
    ("Course Introduction & Pre-Assessment", "Mar 10", "", "", "Not Started"),
    ("Domain 1: Security Principles", "Mar 24", "", "", "Not Started"),
    ("Domain 2: Incident Response & Business Continuity", "Apr 28", "", "", "Not Started"),
    ("Domain 3: Access Control Concepts", "Apr 7", "", "", "Not Started"),
    ("Domain 4: Network Security", "Apr 21", "", "", "Not Started"),
    ("Domain 5: Security Operations", "May 5", "", "", "Not Started"),
    ("Case Study: JavaSip", "May 12", "", "", "Not Started"),
    ("Flash Cards (Daily)", "May 28", "", "", "In Progress"),
    ("Glossary (Weekly)", "May 28", "", "", "In Progress"),
    ("Practice Exams", "May 26", "", "", "Not Started"),
    ("Final Review", "May 28", "", "", "Not Started"),
]

for domain in domains:
    ws3.append(domain)
    style_row(ws3[ws3.max_row])

# ============ SHEET 4: STUDY TIPS & ROUTINE ============
ws4.column_dimensions['A'].width = 8
ws4.column_dimensions['B'].width = 70

tips = [
    ("📌", "YOUR PERSONALIZED DAILY ROUTINE (OJT + 4AM RUN)"),
    ("", ""),
    ("🌅", "WEEKDAY SCHEDULE (Monday-Friday):"),
    ("04:00 AM", "Wake up + Morning Run (45 mins)"),
    ("04:45 AM", "Shower + Quick Breakfast"),
    ("05:00 AM", "📚 STUDY BLOCK 1 (2 hours - Fresh mind!)"),
    ("07:00 AM", "Commute/Prep for OJT"),
    ("08:00 AM", "💼 OJT Starts"),
    ("06:00 PM", "💼 OJT Ends"),
    ("06:30 PM", "Dinner + Rest"),
    ("07:30 PM", "📚 STUDY BLOCK 2 (2 hours - Review/Practice)"),
    ("09:30 PM", "Wind Down (No screens)"),
    ("10:30 PM", "Sleep (6.5 hours minimum)"),
    ("", ""),
    ("🌞", "WEEKEND SCHEDULE (Saturday-Sunday):"),
    ("04:00 AM", "Wake up + Morning Run"),
    ("05:00 AM", "📚 Deep Study Block 1 (3 hours)"),
    ("09:00 AM", "📚 Practice Questions (3 hours)"),
    ("02:00 PM", "📚 Weak Area Focus (2 hours)"),
    ("04:00 PM", "🎯 FREE TIME / Light Review"),
    ("", ""),
    ("💡", "SUCCESS TIPS:"),
    ("✅", "Study consistency: 10-12 quality hours/week with your OJT schedule"),
    ("✅", "Use commute time for audio flash cards or podcasts"),
    ("✅", "Meal prep on Sundays to save 30-45 mins on weekdays"),
    ("✅", "Keep phone away during 5-7 AM study block"),
    ("✅", "If OJT runs late, shift evening study to next morning"),
    ("✅", "Take Sundays lighter to avoid burnout"),
    ("✅", "Track progress every Sunday evening"),
    ("", ""),
    ("📊", "WEEKLY STUDY TARGETS:"),
    ("Week 1-3:", "Foundation Phase (24-30 hours total)"),
    ("Week 4-9:", "Core Domains Phase (60-72 hours total)"),
    ("Week 10:", "Application Phase (12-15 hours)"),
    ("Week 11-12:", "Final Prep Phase (22-27 hours)"),
    ("", ""),
    ("🎯", "EXAM DAY CHECKLIST (May 29):"),
    ("✓", "Sleep well on May 28 (no late studying)"),
    ("✓", "Eat a healthy breakfast"),
    ("✓", "Arrive 30 mins early at exam center"),
    ("✓", "Bring required ID and confirmation"),
    ("✓", "Stay calm - you've prepared for 86 days!"),
    ("✓", "Manage time: flag difficult questions, return later"),
    ("", ""),
    ("📅", "KEY DATES:"),
    ("March 4:", "Start Date"),
    ("May 29:", "EXAM DAY"),
    ("Total Days:", "86 days (12 weeks + 2 days)"),
]

for tip in tips:
    ws4.append(tip)
    style_row(ws4[ws4.max_row])

# Save the workbook
filename = "Security_Study_Plan_OJT_4AM_Run_Mar4_May29.xlsx"
wb.save(filename)

print("=" * 60)
print("✅ EXCEL FILE CREATED SUCCESSFULLY!")
print("=" * 60)
print(f"📁 Filename: {filename}")
print(f"📅 Study Period: March 4 - May 29, 2025 (86 days)")
print(f"📊 Sheets Included:")
print("   1. Study Schedule (Weekly Overview)")
print("   2. Daily Time Blocks (Day-by-Day Schedule)")
print("   3. Progress Tracker (Domain Completion)")
print("   4. Study Tips & Routine (Your Personal Schedule)")
print("=" * 60)
print("⏰ YOUR DAILY STUDY WINDOWS:")
print("   🌅 Morning: 5:00-7:00 AM (After 4 AM run)")
print("   🌙 Evening: 7:30-9:30 PM (After 6 PM OJT)")
print("=" * 60)
print("🎯 Good luck with your exam on May 29!")
print("=" * 60)