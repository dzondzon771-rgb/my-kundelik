"""Shared diary rules, usable in CPython and in the browser."""
import re

STATUSES = ('present', 'late', 'excused', 'absent')


def new_group(group, leader, count):
    group = group.strip()
    if not 1 <= len(group) <= 30 or not 1 <= count <= 60:
        raise ValueError('Топ атауын және 1–60 аралығындағы студент санын дұрыс енгіз.')
    students = [dict(id=f's{i}', name=f'{i + 1} студент', role='') for i in range(count)]
    return dict(schemaVersion=2, group=group, leader=leader.strip(), students=students,
                lessons=[], attendance={}, notes={})


def migrate_sample(data):
    students = data.get('students')
    if data.get('group') == 'БҚ-301' and data.get('leader') == 'Староста' and students:
        if all(s.get('name') in (f'Студент {i}', f'{i} студент')
               for i, s in enumerate(students, 1)):
            data.update(group='', leader='', lessons=[], attendance={})
            for i, student in enumerate(students, 1):
                student.update(name=f'{i} студент', role='')


def report(data):
    result = {key: str(data.get(key) or '') for key in ('group', 'leader')}
    result['students'] = [dict(id=str(s.get('id', '')), name=str(s.get('name', '')))
                          for s in data.get('students') or []]
    for key in ('attendance', 'lateTimes'):
        result[key] = data[key] if isinstance(data.get(key), dict) else {}
    # Earlier Firestore rules do not accept the optional arrival field.
    # Do not send empty maps created by marking a student on time.
    if not any(isinstance(day, dict) and any(day.values()) for day in result['lateTimes'].values()):
        del result['lateTimes']
    return result


def counters():
    return dict(present=0, late=0, excused=0, absent=0, unmarked=0)


def summarize(data, start='', end=''):
    students = data.get('students') or []
    stats = [dict(id=str(s.get('id', '')), name=s.get('name', 'Студент'), **counters())
             for s in students]
    attendance = data.get('attendance') or {}
    dates = sorted(d for d in attendance if re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}', d)
                   and (not start or start <= d) and (not end or d <= end))
    totals = counters()
    days = []
    for date in dates:
        day = dict(date=date, **counters())
        entries = attendance[date] or {}
        for student in stats:
            status = entries.get(student['id']) if isinstance(entries, dict) else None
            if status not in STATUSES:
                status = 'unmarked'
            for record in (day, student, totals):
                record[status] += 1
        days.append(day)
    marked = sum(totals[k] for k in STATUSES)
    came = totals['present'] + totals['late']
    return dict(students=students, studentsStats=stats, dates=dates, days=days, totals=totals,
                marked=marked, percent=int(came * 1000 / marked + 0.5) / 10 if marked else None,
                group=data.get('group') or 'Топ атауы енгізілмеген',
                leader=data.get('leader') or 'Староста көрсетілмеген',
                lessons=len(data.get('lessons') or []))


def aggregate(data):
    attendance = data.get('attendance') or {}
    dates = sorted(d for d, entries in attendance.items()
                   if re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}', d) and isinstance(entries, dict)
                   and any(v in STATUSES for v in entries.values()))[-28:]
    summary = summarize(dict(students=data.get('students'), attendance={d: attendance[d] for d in dates}))

    def counts(row):
        return dict(came=row['present'] + row['late'], missed=row['absent'] + row['excused'],
                    late=row['late'], excused=row['excused'], unmarked=row['unmarked'])

    daily = []
    for day in summary['days']:
        row = counts(day)
        n = row['came'] + row['missed']
        daily.append(dict(row, date=day['date'], percentage=round(100 * row['came'] / n, 1) if n else None))
    name = ''.join(c for c in str(data.get('group') or 'Топ')[:45] if ord(c) >= 32).strip()
    return dict(group=name, studentCount=len(summary['students']), recordedDays=len(dates),
                counts=counts(summary['totals']), attendancePercent=summary['percent'], daily=daily)
