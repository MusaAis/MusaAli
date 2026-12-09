import datetime, json, os
from pathlib import Path
import pytest
import check_fresh, github_activity, sitedata, update_stats

ROOT = Path(__file__).resolve().parent.parent
TODAY = '2026-12-10'


def stats_file(tmp_path, **extra):
    base = {'as_of': '2026-12-08',
            'agorafx': {'users': 160, 'predictions': 12142, 'tvl': 17858, 'decisions': 100, 'x402': 50, 'accuracy': 49.4,
                        'markets': 90, 'staked': 3900, 'slashed': 1400},
            'kudiarc': {'as_of': '2026-12', 'swaps': 1955, 'wallets': 506, 'volume': 129280, 'yield_usyc': 11904},
            'ceedebooks': {'as_of': '2026-12-09', 'tags': 44, 'latest': 'v1.3.4.4'}}
    base.update(extra)
    f = tmp_path / 'stats.json'
    f.write_text(json.dumps(base))
    return f


def fake_get(table):
    def get(base, path, timeout=25):
        v = table[path]
        if isinstance(v, Exception):
            raise v
        return v
    return get


AGORA = {'/stats': {'markets': {'total': 95, 'active': 3, 'resolved': 92}, 'agent': {'total_decisions': 120, 'x402_payments': 60}},
         '/agent/reputation': {'accuracy_pct': 50.1, 'total_staked_usdc': 4000.4, 'total_slashed_usdc': 1500.2},
         '/stats/chain/v5': {'tvl_usdc': 18000.9}}
KUDI = {'/api/admin/stats': {'swap_count': 2000, 'unique_wallets': 510, 'total_swap_volume': 130000.5},
        '/api/yield/stats': {'protocol_tvl': 12000.25}}


def test_full_refresh_updates_everything_and_dates(tmp_path, monkeypatch):
    f = stats_file(tmp_path)
    monkeypatch.setenv('AGORAFX_API', 'https://x')
    monkeypatch.setattr(update_stats, 'get', fake_get({**AGORA, **KUDI}))
    monkeypatch.setattr(update_stats, 'version_tags', lambda: {'tags': 45, 'latest': 'v1.3.4.5'})
    S = update_stats.main(f, TODAY)
    assert S['as_of'] == TODAY and S['kudiarc']['as_of'] == TODAY and S['ceedebooks']['as_of'] == TODAY
    assert S['agorafx']['settled'] == 92 and S['agorafx']['active'] == 3 and S['agorafx']['tvl'] == 18001
    assert S['kudiarc']['swaps'] == 2000 and S['ceedebooks']['tags'] == 45


def test_failed_source_keeps_values_and_old_date(tmp_path, monkeypatch, capsys):
    f = stats_file(tmp_path)
    monkeypatch.setenv('AGORAFX_API', 'https://x')
    table = {**AGORA, **KUDI, '/stats/chain/v5': TimeoutError('slow')}
    monkeypatch.setattr(update_stats, 'get', fake_get(table))
    monkeypatch.setattr(update_stats, 'version_tags', lambda: (_ for _ in ()).throw(RuntimeError('git down')))
    S = update_stats.main(f, TODAY)
    assert S['as_of'] == '2026-12-08'                      # one AgoraFX job failed, so the date does not advance
    assert S['agorafx']['tvl'] == 17858                    # and its last value is kept
    assert S['agorafx']['markets'] == 95                   # jobs that worked still apply
    assert S['ceedebooks']['as_of'] == '2026-12-09'
    assert S['kudiarc']['as_of'] == TODAY
    assert '::warning::' in capsys.readouterr().out


def test_kudiarc_fallback_shapes_and_zero_answers_are_ignored(tmp_path, monkeypatch):
    f = stats_file(tmp_path)
    monkeypatch.delenv('AGORAFX_API', raising=False)
    table = {'/api/admin/stats': {'swap_count': 0, 'unique_wallets': 0, 'total_swap_volume': 0},
             '/api/yield/stats': {'apy': 4.86, 'total_supply': 0}}      # the API's own fallback answer
    monkeypatch.setattr(update_stats, 'get', fake_get(table))
    monkeypatch.setattr(update_stats, 'version_tags', lambda: {'tags': 44, 'latest': 'v1.3.4.4'})
    S = update_stats.main(f, TODAY)
    assert S['kudiarc']['swaps'] == 1955 and S['kudiarc']['volume'] == 129280
    assert S['kudiarc']['as_of'] == '2026-12'


def test_cumulative_counters_never_go_down(tmp_path, monkeypatch):
    f = stats_file(tmp_path)
    monkeypatch.setenv('AGORAFX_API', 'https://x')
    low = {**AGORA, '/stats': {'markets': {'total': 10, 'active': 0, 'resolved': 10}, 'agent': {'total_decisions': 5, 'x402_payments': 5}}}
    monkeypatch.setattr(update_stats, 'get', fake_get({**low, **KUDI}))
    monkeypatch.setattr(update_stats, 'version_tags', lambda: {'tags': 44, 'latest': 'v1.3.4.4'})
    S = update_stats.main(f, TODAY)
    assert S['agorafx']['markets'] == 90 and S['agorafx']['decisions'] == 100


