"""python -m unittest discover -s scripts -p test_trk_card_data.py   (no network: FAKE_17LANDS)"""
import json, os, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import trk_card_data as m

CARDS = [{'name': 'A', 'game_count': 10, 'ever_drawn_game_count': 5, 'ever_drawn_win_rate': 0.5}]
COLORS = [{'is_summary': False, 'color_name': 'Azorius (WU)', 'short_name': 'WU', 'wins': 5, 'games': 10}]


class WindowTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.dir = Path(d.name)
        for name, body in (('filters', {'expansions': ['TRK'], 'start_dates': {'TRK': '2026-11-10'}}), ('card_data', CARDS), ('color_ratings', COLORS)):
            (self.dir / f'{name}.json').write_text(json.dumps(body))
        for k, f in (('OUT', 'out.json'), ('STATE', 'state.json'), ('COLOR_OUT', 'color.json')):
            p = mock.patch.object(m, k, self.dir / f); p.start(); self.addCleanup(p.stop)

    def run_at(self, now):
        with mock.patch.dict(os.environ, {'FAKE_17LANDS': str(self.dir), 'NOW': now}), mock.patch.object(m, 'get', wraps=m.get) as get:
            self.assertEqual(m.main(), 0)
        return [c.args[1] for c in get.call_args_list]

    def read(self, f):
        return json.loads((self.dir / f).read_text())

    def test_inside_the_window_today_is_the_end(self):
        self.run_at('2026-12-01T06:00:00Z')
        self.assertEqual((self.read('out.json')['window_end'], self.read('out.json')['final']), ('2026-12-01', False))

    def test_after_the_window_the_end_stays_at_day_28_and_later_runs_do_nothing(self):
        self.run_at('2026-12-22T06:00:00Z')
        for f in ('out.json', 'color.json'):
            self.assertEqual((self.read(f)['window_end'], self.read(f)['final']), ('2026-12-07', True))
        state = (self.dir / 'state.json').read_text()
        self.assertEqual(self.run_at('2026-12-23T06:00:00Z'), [])
        self.assertEqual((self.dir / 'state.json').read_text(), state)

    def test_a_file_fetched_on_the_last_day_is_not_final(self):
        self.run_at('2026-12-07T16:43:00Z')
        for f in ('out.json', 'color.json'):
            self.assertFalse(self.read(f)['final'])
        d = self.read('color.json'); d['final'] = True; (self.dir / 'color.json').write_text(json.dumps(d))  # as saved in December
        self.assertEqual(self.run_at('2026-12-22T06:00:00Z'), ['filters.json', 'card_data.json', 'color_ratings.json'])
        self.assertTrue(self.read('color.json')['final'])

    def test_a_file_past_the_window_is_replaced(self):
        self.run_at('2026-12-01T06:00:00Z')
        d = self.read('out.json'); d.update(window_end='2026-12-21', fetched_at='2026-12-21T12:43:46+00:00'); (self.dir / 'out.json').write_text(json.dumps(d))
        self.run_at('2026-12-22T06:00:00Z')
        self.assertEqual(self.read('out.json')['window_end'], '2026-12-07')

    def test_one_attempt_per_cycle(self):
        self.run_at('2026-12-01T06:00:00Z')
        self.assertEqual(self.run_at('2026-12-01T09:00:00Z'), [])


if __name__ == '__main__':
    unittest.main()
