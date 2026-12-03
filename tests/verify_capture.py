#!/usr/bin/env python3
"""Whole-window capture: filter out-of-range, double-read agreement, truncation guard, downtime recovery."""
import json
import pathlib
import sys
import tempfile
import datetime as dt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import review_run as review
import update_inbox as inbox


def msg(mid, time, content='请核对演示事项。', sender='fixture-person', cid='fixture-chat'):
    return {'openConversationId': cid, 'openMessageId': mid, 'createTime': time,
            'sender': '演示同事', 'senderOpenDingTalkId': sender, 'content': content}


def window(groups, truncated=False, exhausted=True, more=False):
    return {'success': True,
            'paging': {'truncated': truncated, 'sourceExhausted': exhausted, 'hasMore': more,
                       'pages': 1, 'total': sum(len(g['messages']) for g in groups)},
            'result': {'hasMore': more, 'nextCursor': '', 'conversationMessagesList': groups}}


def chat(cid, messages, title='演示', single=True):
    return {'openConversationId': cid, 'title': title, 'singleChat': single, 'messages': messages}


def rejects(call, label):
    try:
        call()
    except ValueError:
        return
    raise AssertionError('Should reject: ' + label)


def fresh(tmp, name, end='2026-11-01T14:00:00+08:00', **cfg):
    project = pathlib.Path(tmp) / name
    root = project / 'data'
    runs = project / 'work/runs'
    config = {'timeZone': 'Asia/Taipei', 'profile': 'fixture:person', 'earliestDate': '2026-10-01',
              'dataDirectory': str(root), 'selfOpenDingTalkId': 'fixture-self', **cfg}
    run = review.start(runs, config, root, end)['run']
    return runs, root, config, run


def feed(runs, run, resp):
    """Two identical whole-window reads commit the capture."""
    review.capture(runs, run, resp)
    return review.capture(runs, run, resp)


def verify_happy_and_boundary():
    with tempfile.TemporaryDirectory(prefix='todo-capture-') as tmp:
        runs, root, config, run = fresh(tmp, 'happy')
        resp = window([chat('fixture-chat', [msg('m1', '2026-11-01 09:00:00'), msg('m2', '2026-11-01 10:00:00')])])
        assert review.capture(runs, run, resp)['phase'] == 'fetch'
        done = review.capture(runs, run, resp)
        assert done['phase'] == 'review' and done['messages'] == 2 and done['pages'] == 1
        # An out-of-range message is dropped, not rejected: the run still completes.
        runs, root, config, run = fresh(tmp, 'boundary', end='2026-11-01T14:00:00+08:00')
        resp = window([chat('fixture-chat', [msg('early', '2026-10-25 13:59:54'), msg('in', '2026-11-01 09:00:00')])])
        done = feed(runs, run, resp)
        assert done['phase'] == 'review' and done['messages'] == 1
        state = review.load_run(runs, run)[1]
        assert state['outOfRangeDropped'] == 1
        ids = [m['openMessageId'] for m in review.read(runs / run / 'messages.json')]
        assert ids == ['in']
        # A window whose only message is out of range commits an empty review.
        runs, root, config, run = fresh(tmp, 'empty')
        done = feed(runs, run, window([chat('fixture-chat', [msg('early', '2026-10-01 00:00:00')])]))
        assert done['phase'] == 'review' and done['messages'] == 0
        # Varying subsets: the union commits once a read adds nothing new.
        runs, root, config, run = fresh(tmp, 'converge')
        m1, m2 = msg('m1', '2026-11-01 09:00:00'), msg('m2', '2026-11-01 09:05:00')
        review.capture(runs, run, window([chat('fixture-chat', [m1])]))
        review.capture(runs, run, window([chat('fixture-chat', [m1, m2])]))
        done = review.capture(runs, run, window([chat('fixture-chat', [m1])]))
        assert done['phase'] == 'review' and done['messages'] == 2
    print('PASS: whole-window union commit, out-of-range filtered, empty window, varying subsets converge')


