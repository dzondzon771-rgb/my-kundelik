import unittest
from diary import aggregate, migrate_sample, new_group, report, summarize


class DiaryTests(unittest.TestCase):
    def setUp(self):
        self.data = new_group('БҚ-301', 'Староста', 5)
        self.data['attendance'] = {'2026-12-22': dict(s0='late', s1='present', s2='excused', s3='absent')}

    def test_report(self):
        self.data['notes']['private'] = 'secret'
        self.data['students'][0]['role'] = 'secret'
        self.assertNotIn('secret', str(report(self.data)))
        self.assertNotIn('students', aggregate(self.data))

    def test_optional_time(self):
        self.data['lateTimes'] = {'2026-12-22': {}}
        self.assertNotIn('lateTimes', report(self.data))
        self.data['lateTimes']['2026-12-22']['s0'] = '08:35'
        self.assertIn('lateTimes', report(self.data))

    def test_range(self):
        self.assertEqual(summarize(self.data)['percent'], 50)
        self.assertEqual(summarize(self.data)['totals']['unmarked'], 1)
        self.assertIsNone(summarize(self.data, '2026-12-23')['percent'])
        self.assertEqual(aggregate(self.data)['counts']['came'], 2)

    def test_names(self):
        self.data['students'][0]['name'] = 'Айша'
        migrate_sample(self.data)
        self.assertEqual(self.data['group'], 'БҚ-301')

    def test_limits(self):
        for n in (0, 61):
            with self.assertRaises(ValueError):
                new_group('A', '', n)


if __name__ == '__main__':
    unittest.main()
