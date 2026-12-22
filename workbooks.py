"""Build Excel sheets from a private diary or a department report."""
from diary import summarize

HEADINGS = {
    'kk': ['Күні','Топ','Студент','Қатысу','Келген уақыты','Нақты белгі','Қатысты','Кешікті','Келмеді','Себепті келмеді','Белгі жоқ'],
    'ru': ['Дата','Группа','Студент','Посещение','Время прихода','Статус','Пришёл','Опоздал','Отсутствовал','Уважительная причина','Нет отметки'],
    'en': ['Date','Group','Student','Attendance','Arrival time','Detailed status','Present','Late','Absent','Excused','Unmarked']
}
DETAIL = {'present':'Уақытында келді', 'late':'Кешікті', 'absent':'Себепсіз келмеді',
          'excused':'Себепті келмеді'}
LABEL = {'came':'КЕЛДІ', 'absent':'КЕЛМЕДІ', 'unknown':'БЕЛГІ ЖОҚ'}


def fmt(date):
    return '.'.join(reversed(date.split('-')))


def cell(value, style, formula=None):
    return dict(value=value, style=style, formula=formula)


def number(value, formula=None):
    return cell(value, 'number', formula)


def ratio(n, d, formula=None):
    return cell(n / d, 'percent', formula) if d else cell('—', 'plain')


def counts(row):
    yes = row['present'] + row['late']
    no = row['absent'] + row['excused']
    return yes, no, yes + no


def mark(data, date, student):
    uid = str(student['id'])
    code = ((data.get('attendance') or {}).get(date) or {}).get(uid)
    time = ''
    if code == 'late':
        time = ((data.get('lateTimes') or {}).get(date) or {}).get(uid) or ''
    if code in ('present', 'late'):
        style = 'came'
    elif code in ('absent', 'excused'):
        style = 'absent'
    else:
        style = 'unknown'
    return code, style, time


def sheet(name, rows, widths, filters=True, freeze=False):
    return dict(name=name, rows=rows, widths=widths, filter=filters, freezeTwo=freeze)


def daily(data, date, lang='kk'):
    labels = HEADINGS.get(lang, HEADINGS['kk'])
    rows = [labels[:6]]
    group = data.get('group') or ''
    totals = dict(came=0, absent=0, unknown=0)
    for i, person in enumerate(data.get('students') or [], 1):
        code, style, time = mark(data, date, person)
        totals[style] += 1
        index = {'came':6, 'absent':8, 'unknown':10}[style]
        detail = {'present':6, 'late':7, 'absent':8, 'excused':9}.get(code, 10)
        rows.append([fmt(date), group, person.get('name') or f'{i} студент',
                     cell(labels[index], style), time, labels[detail]])
    stats = [
        [labels[0], fmt(date)], [labels[1], group],
        ['КЕЛДІ / PRESENT', totals['came']], ['КЕЛМЕДІ / ABSENT', totals['absent']],
        ['БЕЛГІ ЖОҚ / UNMARKED', totals['unknown']],
        ['ҚАТЫСУ / RATE', ratio(totals['came'], totals['came'] + totals['absent'])]
    ]
    return [sheet('Күндік журнал', rows, [22,23,38,21,22,31]),
            sheet('Қорытынды', stats, [30,31], False)]