def calendar(start, counts):
    return {(start + datetime.timedelta(days=i)).isoformat(): n for i, n in enumerate(counts)}


def test_activity_replaces_window_and_keeps_older_days(tmp_path, monkeypatch):
    f = tmp_path / 'github.json'
    f.write_text(json.dumps({'days': {'2025-01-01': 4, '2026-12-05': 50, '2026-12-06': 99}, 'as_of': '2026-12-01'}))
    monkeypatch.setenv('GH_STATS_TOKEN', 't')
    today = datetime.date(2026, 12, 10)
    fresh = calendar(today - datetime.timedelta(days=9), [0, 3, 0, 0, 0, 16, 0, 0, 1, 2])
    out = github_activity.main(f, today, fetch=lambda *a: fresh)
    assert out['days']['2025-01-01'] == 4                # older than the window: kept
    assert out['days']['2026-12-06'] == 16               # inside the window: replaced by the calendar, not max()ed
    assert '2026-12-05' not in out['days']               # the calendar says 0 for that day, so the old count goes
    assert '2026-12-02' in out['days'] and '2026-12-03' not in out['days']   # zero days are not stored
    assert out['as_of'] == '2026-12-10'


def test_activity_without_token_or_on_error_writes_nothing(tmp_path, monkeypatch, capsys):
    f = tmp_path / 'github.json'
    f.write_text('{"days": {}, "as_of": "2026-12-01"}')
    monkeypatch.delenv('GH_STATS_TOKEN', raising=False); monkeypatch.delenv('GITHUB_TOKEN', raising=False)
    assert github_activity.main(f, datetime.date(2026, 12, 10)) is None
    monkeypatch.setenv('GH_STATS_TOKEN', 't')
    boom = lambda *a: (_ for _ in ()).throw(RuntimeError('401'))
    assert github_activity.main(f, datetime.date(2026, 12, 10), fetch=boom) is None
    assert json.loads(f.read_text())['as_of'] == '2026-12-01'
    assert capsys.readouterr().out.count('::warning::') == 2


def test_check_fresh_flags_old_and_missing_sources(tmp_path):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data/stats.json').write_text(json.dumps({'as_of': '2026-12-09', 'kudiarc': {'as_of': '2026-12'},
                                                          'ceedebooks': {'as_of': '2026-12-09'}}))
    (tmp_path / 'data/github.json').write_text(json.dumps({'days': {}}))
    bad = check_fresh.stale(tmp_path, datetime.date(2026, 12, 10), 3, '')
    assert any('KudiArc' in b for b in bad) and any('GitHub' in b and 'never' in b for b in bad)
    assert not any('AgoraFX' in b or 'CeedeBooks' in b for b in bad)
    assert check_fresh.stale(tmp_path, datetime.date(2026, 12, 10), 3, 'kudiarc,github') == []


def test_settled_sentence_only_when_the_api_reported_it():
    P = lambda: [{'slug': 'agorafx', 'stats': [{'l': 'Users', 'v': '1'}]}]
    g = {'users': 1, 'predictions': 1, 'tvl': 1, 'decisions': 1, 'x402': 1, 'accuracy': 1.0, 'markets': 5, 'staked': 1, 'slashed': 1}
    p = P(); sitedata.apply_stats(p, {'as_of': '2026-12-08', 'agorafx': g})
    assert 'settled' not in p[0]['more']
    p = P(); sitedata.apply_stats(p, {'as_of': '2026-12-08', 'agorafx': {**g, 'settled': 5, 'active': 0}})
    assert 'Every market it created has been settled.' in p[0]['more']
    p = P(); sitedata.apply_stats(p, {'as_of': '2026-12-08', 'agorafx': {**g, 'settled': 3, 'active': 2}})
    assert '3 have settled and 2 are still open' in p[0]['more']


def test_fmt_date():
    assert sitedata.fmt_date('2026-12-08') == '8 Dec 2026'
    assert sitedata.fmt_date('2026-12') == 'Dec 2026'
    assert sitedata.fmt_date('nope') == '' and sitedata.fmt_date(None) == ''


def test_unknown_cv_placeholder_fails_loudly(tmp_path):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data/cv.json').write_text(json.dumps({
        'location': 'x', 'projects': {'a': {'text': 't', 'metrics': '{nope} things', 'links': []}}, 'eyebrow': '', 'title': '',
        'summary': '', 'experience': [], 'recognition': [], 'footnote': ''}))
    D = {'S': {'email': 'e@x', 'url': 'https://x.y', 'github': 'https://g', 'x': 'https://x', 'headline': '', 'edu': ''},
         'P': [{'slug': 'a', 'name': 'A', 'status': '', 'stats': [{'l': 'Users', 'v': '1'}], 'links': []}], 'ASOF': {}, 'ST': {}}
    with pytest.raises(SystemExit) as e:
        sitedata.cv_model(tmp_path, D)
    assert 'nope' in str(e.value) and 'users' in str(e.value)
