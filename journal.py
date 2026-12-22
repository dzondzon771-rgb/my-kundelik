"""Diary transitions. The browser supplies form values and draws the result."""
import re


def normalize(source):
    students = []
    for number, original in enumerate(source.get('students') or [], 1):
        student = original.copy()
        if re.fullmatch(r'Студент [0-9]+', student.get('name') or ''):
            student['name'] = f'{number} студент'
        if not isinstance(student.get('role'), str):
            student['role'] = ''
        students.append(student)
    lessons = []
    for lesson in source.get('lessons') or []:
        if lesson.get('id') == 'fourth-period' and lesson.get('title') == '4-пара · пәні нақтыланады':
            continue
        lessons.append(dict(lesson, endTime=lesson.get('endTime') or ''))
    result = dict(schemaVersion=2, students=students, lessons=lessons)
    for name in ('group', 'leader'):
        result[name] = source.get(name) or ''
    for name in ('attendance', 'lateTimes', 'notes'):
        result[name] = source.get(name) or {}
    return result


def overview(data, date, weekday):
    entries = data['attendance'].get(date) or {}
    counts = dict(present=0, absent=0, late=0, excused=0)
    for student in data['students']:
        status = entries.get(str(student['id']))
        if status in counts:
            counts[status] += 1
    marked = sum(counts.values())
    came = counts['present'] + counts['late']
    lessons = [row for row in data['lessons'] if row.get('day') == weekday]
    lessons.sort(key=lambda row: row.get('time') or '99:99')
    return dict(counts=counts, marked=marked, came=came, lessons=lessons,
                percent=int(100 * came / marked + 0.5) if marked else 0)


def transition(data, date, action, *args):
    """Return a partial state for the React view. Never persist intermediate edits."""
    if action == 'load':
        return normalize(data)
    if action == 'overview':
        return overview(data, date, args[0])
    if action == 'note':
        notes = data['notes']
        notes[date] = args[0]
        return dict(notes=notes)
    if action in ('students', 'lessons'):
        record, editing = args
        rows = data[action]
        if editing:
            rows = [record if row['id'] == record['id'] else row for row in rows]
        else:
            rows.append(record)
        return {action: rows}
    if action == 'remove-lesson':
        return dict(lessons=[row for row in data['lessons'] if row['id'] != args[0]])
    attendance = data['attendance']
    times = data.get('lateTimes') or {}
    if action == 'remove-student':
        student = args[0]
        for history in (attendance, times):
            for entries in history.values():
                if entries:
                    entries.pop(str(student), None)
        return dict(students=[s for s in data['students'] if s['id'] != student],
                    attendance=attendance, lateTimes=times)
    if action == 'restore':
        attendance[date] = args[0]['records']
        times[date] = args[0].get('times') or {}
    elif action == 'all':
        attendance[date] = {str(s['id']): 'present' for s in data['students']}
        times[date] = {}
    elif action == 'arrival':
        times.setdefault(date, {})[str(args[0])] = args[1]
    elif action == 'mark':
        student, status = args
        attendance.setdefault(date, {})[str(student)] = status
        if status != 'late':
            times.setdefault(date, {}).pop(str(student), None)
    else:
        raise ValueError(action)
    return dict(attendance=attendance, lateTimes=times)