def overview(summary, start, end):
    yes, no, known = counts(summary['totals'])
    unknown = summary['totals']['unmarked']
    period = 'Барлық күндер'
    if start or end:
        first = fmt(start) if start else 'Басынан'
        last = fmt(end) if end else 'Соңына дейін'
        period = f'{first} — {last}'
    fields = [
        ('Топ', summary['group']), ('Староста', summary['leader']), ('Есеп кезеңі', period),
        ('Студент саны', number(len(summary['students']))),
        ('Белгіленген күн саны', number(len(summary['dates']))),
        ('КЕЛДІ', number(yes)), ('КЕЛМЕДІ', number(no)), ('БЕЛГІ ЖОҚ', number(unknown)),
        ('Белгі қойылғаны', number(known, 'B7+B8')),
        ('ҚАТЫСУ ПАЙЫЗЫ', ratio(yes, known, 'IF(B10=0,0,B7/B10)')),
        ('Белгілердің толтырылуы', ratio(known, known + unknown, 'IF((B10+B9)=0,0,B10/(B10+B9))')),
        ('Пайыз формуласы', 'КЕЛДІ / (КЕЛДІ + КЕЛМЕДІ) × 100'),
        ('Кешіккен', 'КЕЛДІ деп есептеледі, себебі қатысқан'),
        ('Себепті келмеген', 'КЕЛМЕДІ деп есептеледі, түсіндірмесі Толық журналда'),
        ('Белгі жоқ', 'Қатысу пайызына қосылмайды, бөлек есептеледі'),
        ('Мәлімет көзі', 'Smart Starosta: осы топтың сақталған қатысу белгілері')
    ]
    return [['КӨРСЕТКІШ', 'МӘЛІМЕТ']] + [[cell(k, 'key'), v] for k, v in fields]


def column(n):
    result = ''
    while n:
        n, remainder = divmod(n - 1, 26)
        result = chr(65 + remainder) + result
    return result


def statistics(row, index, columns):
    yes, no, known = counts(row)
    first, second, total = [f'{letter}{index}' for letter in columns]
    return [number(yes), number(no), number(row['unmarked']),
            number(known, f'{first}+{second}'),
            ratio(yes, known, f'IF({total}=0,0,{first}/{total})')]


def group(data, start='', end=''):
    summary = summarize(data, start, end)
    dates = summary['dates'][:16381]
    people = [['№','СТУДЕНТ','КЕЛДІ','КЕЛМЕДІ','БЕЛГІ ЖОҚ','БЕЛГІ ҚОЙЫЛҒАН','ҚАТЫСУ %']]
    days = [['КҮНІ','КЕЛДІ','КЕЛМЕДІ','БЕЛГІ ЖОҚ','БЕЛГІ ҚОЙЫЛҒАН','ҚАТЫСУ %']]
    matrix = [['№', 'СТУДЕНТ'] + [fmt(date) for date in dates] + ['ҚАТЫСУ %']]
    log = [['КҮНІ','№','СТУДЕНТ','КЕЛДІ МЕ?','НАҚТЫ БЕЛГІ / ТҮСІНДІРМЕ','КЕЛГЕН УАҚЫТЫ']]
    late = [['КҮНІ','СТУДЕНТ','КЕЛГЕН УАҚЫТЫ','БЕЛГІСІ']]
    students = summary['studentsStats']
    for i, student in enumerate(students, 1):
        name = student['name'] or f'{i} студент'
        people.append([i, name] + statistics(student, i + 1, 'CDF'))
        matrix.append([i, name])
    for i, day in enumerate(summary['days'], 2):
        days.append([fmt(day['date'])] + statistics(day, i, 'BCE'))
    for date in dates:
        for i, student in enumerate(students, 1):
            code, style, time = mark(data, date, student)
            entry = cell(LABEL[style], style)
            matrix[i].append(entry)
            name = matrix[i][1]
            log.append([fmt(date), i, name, entry, DETAIL.get(code, 'Белгі қойылмаған'), time])
            if code == 'late':
                late.append([fmt(date), name, time, 'Кешікті'])
    for i, student in enumerate(students, 1):
        yes, no, known = counts(student)
        cells = f'C{i+1}:{column(len(dates)+2)}{i+1}'
        came = f'COUNTIF({cells},"КЕЛДІ")'
        marked = f'({came}+COUNTIF({cells},"КЕЛМЕДІ"))'
        matrix[i].append(ratio(yes, known, f'IF({marked}=0,0,{came}/{marked})'))
    return [
        sheet('Жалпы есеп', overview(summary, start, end), [36,44], False),
        sheet('Студенттер', people, [9,37,16,18,19,23,18]),
        sheet('Күндер', days, [17,17,18,19,23,18]),
        sheet('Қатысу кестесі', matrix, [9,37] + [20]*len(dates) + [18], bool(dates), True),
        sheet('Толық журнал', log, [20,9,34,20,30,21]),
        sheet('Кешігулер', late, [20,35,22,19])
    ]
