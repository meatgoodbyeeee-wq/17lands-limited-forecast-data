import io, unittest, urllib.error
from datetime import datetime, timezone
from public_dataset_check import CODE, CONTROL, URL, check

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)


class Response(io.BytesIO):
    headers = {'Last-Modified': 'x', 'Content-Length': '1'}


def opener(codes):
    def f(req, **kw):
        assert req.get_method() == 'HEAD'
        c = next((v for (code, fmt), v in codes.items() if req.full_url == URL.format(code, fmt)), 403)
        if c != 200:
            raise urllib.error.HTTPError(req.full_url, c, '', {}, None)
        return Response()
    return f


class Tests(unittest.TestCase):
    def status(self, target, control, fmt='PremierDraft'):
        return check({}, NOW, opener({(CODE, fmt): target, (CONTROL, 'PremierDraft'): control}))['status']

    def test_statuses(self):
        self.assertEqual(self.status(200, 200), 'available')
        self.assertEqual(self.status(200, 200, 'PremierDraftCombined'), 'available')
        self.assertEqual(self.status(403, 200), 'unavailable')
        self.assertEqual(self.status(403, 403), 'check_failed')
        self.assertEqual(self.status(500, 200), 'check_failed')

    def test_no_request_once_available(self):
        prev = check({}, NOW, opener({(CODE, 'PremierDraftCombined'): 200}))
        self.assertEqual(prev['dataset_urls'], [URL.format(CODE, 'PremierDraftCombined')])
        self.assertEqual(check(prev, NOW, lambda *a, **k: self.fail('request')), prev)


if __name__ == '__main__':
    unittest.main()