def verify_guards():
    with tempfile.TemporaryDirectory(prefix='todo-capture-guard-') as tmp:
        runs, root, config, run = fresh(tmp, 'guard')
        good = window([chat('fixture-chat', [msg('m1', '2026-11-01 09:00:00')])])
        rejects(lambda: review.capture(runs, run, {'success': False}), 'API failure is not empty')
        rejects(lambda: review.capture(runs, run, window([chat('c', [msg('m', '2026-11-01 09:00:00')])], truncated=True)), 'truncated source')
        rejects(lambda: review.capture(runs, run, window([chat('c', [msg('m', '2026-11-01 09:00:00')])], exhausted=False)), 'source not exhausted')
        rejects(lambda: review.capture(runs, run, window([chat('c', [msg('m', '2026-11-01 09:00:00')])], more=True)), 'still has more')
        # Reads that keep contributing new messages never settle; the budget fails the run.
        for i in range(1, 6):
            resp = window([chat('c', [msg(f'm{j}', '2026-11-01 09:00:00') for j in range(1, i + 1)])])
            if i < 5:
                assert review.capture(runs, run, resp)['phase'] == 'fetch'
            else:
                rejects(lambda: review.capture(runs, run, resp), 'source never converges')
        assert review.load_run(runs, run)[1]['phase'] == 'fetch'
        assert not (runs / run / 'messages.json').exists()
    print('PASS: failure/truncation/exhaustion guards, non-converging source fails within budget')


def verify_resume_and_downtime():
    with tempfile.TemporaryDirectory(prefix='todo-capture-resume-') as tmp:
        runs, root, config, run = fresh(tmp, 'resume')
        resp = window([chat('fixture-chat', [msg('m1', '2026-11-01 09:00:00')])])
        review.capture(runs, run, resp)
        # Resume re-captures the same fixed window from scratch; no cursor to lose.
        resumed = review.start(runs, config, root, '2026-11-01T15:00:00+08:00')
        assert resumed['run'] == run and resumed['end'] == '2026-11-01T14:00:00+08:00'
        done = feed(runs, run, resp)
        assert done['phase'] == 'review' and done['messages'] == 1
        # Every run scans only the recent window, regardless of an old watermark.
        inbox.merge(root, {'tasks': [], 'sync': {'state': 'ok', 'mode': 'incremental', 'scope': '合成',
                    'scannedThrough': '2026-11-01T14:00:00+08:00', 'lastFullScan': '2026-11-01T09:00:00+08:00'}})
        recent = review.start(runs.parent / 'other', {**config, 'dataDirectory': str(root)}, root, '2026-11-18T09:00:00+08:00')
        assert recent['mode'] == 'incremental'
        assert recent['start'] == '2026-11-17T09:00:00+08:00', recent['start']
    print('PASS: cursorless resume re-captures fixed window, every run scans only the recent day')


def verify_recent_window():
    """Every run scans only the recent scanWindowDays; configurable, clamped by earliestDate, re-anchored on resume."""
    with tempfile.TemporaryDirectory(prefix='todo-window-') as tmp:
        project = pathlib.Path(tmp); root = project / 'data'; runs = project / 'work/runs'
        config = {'timeZone': 'Asia/Taipei', 'profile': 'fixture:person', 'earliestDate': '2026-10-01',
                  'dataDirectory': str(root), 'selfOpenDingTalkId': 'fixture-self'}
        r1 = review.start(runs, config, root, '2026-12-03T10:07:25+08:00')
        st1 = review.load_run(runs, r1['run'])[1]
        assert st1['start'] == '2026-12-02T10:07:25+08:00' and st1['end'] == '2026-12-03T10:07:25+08:00'
        assert st1['mode'] == 'incremental'
        # Configurable window, clamped by earliestDate.
        wide = review.start(runs.parent / 'other', {**config, 'scanWindowDays': 30}, project / 'data2', '2026-10-20T09:00:00+08:00')
        assert wide['start'] == '2026-10-01T00:00:00+08:00', wide['start']
        # A zero-progress fetch run anchored to an old window is re-anchored to the recent day on resume.
        st1['start'] = '2026-11-16T13:49:28+08:00'; st1['end'] = '2026-12-03T10:07:25+08:00'
        review.save(runs / r1['run'] / 'review.json', st1)
        r2 = review.start(runs, config, root, '2026-12-03T10:07:25+08:00')
        assert r2['run'] == r1['run']
        st2 = review.load_run(runs, r1['run'])[1]
        assert st2['start'] == '2026-12-02T10:07:25+08:00', st2['start']
    print('PASS: recent 1-day window, configurable + earliest clamp, resume re-anchors')


if __name__ == '__main__':
    verify_happy_and_boundary()
    verify_guards()
    verify_resume_and_downtime()
    verify_recent_window()
