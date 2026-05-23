# Dummy CSV files for ingestion

These files use **realistic student usernames** and courses **`ING-CS101`**, **`ING-WEB`**, **`ING-MATH`**, **`ING-DATA`**.

## Students (create in Django Admin)

Create users with role **Student**. Usernames must match the CSV **exactly** (suggested full names in parentheses):

| Username | Suggested name |
|----------|----------------|
| `sarah_ahmed` | Sarah Ahmed |
| `james_chen` | James Chen |
| `maria_garcia` | Maria Garcia |
| `david_okonkwo` | David Okonkwo |
| `emily_johnson` | Emily Johnson |
| `ahmed_hassan` | Ahmed Hassan |
| `priya_sharma` | Priya Sharma |
| `lucas_muller` | Lucas Muller |
| `fatima_ali` | Fatima Ali |
| `oliver_brown` | Oliver Brown |

A **Student** profile is created automatically when the user role is `student`.

## Courses

Create 4 courses with codes exactly:

- `ING-CS101` — Intro Programming  
- `ING-WEB` — Web Development  
- `ING-MATH` — Applied Mathematics  
- `ING-DATA` — Data Literacy  

## Upload order

1. `bulk_enrollment.csv` → **Enrollment**
2. `bulk_attendance.csv` → **Attendance**
3. `bulk_lms.csv` → **LMS activity**

Then: `python manage.py train_models`

## Files

| File | Rows (approx.) |
|------|----------------|
| `bulk_enrollment.csv` | 28 |
| `bulk_attendance.csv` | 99 |
| `bulk_lms.csv` | 99 |

Smaller samples: `sample_*.csv` (single user `razi`, course `0001`).

## Alternative: EDPDEMO data

If you ran `python manage.py seed_demo_dataset`, use `edpdemo_enrollment.csv`, `edpdemo_attendance.csv`, `edpdemo_lms.csv` instead.
