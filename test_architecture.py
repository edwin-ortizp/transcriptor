"""CHG-022: app.py only starts the app; the routes live in one router per domain and did not change."""
import ast
import json
import re
import unittest
from pathlib import Path

import app

ROOT = Path(__file__).parent


def concrete(path):
    return re.sub(r'\{[^}]+\}', 'x1', path)


def pattern(path):
    return re.compile('^' + re.sub(r'\{[^}]+\}', '[^/]+', path) + '$')


class ArchitectureTest(unittest.TestCase):
    def test_routes_unchanged(self):
        """Same methods and paths; where two could answer the same request, the same one still wins."""
        before = [tuple(r) for r in json.loads((ROOT / 'test_architecture_routes.json').read_text(encoding='utf-8'))]
        def flat(routes):  # FastAPI 0.16x wraps an included router; older versions copy its routes
            for route in routes:
                inner = getattr(route, 'original_router', None)
                yield from flat(inner.routes) if inner is not None else [route]
        now = []
        for route in flat(app.app.routes):
            methods = getattr(route, 'methods', None) or ({'WEBSOCKET'} if type(route).__name__ == 'APIWebSocketRoute' else set())
            for method in sorted(methods - {'HEAD'}):
                if route.path not in ('/static', '/docs', '/docs/oauth2-redirect', '/redoc', '/openapi.json'):
                    now.append((method, route.path))
        self.assertEqual(sorted(now), sorted(before))
        for method, path in before:
            request = concrete(path)
            winner = lambda routes: next(r for r in routes if r[0] == method and pattern(r[1]).match(request))
            with self.subTest(method=method, path=path):
                self.assertEqual(winner(now), winner(before))

    def test_layers(self):
        """app.py defines no routes; routers never import app (python app.py runs it as __main__)."""
        source = (ROOT / 'app.py').read_text(encoding='utf-8')
        self.assertNotRegex(source, r'@app\.(get|post|put|patch|delete|websocket)\(')
        self.assertLess(len(source.splitlines()), 150)
        for path in (ROOT / 'transcriptor').rglob('*.py'):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            names = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
            modules = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotIn('app', names | modules)
                if path.name == 'container.py' or path.parent.name != 'api':
                    self.assertFalse(any((m or '').startswith('transcriptor.api') for m in modules))


if __name__ == '__main__':
    unittest.main()
