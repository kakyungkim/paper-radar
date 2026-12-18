import datetime as dt
from unittest.mock import Mock
from urllib.error import HTTPError

import pytest
from scripts import notify_paper as notice


@pytest.fixture
def channel(monkeypatch):
    monkeypatch.delenv('WEEK', raising=False)
    monkeypatch.setattr(notice.subprocess, 'check_output', Mock(return_value=b''))
    monkeypatch.setattr(notice.subprocess, 'run', Mock())
    monkeypatch.setattr(notice, 'telegram', Mock())
    monkeypatch.setattr(notice, 'fetch', Mock(return_value=''))
    yield
    notice.telegram.assert_not_called()
    notice.subprocess.run.assert_not_called()


def at(day, hour):
    return dt.datetime(2026, 12, day, hour, tzinfo=notice.KST)


def test_delayed_run_checks_previous_issue(channel):
    notice.subprocess.check_output.return_value=b'reserved'
    notice.main(at(17, 6))
    assert notice.subprocess.check_output.call_args.args[0][-1].endswith('2026-W47')
    notice.fetch.assert_not_called()


def test_wait_for_publication(channel, capsys):
    notice.main(at(19, 12))
    assert 'Waiting' in capsys.readouterr().out
    notice.fetch.side_effect=['2026-W50.html', HTTPError('',404,'',{},None)]
    notice.main(at(19, 16))


def test_late_or_explicit_missing_fails(channel, monkeypatch):
    with pytest.raises(SystemExit):
        notice.main(at(19, 22))
    monkeypatch.setenv('WEEK', '2026-W50')
    with pytest.raises(SystemExit):
        notice.main(at(19, 12))


def test_archive_outage_fails(channel):
    notice.fetch.side_effect=HTTPError('',503,'',{},None)
    with pytest.raises(HTTPError):
        notice.main(at(19, 12))
