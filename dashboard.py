"""Read-only views for reports returned by Firestore."""
import re
from diary import summarize
from workbooks import counts, fmt


def escape(value):
    return (str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            .replace('"', '&quot;').replace("'", '&#39;'))


def percent(yes, known):
    return f'{yes / known * 100:.1f}%' if known else '—'


def rate(summary):
    value = summary['percent']
    return '—' if value is None else f'{value:g}%'


def filtered(reports, start, end, query):
    query = query.strip().lower()
    items = []
    for report in reports:
        summary = summarize(report['data'], start, end)
        search = ' '.join([summary['group'], summary['leader'], report.get('memberLabel', '')])
        if not query or query in search.lower():
            items.append(dict(report, summary=summary))
    return items


def metrics(items):
    totals = dict(students=0, came=0, missed=0, marked=0)
    for item in items:
        summary = item['summary']
        came, missed, known = counts(summary['totals'])
        totals['students'] += len(summary['students'])
        totals['came'] += came
        totals['missed'] += missed
        totals['marked'] += known
    fields = [
        ('Топ саны', len(items)), ('Студент саны', totals['students']),
        ('Қатысу пайызы', percent(totals['came'], totals['marked'])),
        ('Келмеген белгісі', totals['missed'])
    ]
    return ''.join(f'<div class="hd-metric"><span>{k}</span><strong>{v}</strong></div>'
                   for k, v in fields)


def empty(columns, message):
    return f'<tr><td colspan="{columns}" class="hd-empty">{message}</td></tr>'


def group_rows(items):
    rows = []
    for item in items:
        summary = item['summary']
        uid = escape(item['uid'])
        came, missed, known = counts(summary['totals'])
        rows.append(f"""
        <tr><td><strong>{escape(summary['group'])}</strong><small>{escape(summary['leader'])}</small></td>
        <td>{len(summary['students'])}</td><td>{len(summary['dates'])}</td>
        <td>{came}</td><td>{summary['totals']['absent']}</td>
        <td><span class="hd-rate">{rate(summary)}</span></td>
        <td><div class="hd-actions">
        <button type="button" class="hd-link" data-report="{uid}">Толық қарау</button>
        <button type="button" class="hd-download" data-download="{uid}" title="Осы топтың Excel есебін жүктеу">↓ Excel</button>
        </div></td></tr>""")
    return ''.join(rows) or empty(7, 'Әзірше көрсетілетін есеп жоқ. Firebase-те осы бөлімге старосталарды тіркеңіз.')


def table(columns, rows, message):
    heading = ''.join(f'<th>{label}</th>' for label in columns)
    body = ''.join(rows) or empty(len(columns), message)
    return (f'<div class="hd-table-scroll"><table class="hd-table"><thead><tr>{heading}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def breakdown(summary, by_student):
    if by_student:
        entries = summary['studentsStats']
        columns = ['Студент','КЕЛДІ','КЕЛМЕДІ','БЕЛГІ ЖОҚ','Белгі қойылғаны','Қатысу %','Тарихы']
        message = 'Студент қосылмаған'
    else:
        entries = reversed(summary['days'])
        columns = ['Күні','КЕЛДІ','КЕЛМЕДІ','БЕЛГІ ЖОҚ','Қатысу %','Толығырақ']
        message = 'Таңдалған мерзімде қатысу белгісі жоқ'
    rows = []
    for row in entries:
        yes, no, known = counts(row)
        if by_student:
            name = '<strong>' + escape(row['name']) + '</strong>'
            button = 'data-student="' + escape(row['id']) + '"'
            marked = f'<td>{known}</td>'
        else:
            name = fmt(row['date'])
            button = 'data-day="' + row['date'] + '"'
            marked = ''
        rows.append(f"""<tr><td>{name}</td><td>{yes}</td><td>{no}</td><td>{row['unmarked']}</td>
                    {marked}<td>{percent(yes, known)}</td>
                    <td><button type="button" class="hd-link" {button}>Қарау</button></td></tr>""")
    return table(columns, rows, message)


def details(item):
    s = item['summary']
    yes, no, known = counts(s['totals'])
    return f"""
      <div class="hd-panel-title hd-detail-heading">
        <div><span class="hd-eyebrow">ТОПТЫҢ ТОЛЫҚ ЕСЕБІ</span><h2>{escape(s['group'])}</h2>
          <p>Староста: {escape(s['leader'])} · {len(s['students'])} студент · {len(s['dates'])} күн</p></div>
        <div class="hd-actions"><button class="hd-download" type="button" data-download="{escape(item['uid'])}">↓ Осы топты Excel-ге жүктеу</button>
          <button class="hd-secondary" type="button" id="hd-close">Жабу</button></div>
      </div>
      <div class="hd-detail-metrics">
        <span>КЕЛДІ: <b>{yes}</b></span><span>КЕЛМЕДІ: <b>{no}</b></span>
        <span>БЕЛГІ ЖОҚ: <b>{s['totals']['unmarked']}</b></span>
        <span>Қатысу: <b>{rate(s)}</b></span>
      </div>
      <div class="hd-section-title">Студенттер бойынша қатысу <small>Студенттің күнделікті тарихын көру үшін «Қарау» бас</small></div>
      {breakdown(s, True)}
      <section id="hd-student-history" class="hd-subpanel" aria-live="polite"></section>
      <div class="hd-section-title">Күндер бойынша қатысу <small>Күнді ашып, сол күнгі барлық студенттің белгісін көр</small></div>
      {breakdown(s, False)}
      <section id="hd-day-history" class="hd-subpanel" aria-live="polite"></section>"""


def label(data, date, uid):
    code = ((data.get('attendance') or {}).get(date) or {}).get(uid)
    if code == 'late':
        time = str(((data.get('lateTimes') or {}).get(date) or {}).get(uid) or '')
        suffix = ', ' + time if re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]', time) else ''
        return 'КЕЛДІ (кешікті' + suffix + ')'
    return {'present':'КЕЛДІ', 'excused':'КЕЛМЕДІ (себепті)', 'absent':'КЕЛМЕДІ'}.get(code, 'БЕЛГІ ЖОҚ')


def history(item, kind, selected):
    s = item['summary']
    data = item['data']
    if kind == 'student':
        student = next((row for row in s['studentsStats'] if row['id'] == selected), None)
        if not student:
            return ''
        title = escape(student['name']) + ' — қатысу тарихы'
        heading = 'Күні'
        message = 'Бұл кезеңде қатысу жазбасы жоқ'
        values = [(fmt(d), label(data, d, selected)) for d in reversed(s['dates'])]
    else:
        if selected not in s['dates']:
            return ''
        title = fmt(selected) + ' — барлық студенттің белгісі'
        heading = 'Студент'
        message = 'Студент қосылмаған'
        values = [(escape(row['name']), label(data, selected, row['id'])) for row in s['studentsStats']]
    rows = [f'<tr><td>{name}</td><td>{status}</td></tr>' for name, status in values]
    return (f'<div class="hd-subpanel-header"><h3>{title}</h3>'
            f'<button class="hd-secondary" data-close-{kind} type="button">Жабу</button></div>'
            + table([heading, 'Белгісі'], rows, message))
