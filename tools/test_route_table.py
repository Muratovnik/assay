"""Route table contract: the owner's class pairs, enforced on Claude and Codex spawns.

Fixtures describe native spawn payloads; they are not native-client evidence.
"""
from __future__ import annotations

import json
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'hooks'))
sys.path.insert(0, str(ROOT / 'skills/route-subagents/scripts'))
from runtime import cli
from route_evidence import route_table
from route_evidence.core import ConfigurationProblem, EvidenceError
from route_evidence.service import load_config

CLAUDE_TABLE = {'basis': 'fixture', 'classes': {
    'gather': {'model': 'haiku', 'effort': 'medium', 'when': 'search and read'},
    'code': {'model': 'sonnet', 'effort': 'high', 'when': 'ordinary implementation'},
}}
CODEX_TABLE = {'classes': {
    'gather': {'model': 'gpt-6-luna', 'effort': 'medium', 'when': 'search and read'},
    'code': {'model': 'gpt-6.1-sol', 'effort': 'high', 'when': 'ordinary implementation'},
}}


class RouteTableTests(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / 'project'; self.project.mkdir()
        self.home = self.root / 'home'
        home = patch.object(Path, 'home', return_value=self.home); home.start(); self.addCleanup(home.stop)

    def config(self, client='claude', routes=None, pipeline=None, name='config.json'):
        document = {'schema_version': 5, 'client': client}
        if routes is not None:
            document['routes'] = routes
        if pipeline is not None:
            document['pipeline'] = pipeline
        path = self.root / name
        path.write_text(json.dumps(document), encoding='utf-8')
        return path

    def environment(self, client='claude', routes=None, pipeline=None, **extra):
        return {'ASSAY_ROUTING_CONFIG': str(self.config(client, routes, pipeline)), **extra}

    def reason(self, event, environment, client):
        result, error = cli.process(event, client, environment)
        self.assertIsNone(error)
        output = result.get('hookSpecificOutput', {})
        return output.get('permissionDecisionReason') if output.get('permissionDecision') == 'deny' else None

    def claude(self, **supplied):
        return {'hook_event_name': 'PreToolUse', 'tool_name': 'Agent', 'session_id': 's', 'tool_use_id': 't',
                'cwd': str(self.project), 'tool_input': {'prompt': 'Do the bounded task', **supplied}}

    def codex(self, **supplied):
        return {'hook_event_name': 'PreToolUse', 'tool_name': 'spawn_agent', 'session_id': 's',
                'tool_use_id': 't', 'cwd': str(self.project),
                'tool_input': {'message': 'Do the bounded task', **supplied}}

    def test_a_claude_launch_follows_its_declared_class(self):
        env = self.environment(routes=CLAUDE_TABLE)
        self.assertIsNone(self.reason(self.claude(description='code: fix the parser', model='sonnet',
                                                  effort='high'), env, 'claude'))
        self.assertIsNone(self.reason(self.claude(description='gather', model='haiku', effort='medium'),
                                      env, 'claude'))
        # The child's name follows the class; the class stays first.
        self.assertIsNone(self.reason(self.claude(description='code: parser errors — show the failing line',
                                                  model='sonnet', effort='high'), env, 'claude'))
        self.assertIn('task class', self.reason(self.claude(description='parser errors: code — show the failing line',
                                                            model='sonnet', effort='high'), env, 'claude'))
        for supplied, expected in (
                ({'description': 'fix the parser', 'model': 'sonnet', 'effort': 'high'}, 'task class'),
                ({'description': 'review: diff', 'model': 'sonnet', 'effort': 'high'}, 'task class'),
                ({'model': 'sonnet', 'effort': 'high'}, 'task class'),
                ({'description': 'code: x', 'model': 'opus', 'effort': 'high'}, "model='opus'"),
                ({'description': 'code: x', 'model': 'sonnet', 'effort': 'max'}, "effort='max'"),
                ({'description': 'code: x', 'model': 'sonnet'}, 'effort=None'),
                ({'description': 'codex: x', 'model': 'sonnet', 'effort': 'high'}, 'task class')):
            with self.subTest(supplied=supplied):
                reason = self.reason(self.claude(**supplied), env, 'claude')
                self.assertIn(expected, reason)
                self.assertIn('gather = haiku/medium', reason)

    def test_claude_exemptions_and_opt_out_pass(self):
        env = self.environment(routes=CLAUDE_TABLE,
                               pipeline={'mode': 'evidence-only', 'unrouted_agents': ['Explore']})
        self.assertIsNone(self.reason(self.claude(subagent_type='fork'), env, 'claude'))
        self.assertIsNone(self.reason(self.claude(resume='agent-1'), env, 'claude'))
        self.assertIsNone(self.reason(self.claude(subagent_type='Explore'), env, 'claude'))
        self.assertIn('task class', self.reason(self.claude(subagent_type='Plan'), env, 'claude'))
        self.assertIn('`gather: ...`', self.reason(self.claude(subagent_type='Plan'), env, 'claude'))
        off = self.environment(routes=CLAUDE_TABLE, pipeline={'mode': 'evidence-only', 'explicit_routes': 'off'})
        self.assertIsNone(self.reason(self.claude(), off, 'claude'))

    def test_an_environment_effort_override_is_refused_unless_it_matches(self):
        launch = self.claude(description='code: x', model='sonnet', effort='high')
        mismatch = self.environment(routes=CLAUDE_TABLE, CLAUDE_CODE_EFFORT_LEVEL='max')
        self.assertIn('CLAUDE_CODE_EFFORT_LEVEL', self.reason(launch, mismatch, 'claude'))
        same = self.environment(routes=CLAUDE_TABLE, CLAUDE_CODE_EFFORT_LEVEL='high')
        self.assertIsNone(self.reason(launch, same, 'claude'))

    def test_hyphenated_classes_are_only_valid_for_claude(self):
        routes = {'classes': {'bug-fix': CLAUDE_TABLE['classes']['code']}}
        claude = self.claude(description='bug-fix: parser errors', model='sonnet', effort='high')
        self.assertIsNone(self.reason(claude, self.environment('claude', routes), 'claude'))
        spawn = self.codex(task_name='bug-fix_parser_errors', model='sonnet',
                           reasoning_effort='high', fork_turns='none')
        env = self.environment('codex', routes)
        with self.assertRaisesRegex(EvidenceError, 'routes.classes.*Codex.*hyphen'):
            load_config(Path(env['ASSAY_ROUTING_CONFIG']))
        self.assertIn('hyphen', self.reason(spawn, env, 'codex'))

    def test_codex_requires_a_native_task_name_even_with_a_raw_table(self):
        routes = {'classes': {'bug-fix': CODEX_TABLE['classes']['code'], **CODEX_TABLE['classes']}}
        for label in ('bug-fix_parser_errors', 'code_parser-errors', 'code: parser'):
            with self.subTest(label=label):
                supplied = dict(task_name=label, model='gpt-6.1-sol', reasoning_effort='high', fork_turns='none')
                self.assertIn('task_name', route_table.check_launch('codex', 'spawn_agent', supplied, routes))

    def test_a_codex_spawn_follows_its_class_without_inheriting(self):
        env = self.environment('codex', CODEX_TABLE)
        good = {'task_name': 'code_parser_fix', 'model': 'gpt-6.1-sol', 'reasoning_effort': 'high',
                'fork_turns': 'none', 'agent_type': 'worker'}
        self.assertIsNone(self.reason(self.codex(**good), env, 'codex'))
        self.assertIsNone(self.reason(self.codex(**{**good, 'fork_turns': 3}), env, 'codex'))
        self.assertIsNone(self.reason(self.codex(**{**good, 'task_name': 'code_parser_errors_fix'}), env, 'codex'))
        self.assertIn('task class', self.reason(self.codex(**{**good, 'task_name': 'parser_errors_code_fix'}),
                                                env, 'codex'))
        for change, expected in (({'fork_turns': None}, 'fork_turns'), ({'fork_turns': 'all'}, 'fork_turns'),
                                 ({'reasoning_effort': 'low'}, "reasoning_effort='low'"),
                                 ({'model': 'gpt-6-luna'}, "model='gpt-6-luna'"),
                                 ({'task_name': 'parser_fix'}, 'task class'),
                                 # A task name is an identifier, so the example continues with an underscore.
                                 ({'task_name': 'parser_fix'}, '`gather_...`')):
            supplied = {key: value for key, value in {**good, **change}.items() if value is not None}
            with self.subTest(change=change):
                self.assertIn(expected, self.reason(self.codex(**supplied), env, 'codex'))

    def test_a_codex_agent_file_that_pins_other_settings_is_refused(self):
        env = self.environment('codex', CODEX_TABLE)
        agents = self.home / '.codex' / 'agents'; agents.mkdir(parents=True)
        (agents / 'pinned.toml').write_text('name = "pinned"\nmodel = "gpt-6-luna"\n', encoding='utf-8')
        (agents / 'same.toml').write_text('name = "same"\nmodel_reasoning_effort = "high"\n', encoding='utf-8')
        launch = {'task_name': 'code', 'model': 'gpt-6.1-sol', 'reasoning_effort': 'high', 'fork_turns': 'none'}
        self.assertIn('pins model', self.reason(self.codex(agent_type='pinned', **launch), env, 'codex'))
        self.assertIsNone(self.reason(self.codex(agent_type='same', **launch), env, 'codex'))
        project = self.project / '.codex' / 'agents'; project.mkdir(parents=True)
        (project / 'same.toml').write_text('model_reasoning_effort = "low"\n', encoding='utf-8')
        self.assertIn('pins model_reasoning_effort', self.reason(self.codex(agent_type='same', **launch), env, 'codex'))

    def test_namespaced_codex_hook_name_checks_the_class_and_preserves_native_evidence(self):
        env = self.environment('codex', CODEX_TABLE)
        event = {**self.codex(task_name='gather_probe', model='gpt-6-astra',
                              reasoning_effort='ultra', fork_turns='none'),
                 'tool_name': 'collaborationspawn_agent'}
        original = json.dumps(event, sort_keys=True)
        self.assertIn("model='gpt-6-astra'", self.reason(event, env, 'codex'))
        self.assertIn("reasoning_effort='ultra'", self.reason(event, env, 'codex'))
        good = {**event, 'tool_input': {**event['tool_input'], 'model': 'gpt-6-luna',
                                      'reasoning_effort': 'medium'}}
        self.assertIn('admitted as class `gather`', self.context(good, env, 'codex'))
        self.assertIn('task class', self.reason({**event, 'tool_input': {}}, env, 'codex'))
        self.assertIn('input must be an object', self.reason({**event, 'tool_input': None}, env, 'codex'))
        self.assertIsNone(self.reason(event, {}, 'codex'))
        self.assertIsNone(self.reason({**event, 'tool_name': 'foreignspawn_agent'}, env, 'codex'))
        self.assertEqual(json.dumps(event, sort_keys=True), original)

    def test_configured_launch_refuses_an_unreadable_binding_or_configuration(self):
        event = {**self.codex(), 'tool_name': 'collaborationspawn_agent'}
        missing = str(self.root / 'missing.json')
        data = self.root / 'plugin-data'; data.mkdir()
        (data / 'routing.json').write_text(json.dumps({'config': missing, 'cache_dir': str(self.root / 'cache')}),
                                           encoding='utf-8')
        for environment in ({'ASSAY_ROUTING_CONFIG': missing}, {'PLUGIN_DATA': str(data)}):
            with self.subTest(environment=environment):
                output = cli.explicit_routes(event, 'codex', environment)['hookSpecificOutput']
                self.assertEqual(output['permissionDecision'], 'deny')
                self.assertEqual(cli.explicit_routes({**event, 'tool_name': 'Read'}, 'codex', environment), {})

    def context(self, event, environment, client):
        result, error = cli.process(event, client, environment)
        self.assertIsNone(error)
        output = result.get('hookSpecificOutput', {})
        self.assertNotEqual(output.get('permissionDecision'), 'deny')
        return output.get('additionalContext', '')

    def test_a_refusal_says_how_to_choose_a_class_not_only_which_exist(self):
        # A primary holding an older skill learns the selection rule from the refusal alone.
        claude = {'ASSAY_ROUTING_CONFIG': str(self.config(routes=CLAUDE_TABLE, name='claude.json'))}
        codex = {'ASSAY_ROUTING_CONFIG': str(self.config('codex', CODEX_TABLE, name='codex.json'))}
        for reason in (self.reason(self.claude(description='fix the parser', model='sonnet', effort='high'), claude, 'claude'),
                       self.reason(self.claude(description='code: fix', model='opus', effort='medium'), claude, 'claude'),
                       self.reason(self.codex(task_name='parser_fix', fork_turns='none'), codex, 'codex')):
            self.assertIn('not the class whose pair you already chose', reason)
            self.assertIn('take the less demanding one', reason)

    def test_an_admitted_launch_is_reminded_to_record_its_reason_without_being_held(self):
        claude = {'ASSAY_ROUTING_CONFIG': str(self.config(routes=CLAUDE_TABLE, name='claude.json'))}
        codex = {'ASSAY_ROUTING_CONFIG': str(self.config('codex', CODEX_TABLE, name='codex.json'))}
        note = self.context(self.claude(description='code: fix the parser', model='sonnet', effort='high'),
                            claude, 'claude')
        self.assertIn('admitted as class `code` (sonnet/high)', note)
        self.assertIn('why the work fits its class', note)
        self.assertIn('original packet', note)
        self.assertIn('actual version', note)
        self.assertIn('caveats', note)
        self.assertNotIn('already exists', note)
        note = self.context(self.codex(task_name='gather_logs', model='gpt-6-luna', reasoning_effort='medium',
                                       fork_turns='none'), codex, 'codex')
        self.assertIn('admitted as class `gather` (gpt-6-luna/medium)', note)
        self.assertIn('original packet', note)
        self.assertIn('actual version', note)
        self.assertIn('caveats', note)
        self.assertIn('already exists', note)
        self.assertIn('task_name', note)
        # Exempt launches and launches without a table get no class note.
        self.assertNotIn('admitted as class', self.context(self.claude(subagent_type='fork'), claude, 'claude'))
        self.assertNotIn('admitted as class', self.context(
            self.claude(description='code: fix', model='sonnet', effort='high'), self.environment(), 'claude'))

    def test_first_use_check_reaches_the_launcher_even_without_a_checked_route(self):
        for client, table, launch, resumed in (
            ('claude', CLAUDE_TABLE, self.claude(description='code: fix', model='sonnet', effort='high'),
             self.claude(resume='worker')),
            ('codex', CODEX_TABLE, self.codex(task_name='gather_logs', model='gpt-6-luna',
                                            reasoning_effort='medium', fork_turns='none'),
             self.codex(agent_type='explorer')),
        ):
            routed = self.environment(client, table, {'mode': 'evidence-only', 'unrouted_agents': ['explorer']})
            for event, env in ((launch, routed), (resumed, routed), (launch, {})):
                with self.subTest(client=client, launch=event['tool_input'], routed=bool(env)):
                    note = self.context(event, env, client)
                    self.assertEqual(1, note.count('Before the first dependent action'))
                    for term in ('original packet', 'actual version', 'updates', 'caveats',
                                 'provisional', 'pending', 'correction'):
                        self.assertIn(term, note)
            for name in ('Read', 'other_spawn_agent'):
                self.assertNotIn('first dependent action', self.context({**launch, 'tool_name': name}, routed, client))

    def test_a_launch_the_table_does_not_check_is_pointed_at_the_table(self):
        # With a table, the generic launch reminder's wording would contradict it.
        table = {'ASSAY_ROUTING_CONFIG': str(self.config(routes=CLAUDE_TABLE, name='claude.json'))}
        exempt = {'ASSAY_ROUTING_CONFIG': str(self.config(
            routes=CLAUDE_TABLE, pipeline={'mode': 'evidence-only', 'unrouted_agents': ['Explore']},
            name='exempt.json'))}
        off = {'ASSAY_ROUTING_CONFIG': str(self.config(
            routes=CLAUDE_TABLE, pipeline={'mode': 'evidence-only', 'explicit_routes': 'off'}, name='off.json'))}
        codex = {'ASSAY_ROUTING_CONFIG': str(self.config(
            'codex', CODEX_TABLE, pipeline={'mode': 'evidence-only', 'unrouted_agents': ['explorer']},
            name='codex.json'))}
        for event, environment, client in ((self.claude(subagent_type='fork'), table, 'claude'),
                                           (self.claude(resume='agent-1'), table, 'claude'),
                                           (self.claude(subagent_type='Explore'), exempt, 'claude'),
                                           (self.claude(description='fix it'), off, 'claude'),
                                           (self.codex(agent_type='explorer', task_name='scan'), codex, 'codex')):
            with self.subTest(client=client, supplied=event['tool_input']):
                note = self.context(event, environment, client)
                self.assertIn("outside the owner's route table check", note)
                self.assertNotIn('routing checkpoint', note)
        # Without a table the generic reminder stays.
        self.assertIn('routing checkpoint', self.context(self.claude(subagent_type='fork'), self.environment(), 'claude'))

    def test_the_web_fetch_agent_stands_in_for_a_tool_and_is_not_routed(self):
        # Claude Code tells the model to call it like WebFetch: a class, a pair or a routing note would be wrong.
        launch = self.claude(description='read the hooks page', subagent_type='web-fetch')
        table = {'ASSAY_ROUTING_CONFIG': str(self.config(routes=CLAUDE_TABLE, name='claude.json'))}
        for environment in (table, self.environment(), {}):
            with self.subTest(environment=environment):
                self.assertEqual('', self.context(launch, environment, 'claude'))
        self.assertIsNone(route_table.check_launch('claude', 'Agent', launch['tool_input'], CLAUDE_TABLE))
        # Only the primary routes, so a subagent's launch of it is still refused.
        nested = {**launch, 'agent_id': 'child-1', 'agent_type': 'general-purpose'}
        self.assertIn('only the primary agent launches agents', self.reason(nested, table, 'claude'))

    def test_without_a_table_codex_is_untouched_and_claude_keeps_the_explicit_check(self):
        self.assertIsNone(self.reason(self.codex(task_name='x'), self.environment('codex'), 'codex'))
        self.assertIn('explicit model and effort', self.reason(self.claude(), self.environment(), 'claude'))

    def test_a_claude_subagent_cannot_launch_agents_of_its_own(self):
        # Nesting is on by default in current Claude Code; only the primary routes.
        table = {'ASSAY_ROUTING_CONFIG': str(self.config(routes=CLAUDE_TABLE, name='claude.json'))}
        off = {'ASSAY_ROUTING_CONFIG': str(self.config(
            routes=CLAUDE_TABLE, pipeline={'mode': 'evidence-only', 'explicit_routes': 'off'}, name='off.json'))}
        admitted = self.claude(description='code: fix the parser', model='sonnet', effort='high')
        for environment in (table, off, self.environment()):
            for supplied in (admitted['tool_input'], {'subagent_type': 'fork'}, {'resume': 'agent-1'}):
                with self.subTest(environment=environment, supplied=supplied):
                    event = {**self.claude(**supplied), 'agent_id': 'child-1', 'agent_type': 'general-purpose'}
                    reason = self.reason(event, environment, 'claude')
                    self.assertTrue(reason.startswith('Assay: only the primary agent launches agents'), reason)
                    self.assertIn('name that step in your report', reason)
        self.assertIsNone(self.reason(admitted, table, 'claude'))
        self.assertIsNone(self.reason({**self.claude(), 'agent_id': 'child-1', 'tool_name': 'Read'}, table, 'claude'))
        # Without a routing configuration ordinary delegation is untouched.
        self.assertIsNone(self.reason({**admitted, 'agent_id': 'child-1'}, {}, 'claude'))
        # Codex hook input does not name the calling agent, so the hook claims nothing there.
        codex = {'ASSAY_ROUTING_CONFIG': str(self.config('codex', CODEX_TABLE, name='codex.json'))}
        good = self.codex(task_name='code_fix', model='gpt-6.1-sol', reasoning_effort='high', fork_turns='none')
        self.assertIsNone(self.reason({**good, 'agent_id': 'child-1'}, codex, 'codex'))

    def test_other_tools_and_another_clients_configuration_are_untouched(self):
        env = self.environment(routes=CLAUDE_TABLE)
        self.assertIsNone(self.reason({**self.claude(), 'tool_name': 'Read'}, env, 'claude'))
        self.assertIsNone(self.reason(self.codex(task_name='x'), env, 'codex'))

    def test_the_table_is_validated_with_the_configuration(self):
        load_config(self.config(routes=CLAUDE_TABLE))
        def one(**changed):
            return {'classes': {'code': {'model': 'sonnet', 'effort': 'high', 'when': 'x', **changed}}}
        entry = one()['classes']['code']
        bad = (
            ('claude', [], 'key routes must be an object with classes'),
            ('claude', {'classes': {}}, 'routes.classes must be an object of 1 to 16 classes'),
            ('claude', {'classes': {'Code': entry}}, 'routes.classes requires names of 1–32 lowercase'),
            ('claude', {'classes': {'code_x': entry}}, 'routes.classes requires names of 1–32 lowercase'),
            ('claude', one(model='inherit'), 'routes.classes.code.model must be a model name'),
            ('claude', one(effort='ultra'), 'routes.classes.code.effort must be one of low, medium, high, xhigh, max'),
            ('claude', one(note='x'), 'routes.classes.code must be an object with exactly effort, model and when'),
            ('claude', one(when=' '), 'routes.classes.code.when must be a text of 1 to 300 characters'),
            ('claude', one(when='w' * 301), 'routes.classes.code.when must be a text of 1 to 300 characters'),
            ('claude', {**one(), 'basis': 'b' * 2001}, 'routes.basis must be a text of 1 to 2000 characters'),
            ('codex', one(effort='default'), 'routes.classes.code.effort must be an effort level of the client'),
            ('claude', {**one(), 'extra': 1}, 'key routes has unknown key extra; it accepts only basis, classes'),
            ('gemini', CLAUDE_TABLE, 'key client must be claude or codex when routes is set'),
        )
        for client, routes, cause in bad:
            with self.subTest(client=client, cause=cause):
                with self.assertRaises(ConfigurationProblem) as caught:
                    load_config(self.config(client, routes))
                self.assertIn(cause, str(caught.exception))
        load_config(self.config(routes={**one(when='w' * 300), 'basis': 'b' * 2000}))
        load_config(self.config('codex', {'classes': {'code': {'model': 'gpt-6.1-sol', 'effort': 'ultra',
                                                               'when': 'x'}}}))

    def test_routing_status_shows_the_table_before_any_launch(self):
        from route_evidence.cache import Cache
        from route_evidence.service import RoutingService
        cache = Cache(self.root / 'cache')
        configured = RoutingService(cache, client='claude', config=load_config(self.config(routes=CLAUDE_TABLE)),
                                    offline=True).status()
        self.assertEqual(configured['routes']['classes']['code'],
                         {'model': 'sonnet', 'effort': 'high', 'when': 'ordinary implementation'})
        bare = RoutingService(cache, client='claude', config=load_config(self.config()), offline=True).status()
        self.assertEqual(bare['routes'], {'status': 'not_configured'})

    def test_routing_status_follows_the_table_the_hook_reads(self):
        # The MCP service lives as long as the session while the hook rereads the
        # file on every launch; an edited table must reach both without a restart.
        import argparse
        from benchmark_router import add_options, make_service
        path = self.config(routes=CLAUDE_TABLE)
        parser = argparse.ArgumentParser(); add_options(parser)
        args = parser.parse_args(['--config', str(path), '--cache-dir', str(self.root / 'cache'), '--offline'])
        with patch.object(os, 'environ', dict(os.environ, ASSAY_ROUTING_CONFIG=str(path))):
            service = make_service(args)
        self.assertEqual(set(service.status()['routes']['classes']), {'gather', 'code'})

        edited = {'basis': 'fixture', 'classes': {
            **CLAUDE_TABLE['classes'],
            'code': {'model': 'opus', 'effort': 'high', 'when': 'ordinary implementation'},
            'trace': {'model': 'opus', 'effort': 'medium', 'when': 'find out why something works'},
        }}
        self.config(routes=edited)
        status = service.status()
        self.assertEqual(status['routes']['classes']['code']['model'], 'opus')
        self.assertIn('trace', status['routes']['classes'])
        self.assertIsNone(status['configuration']['error'])

        # A broken edit keeps the last valid table and says so; it is not shown as current.
        path.write_text('{"schema_version": 5, "client": "claude", "routes": ', encoding='utf-8')
        broken = service.status()
        self.assertEqual(broken['routes']['classes']['code']['model'], 'opus')
        self.assertTrue(broken['configuration']['error'])

        # The service keeps the client it started with; a config for another client is refused.
        self.config(client='codex', routes=CODEX_TABLE)
        foreign = service.status()
        self.assertEqual(foreign['client'], 'claude')
        self.assertEqual(foreign['routes']['classes']['code']['model'], 'opus')
        self.assertTrue(foreign['configuration']['error'])

    def test_candidates_propose_the_cheapest_pair_indistinguishable_from_the_best(self):
        from route_evidence.route_table import candidates
        rows = [{'model': 'A', 'effort': 'low', 'score': 0.40, 'cost_usd': 0.1, 'subset': 'main'},
                {'model': 'B', 'effort': 'high', 'score': 0.50, 'cost_usd': 0.4, 'subset': 'main'},
                {'model': 'C', 'effort': 'medium', 'score': 0.55, 'cost_usd': 0.8, 'subset': 'main'},
                {'model': 'C', 'effort': 'max', 'score': 0.54, 'cost_usd': 6.0, 'subset': 'main'},
                {'model': 'D', 'effort': 'low', 'score': 0.90, 'cost_usd': 0.01, 'subset': 'other'},
                {'model': 'E', 'effort': 'low', 'score': None, 'cost_usd': 0.01, 'subset': 'main'}]
        result = candidates(rows, band=0.07, subset='main')
        by = {(r['model'], r['effort']): r for r in result['rows']}
        self.assertEqual(set(by), {('A', 'low'), ('B', 'high'), ('C', 'medium'), ('C', 'max')})
        self.assertEqual([k for k, r in by.items() if r['proposal']], [('B', 'high')])
        self.assertEqual({k for k, r in by.items() if r['within_band']}, {('B', 'high'), ('C', 'medium'), ('C', 'max')})
        self.assertFalse(by[('C', 'max')]['frontier'])
        self.assertTrue(by[('A', 'low')]['frontier'])
        self.assertTrue(candidates(rows, band=0.0, subset='main')['rows'][2]['proposal'])
        self.assertEqual(candidates(rows, band=0.07, subset='none')['status'], 'no_measured_pairs')
        with self.assertRaises(EvidenceError):
            candidates(rows, band=1.5)

    def test_candidates_match_a_harness_by_lexical_identity(self):
        # Boards label the agent "Claude Code"; a caller may write claude-code.
        from route_evidence.route_table import candidates
        rows = [{'model': 'A', 'effort': 'high', 'score': 0.5, 'cost_usd': 0.4, 'harness': 'Claude Code'},
                {'model': 'B', 'effort': 'high', 'score': 0.6, 'cost_usd': 0.5, 'harness': 'Codex'}]
        for spelling in ('claude-code', 'Claude Code', 'CLAUDE_CODE'):
            self.assertEqual([r['model'] for r in candidates(rows, band=0.07, harness=spelling)['rows']], ['A'])
        self.assertEqual(candidates(rows, band=0.07, harness='claude')['status'], 'no_measured_pairs')

    def terminal_rows(self, *counts):
        # Shaped like the Terminal-Bench hub rows: no per-task cost, only run totals.
        totals = [4718.65, 7333.64, 2393.88]
        return [{'model': f'M{i}', 'effort': 'max', 'score': 0.6 - i / 10, 'cost_usd': None, 'harness': 'Claude Code',
                 'subset': 'all', 'sample_count': count, 'aggregate_usage': {'total_cost_usd': totals[i]}}
                for i, count in enumerate(counts)]

    def test_candidates_price_run_totals_per_attempt_when_attempt_counts_agree(self):
        from route_evidence.route_table import candidates
        rows = self.terminal_rows(330, 330) + [
            {'model': 'free', 'effort': 'max', 'score': 0.1, 'cost_usd': None, 'harness': 'Claude Code',
             'sample_count': 330, 'aggregate_usage': {'total_cost_usd': 0.0}},
            {'model': 'unpriced', 'effort': 'max', 'score': 0.2, 'cost_usd': None, 'harness': 'Claude Code',
             'sample_count': 330, 'aggregate_usage': {}}]
        result = candidates(rows, band=0.07, harness='claude-code')
        self.assertEqual(result['status'], 'ok')
        self.assertIn('derived', result['cost_basis'])
        costs = {r['model']: r['cost_usd'] for r in result['rows']}
        self.assertEqual(set(costs), {'M0', 'M1'})
        self.assertAlmostEqual(costs['M0'], 4718.65 / 330)
        self.assertAlmostEqual(costs['M1'], 7333.64 / 330)
        self.assertEqual([r['model'] for r in result['rows'] if r['proposal']], ['M0'])
        self.assertIsNone(rows[0]['cost_usd'])

    def test_candidates_refuse_run_totals_over_different_attempt_counts(self):
        from route_evidence.route_table import candidates
        result = candidates(self.terminal_rows(330, 165), band=0.07)
        self.assertEqual(result, {'status': 'no_measured_pairs', 'rows': [],
                                  'reason': 'run_totals_differ_in_sample_count'})

    def test_candidates_prefer_published_cost_and_never_mix_units(self):
        from route_evidence.route_table import candidates
        rows = self.terminal_rows(330) + [{'model': 'P', 'effort': 'high', 'score': 0.4, 'cost_usd': 0.9,
                                           'harness': 'Claude Code', 'subset': 'all'}]
        result = candidates(rows, band=0.07)
        self.assertEqual([r['model'] for r in result['rows']], ['P'])
        self.assertEqual(result['cost_basis'], 'published API cost, not quota')

    def test_an_invalid_table_follows_the_configuration_source_contract(self):
        # Either configured source must remain closed when validation fails.
        launch = self.claude(model='sonnet', effort='high')
        explicit = self.environment(routes={'classes': {}})
        self.assertIn('routes.classes must be an object of 1 to 16 classes', self.reason(launch, explicit, 'claude'))
        data = self.root / 'plugin-data'; data.mkdir()
        (data / 'routing.json').write_text(json.dumps({'config': str(self.config(routes={'classes': {}})),
                                                       'cache_dir': str(self.root / 'cache')}), encoding='utf-8')
        result, error = cli.process(launch, 'claude', {'PLUGIN_DATA': str(data)})
        self.assertEqual('deny', result['hookSpecificOutput']['permissionDecision'])
        self.assertIn('routes.classes must be an object of 1 to 16 classes',
                      result['hookSpecificOutput']['permissionDecisionReason'])
        self.assertIsNone(error)


if __name__ == '__main__':
    unittest.main()
