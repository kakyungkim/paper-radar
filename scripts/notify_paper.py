"""Send one Paper Radar notice only after its HTML and index are public."""
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SITE = 'https://kakyungkim.github.io/paper-radar/'
START = dt.date(2026, 12, 15)
KST = dt.timezone(dt.timedelta(hours=9))
INTRO = """📚 Paper Radar를 다시 시작합니다

논문을 읽다 보면 결과만큼 궁금한 게 있습니다. 연구진은 왜 이 방법을 택했을까? 다른 데이터에서도 같은 결과가 나올까? 여기서 어떤 연구를 더 해 볼 수 있을까?

앞으로는 이런 질문을 중심으로 논문을 소개합니다. 연구진이 무엇을 비교했고 어디까지 확인했는지 살펴본 뒤, 후속 연구로 이어질 질문을 덧붙입니다.

바이오인포매틱스, 임상 AI, 신약개발에 더해 Nextflow와 AWS를 활용한 연구 데이터 관리와 분석도 다룹니다.

11월 둘째 주부터 12월 둘째 주까지 미처 소개하지 못한 다섯 호를 새로 정리했습니다. 오늘부터 하루에 한 호씩 소개하고 12월 20일부터는 매주 일요일에 찾아뵙겠습니다.
"""

def telegram(method, **params):
    token=os.environ['TELEGRAM_BOT_TOKEN']
    params['chat_id']=os.environ['TELEGRAM_CHAT_ID']
    try:
        with urllib.request.urlopen('https://api.telegram.org/bot'+token+'/'+method,
                urllib.parse.urlencode(params).encode(),timeout=25) as res:
            data=json.load(res)
        if data['ok']:
            return data['result']
    except Exception:
        pass
    raise SystemExit('Telegram '+method+' failed. Check channel before retrying.')

def fetch(path):
    with urllib.request.urlopen(SITE+path,timeout=25) as resp:
        return resp.read().decode()

def announcement(week, page):
    def read(pattern):
        result=re.search(pattern,page)
        if not result:
            raise ValueError('Missing paper metadata')
        return html.unescape(re.sub('<[^>]+>','',result[1])).strip()
    if f'<span>{week}</span>' not in page:
        raise ValueError('Wrong edition')
    title=read(r'<h1>(.*?)</h1>')
    q=read(r'<p class="q"><b>연구 질문</b>(.*?)</p>')
    cloud=read(r'<h2 id="s5">바이오 연구와 AWS</h2>\s*<h3>(.*?)</h3>')
    issue=f"{week[:4]}년 {int(week[-2:])}주차"
    intro=INTRO if week=='2026-W46' else '📚 Paper Radar'
    return f'{intro}\n{issue} | {title}\n\n{q}\n\n이번 주 바이오 클라우드 주제는 ‘{cloud}’입니다.\n\n{SITE}{week}.html'

def main(now=None):
    now=now or dt.datetime.now(KST)
    week=os.getenv('WEEK','')
    scheduled=not week
    if scheduled:
        # A delayed run before the next 10:17 KST release belongs to yesterday.
        day=((now-dt.timedelta(hours=10, minutes=17)).date()-START).days
        if not 1<=day<=4:
            return
        week=f'2026-W{46+day}'
    if not re.fullmatch(r'20\d\d-W\d\d',week):
        raise SystemExit('Invalid week')
    release=dt.date.fromisocalendar(int(week[:4]),int(week[-2:]),7)
    if '2026-W46'<=week<='2026-W50':
        release=START+dt.timedelta(days=int(week[-2:])-46)
    if now.date()<release or week<'2026-W46':
        raise SystemExit('Outside publication window')
    tag='paper-notice-'+week
    if subprocess.check_output(['git','ls-remote','--tags','origin','refs/tags/'+tag]):
        print('Notice already reserved:',week)
        return
    path=week+'.html'
    try:
        page=fetch(path) if path in fetch('') else None
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        page=None
    if page is None:
        if scheduled and now.date()==release and now.hour<22:
            print('Waiting for public archive and article:', week)
            return
        raise SystemExit('Not live in archive yet: '+week)
    text=announcement(week,page)
    if len(text)>3900:
        raise SystemExit('Message too long')
    chat=telegram('getChat')
    title=chat.get('title','')
    print('Destination:',title,chat.get('username',''),chat['type'],flush=True)
    if chat['type']!='channel' or not re.search('paper|페이퍼|논문',title+' '+chat.get('username',''),re.I):
        raise SystemExit('Check Paper Radar channel name before sending')
    if os.getenv('CHECK_ONLY')=='true':
        return
    # Reserve before sending. Never repeat a request after an uncertain response.
    subprocess.run(['git','push','origin','HEAD:refs/tags/'+tag],check=True)
    msg=telegram('sendMessage',text=text,disable_web_page_preview='true')
    print('Sent',week,'msg_id',msg['message_id'],flush=True)

if __name__=='__main__':
    main()
