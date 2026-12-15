"""Research reading edition. Render a deliberately small Markdown subset offline."""
from html import escape
import re

CSS = """
*{box-sizing:border-box}
:root{color:#152a34;background:#f9f8f3;font:17px/1.85 -apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo',sans-serif;word-break:keep-all;overflow-wrap:anywhere}
body{margin:auto;max-width:810px;padding:0 clamp(18px,5vw,54px) 10vh}
header{border-top:5px solid #066456;border-bottom:1px solid #cad3ce;display:flex;justify-content:space-between;align-items:center;padding:18px 0;font-size:.84rem;color:#006557;letter-spacing:.05em}
header b{font:700 1.42rem Georgia}
h1,h2,h3{line-height:1.38;letter-spacing:-.035em}
h1{font:700 clamp(1.7rem,4vw,2.36rem)/1.38 Georgia,'AppleMyungjo',serif;margin:1.25em 0 .55em}
h2{margin:2.6em 0 .9em;padding-top:1.1em;border-top:2px solid #28413f;font-size:1.24rem;color:#005c51}
h3{font-size:clamp(1.18rem,3vw,1.48rem);margin:2em 0 .65em;scroll-margin-top:18px}
h2+h3{margin-top:1em}p{margin:.72em 0}
a{color:#005e58;text-underline-offset:4px;text-decoration-thickness:1px}
.meta{color:#51616a;font-size:.85rem;line-height:1.65;word-break:normal}
.q{background:#e4f1e9;padding:16px 20px;border-left:3px solid #197360}
.q b{display:block;color:#135e52;font-size:.8rem;margin-bottom:4px}
nav{display:flex;flex-wrap:wrap;gap:6px 17px;font-size:.84rem;margin:20px 0}
footer{margin-top:60px;border-top:1px solid #a6bab3;padding:16px 0;font-size:.8rem;color:#526562}
@media(max-width:640px){:root{font-size:16px}header{font-size:.72rem}nav{gap:5px 12px}}
@media print{nav{display:none}h2,h3{break-after:avoid}.q{break-inside:avoid}}
"""

def inline(s):
    return re.sub(r'\[([^\]]+)\]\((https://[^\s)]+)\)',r'<a href="\2">\1</a>',escape(s))

def page(title, label, body):
    return f'''<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} | paper-radar</title><style>{CSS}</style>
<body id="top"><header><b>paper-radar</b><span>{escape(label)}</span></header>
<main>{body}</main><footer>논문 읽기 노트　 <a href="#top">처음으로</a></footer></body></html>'''

def build(md, period):
    _, meta, body = md.split('---\n',2)
    if 'period: '+period not in meta.splitlines():
        raise ValueError('주차 확인 필요')
    lines = [s.strip() for s in body.splitlines() if s.strip()]
    if not lines[0].startswith('# '):
        raise ValueError('제목 누락')
    title = lines[0][2:]
    sections = ['논문 다섯 편','함께 읽기','후속 연구 설계','더 읽을 논문','바이오 연구와 AWS']
    if [s[3:] for s in lines if s.startswith('## ')] != sections:
        raise ValueError('섹션 순서 확인 필요')
    parts, titles, questions = [], [], []
    section = 0
    for s in lines:
        if s.startswith('# '):
            parts.append('<h1>'+inline(title)+'</h1>')
        elif s.startswith('## '):
            section += 1
            if section == 1:
                parts.append('<nav>'+''.join(f'<a href="#s{i}">{t}</a>' for i,t in enumerate(sections,1))+'</nav>')
            parts.append(f'<h2 id="s{section}">'+inline(s[3:])+'</h2>')
        elif s.startswith('### '):
            titles.append(s[4:])
            parts.append(f'<h3 id="p{len(titles)}">'+inline(s[4:])+'</h3>')
        elif s.startswith('#### '):
            parts.append('<h3>'+inline(s[5:])+'</h3>')
        elif s.startswith('> '):
            parts.append('<p class="meta">'+inline(s[2:])+'</p>')
        elif s.startswith('**연구 질문** '):
            questions.append(s.split(' ',2)[2])
            parts.append('<p class="q"><b>연구 질문</b>'+inline(questions[-1])+'</p>')
        else:
            parts.append('<p>'+inline(s)+'</p>')
    cards=body.split('## 바이오 연구와 AWS')[0].split('### ')[1:]
    if len(cards)!=7 or len(questions)!=5:
        raise ValueError('핵심 5편과 더 읽을 2편 확인 필요')
    for i,card in enumerate(cards):
        if card.count('**연구 질문** ')!=int(i<5) or not re.search(r'\]\(https://',card):
            raise ValueError('출처 또는 연구 질문 확인 필요')
    url='https://kakyungkim.github.io/paper-radar/'+period+'.html'
    push='\n'.join(['paper-radar '+period,title,'']+titles[:5]+['',url,''])
    deep='\n'.join(['paper-radar '+period,'다음 연구를 위한 질문','']+questions+['',url+'#s3',''])
    return page(title,period,'\n'.join(parts)),push,deep
