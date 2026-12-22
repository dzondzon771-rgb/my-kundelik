import unittest
import dashboard
import workbooks
from build import render
from app import ROOT, PUBLIC
from diary import new_group
from journal import normalize, transition


class BrowserLogicTests(unittest.TestCase):
    def setUp(self):
        self.data = normalize(new_group('БҚ-301', 'Әлия', 3))
        self.date = '2026-12-22'
        self.apply('mark', 's0', 'late')
        self.apply('arrival', 's0', '09:11')
        self.apply('mark', 's1', 'excused')

    def apply(self, action, *args):
        self.data.update(transition(self.data, self.date, action, *args))

    def test_view(self):
        view = transition(self.data, self.date, 'overview', 2)
        self.assertEqual(view['percent'], 50)
        self.assertEqual(view['marked'], 2)
        self.apply('mark', 's0', 'present')
        self.assertEqual(self.data['lateTimes'][self.date], {})

    def test_remove(self):
        self.apply('remove-student', 's0')
        self.assertEqual(len(self.data['students']), 2)
        for key in ('attendance', 'lateTimes'):
            self.assertNotIn('s0', self.data[key][self.date])

    def test_restore(self):
        before = dict(records=self.data['attendance'][self.date], times=self.data['lateTimes'][self.date])
        self.apply('all')
        self.assertEqual(transition(self.data, self.date, 'overview', 2)['percent'], 100)
        self.apply('restore', before)
        self.assertEqual(self.data['lateTimes'][self.date]['s0'], '09:11')

    def test_forms(self):
        self.apply('note', 'Сабақ')
        self.apply('lessons', dict(id='L', day=2, time='10:30'), False)
        self.apply('lessons', dict(id='L', day=2, time='11:00'), True)
        self.assertEqual(transition(self.data, self.date, 'overview', 2)['lessons'][0]['time'], '11:00')
        self.apply('remove-lesson', 'L')
        self.assertFalse(self.data['lessons'])
        self.assertEqual(self.data['notes'][self.date], 'Сабақ')

    def test_excel(self):
        sheets = workbooks.group(self.data)
        self.assertEqual(len(sheets), 6)
        self.assertEqual(sheets[0]['rows'][10][1]['value'], 0.5)
        self.assertEqual(sheets[5]['rows'][1][2], '09:11')
        for lang, text in [('kk', 'Кешікті'), ('ru', 'Опоздал'), ('en', 'Late')]:
            daily = workbooks.daily(self.data, self.date, lang)
            self.assertEqual(daily[0]['rows'][1][-1], text)

    def test_head(self):
        self.data['students'][0]['name'] = '<test>'
        items = dashboard.filtered([dict(uid='123', data=self.data)], '', '', 'әли')
        self.assertIn('50.0%', dashboard.metrics(items))
        self.assertIn('&lt;test&gt;', dashboard.details(items[0]))
        self.assertIn('09:11', dashboard.history(items[0], 'student', 's0'))
        self.assertIn('09:11', dashboard.history(items[0], 'day', self.date))

    def test_published_page(self):
        html = render()
        self.assertIn('src="./client.py"', html)
        self.assertIn('id="cloud-auth-form"', html)
        self.assertNotIn('{{translations}}', html)
        for asset in PUBLIC - {'index.html'}:
            self.assertTrue((ROOT / asset).is_file(), asset)
