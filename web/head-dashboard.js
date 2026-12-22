/**
 * Smart Starosta v9 — clear arrival/absence reports and corrected XLSX percentages.
 * UI checks are not authorization. Firebase Firestore Rules must be deployed.
 * Only an owner of the Firebase project can assign staffRoles & members.
 */
import { collection, getDocs, getDoc, doc } from 'https://www.gstatic.com/firebasejs/13.2.0/firebase-firestore.js';
import { downloadGroupWorkbook } from './report-excel.js?v=10';

const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, symbol => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[symbol]));
export async function mountHeadDashboard({ db, user, role, element, setStatus, onAiSummary }) {
  let removed = false;
  let reports = [];
  let selectedUid = '';
  let selectedStudentId = '';
  let selectedDate = '';
  const deptId = role.departmentId;
  const deptLabel = String(role.departmentName || role.departmentId);
  element.innerHTML = `
    <div class="hd-wrap">
      <header class="hd-heading">
        <div class="hd-eyebrow"><span class="hd-dot"></span> SMART STAROSTA · БӨЛІМ МЕҢГЕРУШІСІ</div>
        <h1>Старосталардың есептері</h1>
        <p>Бөлім: <strong>${escapeHTML(deptLabel)}</strong> · Тек қарау режимі</p>
      </header>
      <div class="hd-controls">
        <label>Басталу күні <input id="hd-from" type="date" aria-label="Басталу күні"/></label>
        <label>Аяқталу күні <input id="hd-to" type="date" aria-label="Аяқталу күні"/></label>
        <label class="hd-query">Топты іздеу <input id="hd-search" type="search" placeholder="Топ атауы немесе староста" autocomplete="off"/></label>
        <button type="button" id="hd-refresh" class="hd-button"><span aria-hidden="true">↻</span> Жаңарту</button>
      </div>
      <p id="hd-message" class="hd-message" role="status" aria-live="polite">Есептер жүктелуде…</p>
      <div class="hd-metrics" id="hd-metrics"></div>
      <section class="hd-panel" aria-labelledby="hd-list-title">
        <div class="hd-panel-title"><h2 id="hd-list-title">Топтардың жалпы есебі</h2><span id="hd-count"></span></div>
        <div class="hd-table-scroll"><table class="hd-table" id="hd-table">
          <thead><tr><th>Топ / староста</th><th>Студент</th><th>Күн</th><th>Қатысқан</th><th>Келмеген</th><th>Қатысу</th><th>Әрекеттер</th></tr></thead>
          <tbody id="hd-groups"></tbody>
        </table></div>
      </section>
      <section class="hd-panel" id="hd-details" hidden aria-label="Таңдалған топтың есебі"></section>
      <p class="hd-footnote">Қатысу пайызы = келген белгілер / барлық белгі қойылған жағдайлар × 100. Кешіккен — келген, себепті келмеген — келмеген деп есептеледі. Белгі жоқ күндер бөлек көрсетіледі. Бұл панельде деректерді өзгерту мүмкіндігі жоқ. Көрсетілетін топтарды тек Firebase жобасының иесі бөлімге тіркейді.</p>
    </div>`;

  const $ = selector => element.querySelector(selector);
  const message = $('#hd-message');
  const fromEl = $('#hd-from');
  const toEl = $('#hd-to');
  const searchEl = $('#hd-search');
  const refreshButton = $('#hd-refresh');
  const detailsEl = $('#hd-details');
  function setMessage(value, kind = '') { message.textContent = value; message.dataset.kind = kind; }
  function range() { return [fromEl.value, toEl.value]; }
  function calculated() {
    const [start, end] = range();
    return JSON.parse(window.pyFilter(JSON.stringify(reports),start,end,searchEl.value));
  }

  function render() {
    const items = calculated();
    const [metrics,rows] = JSON.parse(window.pyRows(JSON.stringify(items)));
    $('#hd-metrics').innerHTML = metrics;
    $('#hd-count').textContent = items.length + ' топ';
    $('#hd-groups').innerHTML = rows;
    // AI receives only aggregate totals; names, UID, notes never reach the model.
    if (typeof onAiSummary === 'function') {
      // If a group is open, AI focuses on that group; otherwise the filtered department.
      const aiItems = selectedUid && items.some(i => i.uid === selectedUid)
        ? items.filter(i => i.uid === selectedUid) : items;
      onAiSummary(aiItems.map(({summary}) => summary));
    }
    if (selectedUid && items.some(item => item.uid === selectedUid)) {
      renderDetails(items.find(item => item.uid === selectedUid));
    } else {
      selectedUid = '';
      selectedStudentId = '';
      selectedDate = '';
      detailsEl.hidden = true;
      detailsEl.innerHTML = '';
    }
  }

  function renderDetails(item) {
    detailsEl.hidden = false;
    detailsEl.innerHTML = window.pyDetails(JSON.stringify(item));
    renderStudentHistory(item);
    renderDayHistory(item);
  }
  function renderStudentHistory(item) {
    $('#hd-student-history').innerHTML = window.pyHistory(JSON.stringify(item),'student',selectedStudentId);
  }
  function renderDayHistory(item) {
    $('#hd-day-history').innerHTML = window.pyHistory(JSON.stringify(item),'day',selectedDate);
  }
  function startExport(uid) {
    if (fromEl.value && toEl.value && fromEl.value > toEl.value) {
      setMessage('Күн аралығын түзетіңіз: басталу күні аяқталу күнінен кейін.', 'error');
      return;
    }
    // The document is already authorized by Firestore; never fetch private diary here.
    const item=calculated().find(report=>report.uid===uid);
    if (!item) {setMessage('Таңдалған топ табылмады. Тізімді жаңартыңыз.', 'error');return;}
    try {const filename=downloadGroupWorkbook(item,...range());setMessage(`${item.summary.group} тобының Excel есебі дайын: ${filename}`, 'ok');}
    catch(e){setMessage('Excel есебін жасау мүмкін болмады: '+String(e?.message||e), 'error');}
  }
  const onTableClick = event => {
    const button = event.target.closest('button');
    if (!button || !element.contains(button)) return;
    if (button.hasAttribute('data-download')) {startExport(button.dataset.download);return;}
    if (!button.hasAttribute('data-report')) return;
    selectedUid = button.dataset.report;
    selectedStudentId = '';
    selectedDate = '';
    render();
    detailsEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  const onDetailsClick = event => {
    const button=event.target.closest('button');
    if (!button) return;
    if (button.hasAttribute('data-download')) {startExport(button.dataset.download);return;}
    if (button.id==='hd-close') {selectedUid='';selectedStudentId='';selectedDate='';render();return;}
    const item=calculated().find(report=>report.uid===selectedUid);
    if (!item) return;
    if (button.hasAttribute('data-student')) {
      selectedStudentId=button.dataset.student;
      renderStudentHistory(item);
      detailsEl.querySelector('#hd-student-history')?.scrollIntoView({behavior:'smooth',block:'nearest'});
    } else if (button.hasAttribute('data-day')) {
      selectedDate=button.dataset.day;
      renderDayHistory(item);
      detailsEl.querySelector('#hd-day-history')?.scrollIntoView({behavior:'smooth',block:'nearest'});
    } else if (button.hasAttribute('data-close-student')) {selectedStudentId='';renderStudentHistory(item);}
    else if (button.hasAttribute('data-close-day')) {selectedDate='';renderDayHistory(item);}
  };
  const onFilter = () => {
    if (fromEl.value && toEl.value && fromEl.value > toEl.value) {
      setMessage('Басталу күні аяқталу күнінен кейін болмауы керек.', 'error');
      return;
    }
    if (reports.length) setMessage('Есептер тек қарау режимінде.', 'ok');
    render();
  };

  async function load() {
    refreshButton.disabled = true;
    setMessage('Бөлімдегі старосталардың есептері жүктелуде…');
    setStatus('Есептер жүктелуде…');
    try {
      const membersSnap = await getDocs(collection(db, 'departments', deptId, 'members'));
      if (removed) return;
      const results = await Promise.allSettled(membersSnap.docs.map(async member => {
        const data = await getDoc(doc(db, 'reports', member.id));
        if (!data.exists()) return null;
        return { uid: member.id, data: data.data().data,
          memberLabel: String(member.data()?.label || '') };
      }));
      if (removed) return;
      reports = results.flatMap(item => item.status === 'fulfilled' && item.value ? [item.value] : []);
      reports.sort((a, b) => String(a.data?.group || '').localeCompare(String(b.data?.group || ''), 'kk'));
      const failures = results.filter(item => item.status === 'rejected').length;
      const absent = results.filter(item => item.status === 'fulfilled' && item.value === null).length;
      const outcome = failures
        ? `${reports.length} есеп жүктелді. ${failures} аккаунтты оқуға рұқсат жоқ немесе желі қатесі бар.`
        : !membersSnap.size ? 'Бұл бөлімге әлі староста тіркелмеген.'
        : `${reports.length} топтың есебі жүктелді${absent ? `, ${absent} аккаунтта әлі күнделік жоқ` : ''}.`;
      setMessage(outcome, failures ? 'error' : 'ok');
      setStatus(failures ? 'Кейбір есеп қолжетімсіз' : 'Есептер жүктелді', failures ? 'error' : 'ok');
      render();
    } catch (error) {
      if (removed) return;
      reports = [];
      setMessage(error?.code === 'permission-denied'
        ? 'Рұқсат берілмеді. Firebase Firestore Rules, reports және staffRoles құжатын тексеріңіз.'
        : 'Есептерді жүктеу қатесі: ' + (error?.message || String(error)), 'error');
      setStatus('Есептерді ашу мүмкін болмады', 'error');
      render();
    } finally { refreshButton.disabled = false; }
  }
  $('#hd-groups').addEventListener('click', onTableClick);
  detailsEl.addEventListener('click', onDetailsClick);
  [fromEl, toEl].forEach(input => input.addEventListener('change', onFilter));
  searchEl.addEventListener('input', onFilter);
  refreshButton.addEventListener('click', load);
  await load();
  return () => { removed = true; reports = []; element.innerHTML = ''; };
}

