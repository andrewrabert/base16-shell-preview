import curses
import unittest
from unittest.mock import Mock, patch

import base16_shell_preview as preview


class SearchTests(unittest.TestCase):
    def run_keys(self, names, keys):
        themes = [Mock() for _ in names]
        previews = []
        for theme, name in zip(themes, names):
            theme.name = name
            theme.apply.side_effect = lambda name=name: previews.append(name)

        screen = Mock()
        screen.get_wch.side_effect = keys
        with patch.object(preview, 'curses', spec=curses) as terminal, \
                patch.object(preview, 'get_installed_theme', return_value=None):
            terminal.KEY_BACKSPACE = curses.KEY_BACKSPACE
            preview.run_curses_app(screen, themes)
        return previews, [t.name for t in themes if t.install.called]

    def test_first_prefix_gives_way_to_an_exact_match(self):
        names = ['snow', 'nord-light', 'nord-dark', 'nord']
        previews, installed = self.run_keys(names, '/NORD\nq')
        self.assertEqual(previews, ['snow', 'nord-light', 'nord'])
        self.assertEqual(installed, [])

    def test_scroll_to_substring_and_install_only_after_leaving_search(self):
        names = [str(i) for i in range(30)] + ['aqua']
        previews, installed = self.run_keys(names, '/qu\n\n')
        self.assertEqual(previews[-1], 'aqua')
        self.assertEqual(installed, ['aqua'])

    def test_cancel_restores_selection_after_scrolling(self):
        names = ['light'] + [str(i) for i in range(30)] + ['dark']
        previews, installed = self.run_keys(names, '/dark\x1b\n')
        self.assertEqual(previews, ['light', 'dark', 'light'])
        self.assertEqual(installed, ['light'])

    def test_edit_and_clear_query_after_a_miss(self):
        keys = ['/', 'b', 'x', curses.KEY_BACKSPACE, '\x7f', '\n', 'q']
        previews, installed = self.run_keys(['red', 'blue'], keys)
        self.assertEqual(previews, ['red', 'blue', 'red'])
        self.assertEqual(installed, [])

    def test_enter_on_a_miss_keeps_search_active(self):
        previews, installed = self.run_keys(['red', 'blue'], '/bx\n\x1b\n')
        self.assertEqual(previews, ['red', 'blue', 'red'])
        self.assertEqual(installed, ['red'])
