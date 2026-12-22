"""Browser controller for Firebase sessions and offline edits."""
import json
import re
from browser import document as doc, window, timer, aio
import dashboard
import workbooks
from journal import transition
from diary import new_group, migrate_sample, report, summarize, aggregate

sdk = window.sdk
storage = window.localStorage
form = doc['cloud-auth-form']
setup = doc['cloud-setup-form']
error = doc['cloud-auth-error']
setup_error = doc['cloud-setup-error']
submit = doc['cloud-auth-submit']
toggle = doc['cloud-auth-toggle']
forgot = doc['cloud-auth-forgot']
mode = 'login'
uid = key = flag = ''
pending = synced = timeout = None
saving = active = closing = ready = False


async def call(method, *args):
    response = json.loads(await sdk.call(method, *args))
    if 'error' in response:
        raise ValueError(response['error'])
    return response['data']


def status(message, kind=''):
    doc['cloud-status'].textContent = message
    doc['cloud-status'].setAttribute('data-kind', kind)


def screen(name):
    for element in ('cloud-gate', 'cloud-setup', 'root', 'head-dashboard'):
        doc[element].hidden = name != element
    doc['cloud-bar'].hidden = name not in ('root', 'head-dashboard')
    doc['cloud-copy-uid'].hidden = name != 'root'


def change_mode(event):
    global mode
    register = mode == 'login'
    mode = 'register' if register else 'login'
    doc['cloud-auth-title'].textContent = 'Аккаунт ашу' if register else 'Күнделікке кіру'
    doc['cloud-auth-subtitle'].textContent = ('Өз күнделігіңе жеке аккаунт құр.' if register else
                                              'Өз мәліметтеріңді телефоннан да, компьютерден де аш.')
    submit.textContent = 'Тіркелу' if register else 'Жүйеге Кіру'
    toggle.textContent = 'Аккаунтың бар ма? Кіру' if register else 'Аккаунтың жоқ па? Тіркелу'
    doc['cloud-confirm-field'].hidden = not register
    forgot.hidden = register
    error.textContent = ''


def schedule():
    global timeout
    if timeout is not None:
        timer.clear_timeout(timeout)
    timeout = timer.set_timeout(lambda: aio.run(flush()), 850)


def queue(raw):
    global pending
    if not active:
        return
    data = json.loads(raw)
    if data == synced and pending is None:
        status('Онлайн сақталған', 'ok')
        return
    pending = data
    storage.setItem(flag, '1')
    status('Сақталуда…' if window.navigator.onLine else 'Интернет жоқ · құрылғыда сақталды', 'pending')
    schedule()


async def flush():
    global saving, pending, synced
    if saving or pending is None or not window.navigator.onLine:
        return
    saving = True
    snapshot = pending
    try:
        result = await call('save', uid, json.dumps(snapshot), json.dumps(report(snapshot)))
        synced = snapshot
        if pending == snapshot:
            pending = None
            storage.removeItem(flag)
            if result == 'legacy' and snapshot.get('lateTimes'):
                status('Сақталды · кешігу уақыты тек жеке күнделікте', 'ok')
                return
            status('Онлайн сақталған', 'ok')
    except Exception as exc:
        status('Сақтау қатесі: ' + str(exc), 'error')
    finally:
        saving = False
        if pending is not None and pending != snapshot:
            schedule()


def remote(raw):
    global synced
    if pending is not None or saving or storage.getItem(flag) == '1':
        return
    data = json.loads(raw)
    if data != synced:
        synced = data
        storage.setItem(key, raw)
        sdk.remote(raw)
        status('Жаңа деректер келді', 'ok')


def mount(online):
    global active
    screen('root')
    active = True
    status('Онлайн сақтау қосулы' if online else 'Офлайн · құрылғыдағы деректер', 'ok' if online else 'pending')
    sdk.mount(uid, key, online)


async def load_diary():
    global key, flag, synced, pending
    key = 'smart-starosta-cloud-user-' + uid
    flag = 'smart-starosta-pending-' + uid
    error.textContent = 'Деректер Firebase-тен жүктелуде…'
    cached = storage.getItem(key)
    dirty = storage.getItem(flag) == '1' and bool(cached)
    online = True
    synced = pending = None
    try:
        synced = await call('read', uid)
    except ValueError:
        if window.navigator.onLine or not cached:
            raise
        online = False
        synced = json.loads(cached)
        window.bind('online', lambda e: window.location.reload())
    if synced and online:
        sdk.ensureReport(uid, json.dumps(report(synced)))
        if not dirty:
            cached = json.dumps(synced)
            storage.setItem(key, cached)
    data = json.loads(cached or '{}') or {}
    migrate_sample(data)
    if not str(data.get('group') or '').strip():
        screen('cloud-setup')
        setup_error.textContent = ''
        return
    mount(online)
    if dirty:
        queue(cached)


