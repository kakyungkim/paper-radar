import datetime as dt
from pathlib import Path
import sys
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import collect_candidates as cc

START, END = dt.date(2026,12,7), dt.date(2026,12,13)

def feed(offset=0, total=2, aid='2612.12345'):
    return f"""<feed xmlns="http://www.w3.org/2005/Atom">
    <totalResults>{total}</totalResults><startIndex>{offset}</startIndex>
    <entry><id>https://arxiv.org/abs/{aid}v2</id><title>test</title>
    <published>2026-12-07T00:00:00Z</published><summary>clinical</summary></entry></feed>"""

def test_pages(monkeypatch):
    queries=[]
    def fetch(url,*args):
        q=parse_qs(urlsplit(url).query)
        queries.append(q)
        idx=int(q['start'][0])
        return feed(idx,2,'2612.1234'+str(idx))
    monkeypatch.setattr(cc,'fetch',fetch)
    monkeypatch.setattr(cc.time,'sleep',lambda n:None)
    assert len(cc.collect_arxiv(START,END,None))==2
    assert [q['start'][0] for q in queries]==['0','1']
    assert 'submittedDate:[202612070000 TO 202612132359]' in queries[0]['search_query'][0]

@pytest.mark.parametrize('response',['<html/>',feed(0,0),feed(0,2,'https://arxiv.org/api/errors#bad')])
def test_false_success(monkeypatch,response):
    monkeypatch.setattr(cc,'fetch',lambda *a:response)
    with pytest.raises(RuntimeError,match='offset=0'):
        cc.collect_arxiv(START,END,None)

def test_duplicated_page(monkeypatch):
    responses=iter([feed(),feed(1)])
    monkeypatch.setattr(cc,'fetch',lambda *a:next(responses))
    monkeypatch.setattr(cc.time,'sleep',lambda n:None)
    with pytest.raises(RuntimeError,match='offset=1: duplicate'):
        cc.collect_arxiv(START,END,None)

def test_error_and_retries(monkeypatch):
    responses=iter([b'busy\n429',b'broken\n503',b'xml\n200',b'bad\n400'])
    sleeps=[]
    monkeypatch.setattr(cc.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout=next(responses),returncode=0))
    monkeypatch.setattr(cc.time,'sleep',sleeps.append)
    assert cc.http_get('https://export.arxiv.org/api/query')=='xml'
    assert sleeps==[30,10]
    with pytest.raises(RuntimeError,match='HTTP 400'):
        cc.http_get('https://export.arxiv.org/api/query')

def test_partial_existing(monkeypatch,tmp_path):
    monkeypatch.setattr(cc,'RAW_DIR',str(tmp_path))
    monkeypatch.setattr(sys,'argv',['collect','2026-W50','--end','2026-12-13'])
    monkeypatch.setattr(cc,'collect_arxiv',lambda *a: (_ for _ in ()).throw(RuntimeError('HTTP 503')))
    monkeypatch.setattr(cc,'collect_europepmc',lambda *a,**k:[])
    monkeypatch.setattr(cc,'collect_rxiv',lambda *a:[])
    existing=tmp_path/'candidates-2026-W50.json'
    existing.write_text('original')
    assert cc.main()==3
    assert existing.read_text()=='original'
    existing.unlink()
    assert cc.main()==3
    assert 'HTTP 503' in existing.with_suffix('.md').read_text()
