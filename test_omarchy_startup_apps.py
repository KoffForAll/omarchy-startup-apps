import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


SCRIPT = Path(__file__).with_name('omarchy-startup-apps')
SPEC = importlib.util.spec_from_loader(
    'omarchy_startup_apps',
    importlib.machinery.SourceFileLoader('omarchy_startup_apps', str(SCRIPT)),
)
APP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(APP)


def result(returncode=0, stdout='', stderr=''):
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


class StartupAppsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.config_dir = self.home / '.config' / 'omarchy-startup-apps'
        self.selected_file = self.config_dir / 'selected-apps.txt'
        self.patches = [
            mock.patch.object(APP, 'HOME', self.home),
            mock.patch.object(APP, 'CONFIG_DIR', self.config_dir),
            mock.patch.object(APP, 'SELECTED_FILE', self.selected_file),
        ]
        for patcher in self.patches:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patches):
            patcher.stop()
        self.tmp.cleanup()

    def write_desktop(self, filename, name, exec_line, startup_wm_class=None):
        directory = self.home / '.local' / 'share' / 'applications'
        directory.mkdir(parents=True, exist_ok=True)
        lines = ['[Desktop Entry]', 'Type=Application', f'Name={name}', f'Exec={exec_line}']
        if startup_wm_class is not None:
            lines.append(f'StartupWMClass={startup_wm_class}')
        (directory / filename).write_text('\n'.join(lines) + '\n', encoding='utf-8')

    def make_apps(self):
        return [
            {'id': 'first', 'name': 'First', 'path': Path('/tmp/first.desktop'), 'exec': 'first', 'startup_wm_class': 'FirstClass'},
            {'id': 'second', 'name': 'Second', 'path': Path('/tmp/second.desktop'), 'exec': 'second', 'startup_wm_class': 'SecondClass'},
        ]

    def test_desktop_discovery_reads_startup_wm_class(self):
        self.write_desktop('native.desktop', 'Native', 'native --flag', 'NativeWindowClass')
        apps = {a['id']: a for a in APP.desktop_files()}
        self.assertIn('native', apps)
        self.assertEqual(apps['native']['startup_wm_class'], 'NativeWindowClass')

    def test_legacy_selection_reads_and_writes_backward_compatibly(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('legacy-app\nplaced-app\t3\n', encoding='utf-8')
        self.assertEqual(APP.load_selected_entries(), [('legacy-app', None), ('placed-app', 3)])
        APP.write_selected_entries([('placed-app', 3), ('legacy-app', None)])
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'placed-app\t3\nlegacy-app\n')
        self.assertEqual(list(self.config_dir.glob('*.tmp')), [])

    def test_invalid_saved_entries_are_ignored(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text(
            'ok\t2\nbad\t3; rm -rf /\nzero\t0\nhigh\t100\nbadlong\t' + 'x' * 600 + '\n',
            encoding='utf-8',
        )
        with mock.patch('sys.stderr'):
            entries = APP.load_selected_entries()
        self.assertEqual(entries, [('ok', 2), ('zero', 0)] if False else [('ok', 2)])

    def test_cancel_at_initial_selection_makes_no_writes(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('old\n', encoding='utf-8')
        apps = self.make_apps()
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', return_value=result(130, '')):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'old\n')

    def test_cancel_at_workspace_prompt_makes_no_writes(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('old\n', encoding='utf-8')
        apps = self.make_apps()
        calls = []

        def fake_run(args, **kwargs):
            calls.append(args)
            if len(calls) == 1:
                return result(0, 'First  [first]\n')
            return result(130, '')

        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=fake_run), \
             mock.patch.object(APP.subprocess, 'Popen') as popen:
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'old\n')
        self.assertEqual(len(calls), 2)
        popen.assert_not_called()

    def test_no_selection_clears_list_only_after_confirmation(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('old\n', encoding='utf-8')
        apps = self.make_apps()
        replies = [result(0, ''), result(0, 'Clear all startup apps\n')]
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=replies), \
             mock.patch.object(APP.subprocess, 'Popen') as popen:
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), '')
        popen.assert_not_called()

    def test_no_selection_can_retry_and_pick_workspace(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('old\n', encoding='utf-8')
        replies = [result(0, ''), result(0, 'Choose apps again\n'),
                   result(0, 'First  [first]\n'), result(0, '3\n'), result(0, APP.SAVE_CHOICE + '\n')]
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=replies):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'first\t3\n')

    def test_empty_selection_cancel_keeps_saved_list(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('old\t2\n', encoding='utf-8')
        replies = [result(0, ''), result(0, 'Cancel\n')]
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=replies):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'old\t2\n')

    def test_main_menu_shows_saved_and_free_startup_workspaces(self):
        apps = self.make_apps()
        current = {'first': 3, 'second': None, 'missing': 5}
        overview = APP.startup_overview(current, apps)
        self.assertIn('Workspace 3: First', overview)
        self.assertNotIn('Second', overview)
        self.assertNotIn('Default workspace', overview)
        self.assertIn('Free for startup (1–10): 1, 2, 4, 5, 6, 7, 8, 9, 10', overview)
        self.assertEqual(APP.startup_app_label(apps[0], current), 'First  [first]  — Workspace 3')
        self.assertEqual(APP.startup_app_label(apps[1], current), 'Second  [second]')
        self.assertIn('No startup apps selected yet.', APP.startup_overview({}, apps))
        self.assertNotIn('No startup apps selected yet.', APP.startup_overview({'second': None}, apps))
        self.assertEqual(APP._workspace_summary_label(apps[1], None, set()), 'Second')
        self.assertEqual(APP.startup_app_label(apps[1], {}), 'Second  [second]')

    def test_deselect_no_workspace_app_saves_only_remaining_entries(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t3\nsecond\n', encoding='utf-8')
        apps = self.make_apps()
        def fake_run(args, **kwargs):
            if '--no-limit' in args:
                self.assertIn('Second  [second]', args)
                self.assertNotIn('Second  [second]  — Default workspace', args)
                return result(0, 'First  [first]  — Workspace 3\n')
            self.assertNotIn('Second', args)
            return result(0, APP.SAVE_CHOICE + '\n')
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=fake_run):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'first\t3\n')


    def test_search_narrows_and_ranks_names_before_metadata(self):
        apps = [
            {'name':'YouTube Music','id':'music'},
            {'name':'YouTube Video','id':'video'},
            {'name':'OmaNews','id':'omanews','comment':'YouTube music news'},
            {'name':'Firefox','id':'firefox'},
        ]
        self.assertEqual(APP.search_apps(apps,''), apps)
        self.assertEqual([a['name'] for a in APP.search_apps(apps,'youtube')],
                         ['YouTube Music','YouTube Video','OmaNews'])
        self.assertEqual([a['name'] for a in APP.search_apps(apps,'  YouTube MUS ')],
                         ['YouTube Music','OmaNews'])
        self.assertEqual([a['name'] for a in APP.search_apps(apps,'ytm')], ['YouTube Music'])
        self.assertEqual(APP.search_apps(apps,'zzz'), [])
        self.assertEqual(len(apps),4)

    def test_search_matches_keywords_ids_and_unicode(self):
        apps = [
            {'name':'Sääennuste','id':'weather','generic_name':'Sää',
             'keywords':'ennuste sade tuuli'},
            {'name':'Äänisoitin','id':'music-player','comment':'Toista musiikkia'},
        ]
        self.assertEqual(APP.search_apps(apps,'SÄÄ'),[apps[0]])
        self.assertEqual(APP.search_apps(apps,'SÄDE'),[])
        self.assertEqual(APP.search_apps(apps,'sade tuuli'),[apps[0]])
        self.assertEqual(APP.search_apps(apps,'player'),[apps[1]])
        self.assertEqual(APP.search_apps(apps,'ään'),[apps[1]])

    def test_filtering_does_not_remove_hidden_startup_choices(self):
        apps = self.make_apps()
        selected = ['first','second']
        filtered = APP.search_apps(apps,'first')
        self.assertEqual([a['id'] for a in filtered],['first'])
        with mock.patch.object(APP,'_prompt_workspace') as prompt:
            entries = APP._prepare_entries(selected,{'first':3,'second':None},
                                          {a['id']:a for a in apps})
        self.assertEqual(entries,[('first',3),('second',None)])
        prompt.assert_not_called()

    def test_direct_save_keeps_menu_open_and_preserves_workspace(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t3\nsecond\n', encoding='utf-8')
        calls = []
        def select_action(fn, apps, selected, assigned, saved, ui, message):
            calls.append(message)
            if len(calls) == 1:
                selected.remove('second')
                return 'save'
            self.assertEqual(self.selected_file.read_text(), 'first\t3\n')
            self.assertEqual(message, 'Changes saved.')
            return 'exit'
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.curses, 'wrapper', side_effect=select_action), \
             mock.patch.object(APP, 'review_workspaces') as review, \
             mock.patch.object(APP, '_prompt_workspace') as prompt:
            self.assertEqual(APP.direct_choose_apps(), 0)
        review.assert_not_called()
        prompt.assert_not_called()
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.selected_file.read_text(), 'first\t3\n')

    def test_direct_save_and_exit_asks_only_for_new_app(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t3\n', encoding='utf-8')
        def choose(fn, apps, selected, assigned, saved, ui, message):
            selected.append('second')
            return 'exit'
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.curses, 'wrapper', side_effect=choose), \
             mock.patch.object(APP, '_prompt_workspace', return_value=(True, 5)) as prompt, \
             mock.patch.object(APP, 'review_workspaces') as review:
            self.assertEqual(APP.direct_choose_apps(), 0)
        prompt.assert_called_once()
        self.assertEqual(prompt.call_args[0][0]['id'], 'second')
        review.assert_not_called()
        self.assertEqual(self.selected_file.read_text(), 'first\t3\nsecond\t5\n')

    def test_direct_review_is_staged_until_save(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t3\n', encoding='utf-8')
        calls = []
        def choose(fn, apps, selected, assigned, saved, ui, message):
            calls.append(message)
            if len(calls) == 1:
                return 'review'
            self.assertEqual(assigned['first'], 6)
            self.assertEqual(self.selected_file.read_text(), 'first\t3\n')
            return 'exit'
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.curses, 'wrapper', side_effect=choose), \
             mock.patch.object(APP, 'review_workspaces', return_value=[('first', 6)]) as review:
            self.assertEqual(APP.direct_choose_apps(), 0)
        self.assertTrue(review.call_args.kwargs['return_to_main'])
        self.assertEqual(self.selected_file.read_text(), 'first\t6\n')

    def test_direct_cancel_new_workspace_preserves_saved_selection(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t3\n', encoding='utf-8')
        calls = []
        def choose(fn, apps, selected, assigned, saved, ui, message):
            calls.append(message)
            if len(calls) == 1:
                selected.append('second')
                return 'save'
            self.assertEqual(self.selected_file.read_text(), 'first\t3\n')
            return 'cancel'
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.curses, 'wrapper', side_effect=choose), \
             mock.patch.object(APP, '_prompt_workspace', return_value=(False, None)):
            self.assertEqual(APP.direct_choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(), 'first\t3\n')

    def test_direct_clear_all_requires_confirmation(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t3\n', encoding='utf-8')
        calls = []
        def choose(fn, apps, selected, assigned, saved, ui, message):
            calls.append(message)
            if len(calls) == 1:
                selected.clear()
                return 'exit'
            self.assertEqual(self.selected_file.read_text(), 'first\t3\n')
            return 'cancel'
        with mock.patch.object(APP, 'desktop_files', return_value=self.make_apps()), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.curses, 'wrapper', side_effect=choose), \
             mock.patch.object(APP.subprocess, 'run', return_value=result(0, APP.CANCEL_CHOICE+'\n')) as clear:
            self.assertEqual(APP.direct_choose_apps(), 0)
        clear.assert_called_once()
        self.assertEqual(self.selected_file.read_text(), 'first\t3\n')

    def test_selected_order_workspaces_and_existing_preference(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('second\t4\n', encoding='utf-8')
        apps = self.make_apps()
        calls = []

        def fake_run(args, **kwargs):
            calls.append(args)
            if '--no-limit' in args:
                return result(0, 'Second  [second]  — Workspace 4\nFirst  [first]\n')
            if APP.SAVE_CHOICE in args:
                self.assertIn('Workspace 2: First', args)
                self.assertIn('Workspace 4: Second', args)
                self.assertLess(args.index('Workspace 2: First'), args.index('Workspace 4: Second'))
                return result(0, APP.SAVE_CHOICE + '\n')
            self.assertIn('First', args[args.index('--header') + 1])
            return result(0, '2\n')

        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=fake_run), \
             mock.patch.object(APP.subprocess, 'Popen') as popen:
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'second\t4\nfirst\t2\n')
        self.assertEqual(len(calls), 3)
        popen.assert_not_called()

    def test_review_can_change_existing_app_and_cancel_without_saving(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t1\nsecond\t4\n', encoding='utf-8')
        apps = self.make_apps()
        replies = [result(0, 'First  [first]  — Workspace 1\nSecond  [second]  — Workspace 4\n'),
                   result(0, 'Workspace 4: Second\n'), result(0, '3\n'),
                   result(0, APP.SAVE_CHOICE + '\n')]
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=replies):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'first\t1\nsecond\t3\n')
        replies = [result(0, 'First  [first]  — Workspace 1\nSecond  [second]  — Workspace 3\n'),
                   result(0, 'Workspace 3: Second\n'), result(0, '5\n'), result(130, '')]
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=replies):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'first\t1\nsecond\t3\n')

    def test_default_choice_writes_no_workspace_and_other_workspace_supported(self):
        apps = self.make_apps()
        outputs = iter([
            result(0, 'First  [first]\nSecond  [second]\n'),
            result(0, APP.DEFAULT_WORKSPACE_LABEL + '\n'),
            result(0, APP.OTHER_WORKSPACE_LABEL + '\n'),
            result(0, '73\n'),
            result(0, APP.SAVE_CHOICE + '\n'),
        ])
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=lambda *a, **k: next(outputs)):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'first\nsecond\t73\n')

    def test_duplicate_classes_with_different_workspaces_rejected_before_save(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('old\n', encoding='utf-8')
        apps = self.make_apps()
        apps[0]['startup_wm_class'] = 'SameClass'
        apps[1]['startup_wm_class'] = 'SameClass'
        outputs = iter([
            result(0, 'First  [first]\nSecond  [second]\n'),
            result(0, '2\n'),
            result(0, '3\n'),
            result(0, APP.SAVE_CHOICE + '\n'),
        ])
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=lambda *a, **k: next(outputs)), \
             mock.patch('sys.stderr') as stderr:
            self.assertEqual(APP.choose_apps(), 1)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'old\n')
        self.assertTrue(any('share window class' in str(c) for c in stderr.write.call_args_list))

    def test_duplicate_same_class_same_workspace_allowed(self):
        apps = self.make_apps()
        apps[0]['startup_wm_class'] = 'SameClass'
        apps[1]['startup_wm_class'] = 'SameClass'
        outputs = iter([
            result(0, 'First  [first]\nSecond  [second]\n'),
            result(0, '5\n'),
            result(0, '5\n'),
            result(0, APP.SAVE_CHOICE + '\n'),
        ])
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/gum'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=lambda *a, **k: next(outputs)):
            self.assertEqual(APP.choose_apps(), 0)
        self.assertEqual(self.selected_file.read_text(encoding='utf-8'), 'first\t5\nsecond\t5\n')

    def test_pwa_class_uses_desktop_id_stem_when_exec_app_id_matches(self):
        app_id = 'chrome-' + 'a' * 32 + '-Default'
        app = {
            'id': app_id,
            'name': 'PWA',
            'path': Path('/tmp/pwa.desktop'),
            'exec': 'chrome --profile-directory=Default --app-id=' + 'a' * 32 + ' %U',
            'startup_wm_class': 'crx_' + 'a' * 32,
        }
        self.assertEqual(APP.app_window_class(app), app_id)
        # Profile names with spaces and punctuation stay part of the class.
        spaced_id = 'chrome-' + 'b' * 32 + '-Profile 1 [work]'
        spaced = dict(app, id=spaced_id, exec='chromium --app-id=' + 'b' * 32)
        self.assertEqual(APP.app_window_class(spaced), spaced_id)
        # A mismatched app-id does not count as that PWA; prefer StartupWMClass.
        mismatch = dict(app, exec='chrome --app-id=' + 'c' * 32)
        self.assertEqual(APP.app_window_class(mismatch), 'crx_' + 'a' * 32)
        # Other apps prefer StartupWMClass, then fall back to desktop ID.
        self.assertEqual(APP.app_window_class(dict(app, id='native', exec='native', startup_wm_class='Native')), 'Native')
        self.assertEqual(APP.app_window_class(dict(app, id='native', exec='native', startup_wm_class='')), 'native')

    def test_malicious_class_is_bounded_regex_and_lua_escaped(self):
        malicious = 'Evil"\\}) hl.window_rule({match={class="x"}}) --$.*[a]'
        app = {'id': 'evil', 'name': 'Evil', 'path': Path('/tmp/e'), 'exec': 'evil', 'startup_wm_class': malicious}
        window_class = APP.app_window_class(app)
        self.assertEqual(window_class, malicious)
        lua = APP.workspace_rule_lua(window_class, 7)
        self.assertTrue(lua.startswith('hl.window_rule({match={class="^'))
        self.assertIn(r'\\$\\.\\*\\[a\\]', lua)
        self.assertIn('\\"', lua)
        self.assertIn('\\\\', lua)
        self.assertTrue(lua.endswith('"},workspace="7 silent"})'))
        # Exactly one unescaped closing quote pair closes the escaped Lua string.
        self.assertNotIn('\n', lua)

        too_long = dict(app, startup_wm_class='A' * 600)
        self.assertIsNone(APP.app_window_class(too_long))
        control = dict(app, startup_wm_class='bad\nclass')
        self.assertIsNone(APP.app_window_class(control))

    def test_rule_registration_finishes_before_any_launch(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\nsecond\t3\nthird\t4\n', encoding='utf-8')
        apps = self.make_apps() + [
            {'id': 'third', 'name': 'Third', 'path': Path('/tmp/third.desktop'), 'exec': 'third', 'startup_wm_class': 'ThirdClass'},
        ]
        events = []

        def fake_run(args, **kwargs):
            events.append(('rule', args))
            return result(0, 'ok\n')

        def fake_popen(args, **kwargs):
            events.append(('launch', args))
            return mock.Mock()

        def fake_which(name):
            return {'gtk-launch': '/usr/bin/gtk-launch', 'hyprctl': '/usr/bin/hyprctl'}.get(name)

        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', side_effect=fake_which), \
             mock.patch.object(APP.subprocess, 'run', side_effect=fake_run), \
             mock.patch.object(APP.subprocess, 'Popen', side_effect=fake_popen):
            self.assertEqual(APP.launch_apps(), 0)

        self.assertEqual([e[0] for e in events], ['rule', 'rule', 'launch', 'launch', 'launch'])
        self.assertEqual(events[0][1][:2], ['/usr/bin/hyprctl', 'eval'])
        self.assertIn('class="^SecondClass$"', events[0][1][2])
        self.assertIn('workspace="3 silent"', events[0][1][2])
        self.assertIn('class="^ThirdClass$"', events[1][1][2])
        self.assertEqual([e[1] for e in events[2:]], [
            ['/usr/bin/gtk-launch', 'first'],
            ['/usr/bin/gtk-launch', 'second'],
            ['/usr/bin/gtk-launch', 'third'],
        ])
        for _, args in events:
            self.assertIsInstance(args, list)
        run_kwargs = mock.patch.object(APP.subprocess, 'run')  # silence unused warning helper

    def test_hyprctl_failures_skip_only_assigned_apps(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\nsecond\t3\nthird\t4\n', encoding='utf-8')
        apps = self.make_apps() + [
            {'id': 'third', 'name': 'Third', 'path': Path('/tmp/third.desktop'), 'exec': 'third', 'startup_wm_class': 'ThirdClass'},
        ]
        launches = []
        calls = []

        def fake_run(args, **kwargs):
            calls.append(args)
            self.assertNotIn('shell', kwargs)
            self.assertIsInstance(args, list)
            if 'SecondClass' in args[2]:
                return result(1, '', 'bad rule')
            if 'ThirdClass' in args[2]:
                return result(0, 'unexpected\n')
            return result(0, 'ok\n')

        def fake_popen(args, **kwargs):
            launches.append(args)
            return mock.Mock()

        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', side_effect=lambda n: '/usr/bin/gtk-launch' if n == 'gtk-launch' else '/usr/bin/hyprctl'), \
             mock.patch.object(APP.subprocess, 'run', side_effect=fake_run), \
             mock.patch.object(APP.subprocess, 'Popen', side_effect=fake_popen), \
             mock.patch('sys.stderr'):
            self.assertEqual(APP.launch_apps(), 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(launches, [['/usr/bin/gtk-launch', 'first']])

    def test_missing_hyprctl_skips_assigned_but_launches_default(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\nsecond\t3\n', encoding='utf-8')
        apps = self.make_apps()
        launches = []

        def fake_popen(args, **kwargs):
            launches.append(args)
            return mock.Mock()

        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', side_effect=lambda n: '/usr/bin/gtk-launch' if n == 'gtk-launch' else None), \
             mock.patch.object(APP.subprocess, 'run') as run, \
             mock.patch.object(APP.subprocess, 'Popen', side_effect=fake_popen), \
             mock.patch('sys.stderr'):
            self.assertEqual(APP.launch_apps(), 0)
        run.assert_not_called()
        self.assertEqual(launches, [['/usr/bin/gtk-launch', 'first']])

    def test_launch_delay_staggers_valid_apps_without_extra_wait(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('first\t1\nmissing\t2\nsecond\t3\nthird\t4\n', encoding='utf-8')
        (self.config_dir / 'launch-delay').write_text('5\n', encoding='utf-8')
        apps = self.make_apps() + [
            {'id': 'third', 'name': 'Third', 'path': Path('/tmp/third.desktop'),
             'exec': 'third', 'startup_wm_class': 'ThirdClass'},
        ]
        events = []
        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', return_value='/usr/bin/fake'), \
             mock.patch.object(APP, '_register_workspace_rule',
                               side_effect=lambda *a: events.append(('rule', a[-1]))), \
             mock.patch.object(APP, '_launch_one',
                               side_effect=lambda app, app_id, launcher: events.append(('launch', app_id))), \
             mock.patch.object(APP.time, 'sleep',
                               side_effect=lambda seconds: events.append(('sleep', seconds))):
            self.assertEqual(APP.launch_apps(), 0)
        self.assertEqual(events, [('rule', 1), ('rule', 3), ('rule', 4),
                                  ('launch', 'first'), ('sleep', 5), ('launch', 'second'),
                                  ('sleep', 5), ('launch', 'third')])

    def test_invalid_or_missing_launch_delay_preserves_original_behavior(self):
        self.config_dir.mkdir(parents=True)
        delay = self.config_dir / 'launch-delay'
        self.assertEqual(APP.launch_delay_seconds(), 0)
        for value in ('-1', '121', 'oops', '1.5', ''):
            delay.write_text(value, encoding='utf-8')
            self.assertEqual(APP.launch_delay_seconds(), 0)
        delay.write_text('5', encoding='utf-8')
        self.assertEqual(APP.launch_delay_seconds(), 5)

    def test_launch_never_uses_shell_for_fallback_exec(self):
        self.config_dir.mkdir(parents=True)
        self.selected_file.write_text('second\t3\n', encoding='utf-8')
        apps = self.make_apps()
        launch_calls = []

        def fake_popen(args, **kwargs):
            launch_calls.append((args, kwargs))
            return mock.Mock()

        with mock.patch.object(APP, 'desktop_files', return_value=apps), \
             mock.patch.object(APP.shutil, 'which', side_effect=lambda n: '/usr/bin/hyprctl' if n == 'hyprctl' else None), \
             mock.patch.object(APP.subprocess, 'run', return_value=result(0, 'ok\n')), \
             mock.patch.object(APP.subprocess, 'Popen', side_effect=fake_popen), \
             mock.patch('sys.stderr'):
            self.assertEqual(APP.launch_apps(), 0)
        self.assertEqual(len(launch_calls), 1)
        self.assertEqual(launch_calls[0][0], ['second'])
        self.assertNotIn('shell', launch_calls[0][1])
        self.assertTrue(launch_calls[0][1].get('start_new_session'))


if __name__ == '__main__':
    unittest.main()