async def login():
    global uid
    password = form.elements.password.value
    if mode == 'register' and password != form.elements.confirm.value:
        error.textContent = 'Құпиясөздер сәйкес емес.'
        return
    submit.disabled = True
    error.textContent = ''
    try:
        account = await call('login', mode, form.elements.email.value.strip(), password)
        form.elements.password.value = ''
        form.elements.confirm.value = ''
        uid = account['uid']
        doc['cloud-user-email'].textContent = account['email'] or 'Пайдаланушы'
        role = account['role']
        if role is None:
            await load_diary()
        else:
            if role.get('role') != 'department_head' or not re.fullmatch('[a-zA-Z0-9_-]{1,80}', role.get('departmentId') or ''):
                raise ValueError('Бөлім меңгерушісі рөлі қате бапталған.')
            screen('head-dashboard')
            status('Есептер панелі', 'ok')
            await call('head', json.dumps(role))
    except Exception as exc:
        screen('cloud-gate')
        error.textContent = str(exc)
    finally:
        submit.disabled = False


def submit_login(event):
    event.preventDefault()
    if ready and not submit.disabled:
        aio.run(login())


def create(event):
    event.preventDefault()
    if not uid or active:
        return
    fields = setup.elements
    try:
        data = new_group(fields.group.value, fields.leader.value, int(fields.count.value))
        raw = json.dumps(data)
        storage.setItem(key, raw)
        mount(True)
        queue(raw)
    except Exception as exc:
        setup_error.textContent = str(exc)


async def reset():
    email = form.elements.email.value.strip()
    if not email:
        error.textContent = 'Алдымен email енгіз.'
        return
    try:
        await call('reset', email)
        error.textContent = 'Құпиясөзді ауыстыру сілтемесі email-ға жіберілді.'
    except ValueError as exc:
        error.textContent = str(exc)


async def logout():
    global closing
    if closing:
        return
    closing = True
    try:
        await flush()
        await call('logout')
        window.location.reload()
    except ValueError as exc:
        closing = False
        status(str(exc), 'error')


async def copy_uid():
    try:
        await call('copy', uid)
        status('Аккаунт ID көшірілді', 'ok')
    except ValueError:
        status('ID: ' + uid, 'ok')


async def initialize():
    global ready
    screen('cloud-gate')
    submit.disabled = True
    error.textContent = 'Аккаунт тексерілуде…'
    try:
        await call('init')
        error.textContent = ''
        ready = True
        submit.disabled = False
    except Exception as exc:
        error.textContent = 'Firebase қосылу қатесі: ' + str(exc)


def dashboard_rows(raw):
    items = json.loads(raw)
    return json.dumps([dashboard.metrics(items), dashboard.group_rows(items)], ensure_ascii=False, check_circular=False)


window.pyRows = dashboard_rows
window.pyFilter = lambda raw, start, end, query: json.dumps(dashboard.filtered(json.loads(raw), start, end, query), ensure_ascii=False, check_circular=False)
window.pyDetails = lambda raw: dashboard.details(json.loads(raw))
window.pyHistory = lambda raw, kind, selected: dashboard.history(json.loads(raw), kind, selected)
window.pyGroup = lambda raw, start, end: json.dumps(workbooks.group(json.loads(raw), start, end), ensure_ascii=False, check_circular=False)
window.pyDaily = lambda raw, date, lang: json.dumps(workbooks.daily(json.loads(raw), date, lang), ensure_ascii=False, check_circular=False)
window.pyJournal = lambda raw: json.dumps(transition(*json.loads(raw)), ensure_ascii=False, check_circular=False)
window.pyStatus = status
window.pyQueue = queue
window.pyRemote = remote
window.pySummary = lambda raw, start, end: json.dumps(summarize(json.loads(raw), start, end))
window.pyAggregate = lambda raw: json.dumps(aggregate(json.loads(raw)))
window.bind('online', lambda e: aio.run(flush()))
window.bind('offline', lambda e: status('Интернет жоқ · жергілікті сақтау', 'pending') if active else None)
form.bind('submit', submit_login)
setup.bind('submit', create)
toggle.bind('click', change_mode)
forgot.bind('click', lambda e: aio.run(reset()))
doc['cloud-copy-uid'].bind('click', lambda e: aio.run(copy_uid()))
for button in ('cloud-logout', 'cloud-setup-logout'):
    doc[button].bind('click', lambda e: aio.run(logout()))
aio.run(initialize())


