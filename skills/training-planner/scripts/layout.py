from collections import defaultdict
from html import escape
from itertools import groupby
import re

TABLE = '<table>'
TITLE = '<tr><th>动作</th><th>组次</th><th>负荷</th><th>次数 / 时长</th><th>用力</th><th>休息</th></tr>'
LOG = '## 逐组记录'
def table(rows):
    """Render adjacent sets with a single movement heading."""
    lines = [TABLE, TITLE]
    for name, group in groupby(rows, key=lambda c: c[1]):
        sets = list(group)
        for i, c in enumerate(sets):
            heading = '' if i else f'<th rowspan="{len(sets)}">{escape(name)}</th>'
            values = [c[2] + ' ' + c[3], *c[4:8]]
            lines.append('<tr>' + heading + ''.join(f'<td>{escape(v)}</td>' for v in values) + '</tr>')
    return lines + ['</table>']


def records(review):
    actual, extras = {}, defaultdict(list)
    sections = re.split('^' + re.escape(LOG) + r'[ \t]*$', review or '', flags=re.M)
    if len(sections) == 1:
        return actual, extras
    if len(sections) > 2:
        raise ValueError('复盘中有多个逐组记录区，请先按时段和组号合并')
    section = sections[1].split('\n## ', 1)[0]
    context = None
    for line in section.splitlines():
        match = re.fullmatch(r'### (\d{4}-\d\d-\d\d)｜(.+)', line)
        if match:
            context = match.groups()
        if not line.startswith('|') or line.startswith(('| 状态', '|---')):
            continue
        fields = [v.strip() for v in line.strip('|').split('|')]
        if not context or len(fields) != 7 or fields[0] not in ('[x]', '[-]', '[ ]'):
            raise ValueError('复盘记录格式错误 ' + line)
        mark, name, kind, number, *values = fields
        if not re.fullmatch(r'[1-9]\d*/[1-9]\d*', number):
            raise ValueError('复盘组次格式错误 ' + number)
        if mark == '[ ]' and not any(values):
            raise ValueError('未确认且无实做数据的组应省略')
        if kind.startswith('加练'):
            extras[(*context, name, kind[2:])].append([mark, name, kind[2:], number, '计划外', '—', '—', '—', *values])
        else:
            key = (*context, name, kind, number.split('/')[0])
            if key in actual:
                raise ValueError(f'复盘组次重复 {key}')
            actual[key] = (mark, values)
    return actual, extras


PAGE = r'''<!doctype html><html lang="zh"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>每周训练打卡</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:660px;background:#f2f5f4;color:#142f30;font:16px/1.55 system-ui;padding:0 12px 64px}
header{position:sticky;top:0;background:#f2f5f4;padding:14px 0 8px;z-index:1}
h1{font-size:19px;margin:0}h2{font-size:19px}h3{font-size:15px;color:#11645d;margin:22px 0 6px}
nav,.top,.fields,.line{display:flex;gap:5px;align-items:center}.top,.line{justify-content:space-between}
button{border:0;border-radius:8px;padding:9px;background:#dce8e4;color:#164c46;font-size:14px;cursor:pointer}
nav button{flex:1;padding:9px 0}nav{margin:10px 0}button.on{background:#095c54;color:white}
article{padding:11px 12px;margin:5px 0;background:white;border-radius:10px;border-left:4px solid transparent}
article.done{border-color:#0c997b;background:#e6f7ef}article.skip{border-color:#aa8760;background:#f7f1e7}
input{font:inherit;min-width:0;width:100%;padding:6px;border:1px solid #c9d8d6;border-radius:6px}
input[type=checkbox]{width:24px;height:24px;accent-color:#087863;vertical-align:middle;margin:0 8px 0 0}
label{cursor:pointer;font-weight:600}p,small{font-size:14px;color:#415e5d}p{margin:6px 0}
progress{width:100%;accent-color:#087863;height:7px}#message{font-size:12px}summary{cursor:pointer}
</style>
<header><div class="top"><h1 id="title"></h1><button id="save">导出复盘记录</button></div><nav></nav>
<div id="status"></div><progress></progress><div id="message"></div></header>
<details><summary>使用说明与周目标</summary><div id="intro"></div></details><main></main>
<script>
const data=PAYLOAD, el=q=>document.querySelector(q), key='training:'+data.namespace+':'+data.name;
const add=(parent,tag,txt='')=>{let e=document.createElement(tag);e.textContent=txt;parent.append(e);return e};
el('#title').textContent=data.lines[0].slice(2);
for(let l of data.lines.slice(1).filter(l=>l&&!l.startsWith('|')&&!l.startsWith('#')&&!data.days.some(d=>d.notes.includes(l)))){
 if(data.lines.indexOf(l)<data.lines.indexOf('## '+data.days[0].title)||data.lines.indexOf(l)>data.days[6].rows.at(-1)[0])add(el('#intro'),'p',l.replace(/\[([^\]]+)\]\([^)]+\)/g,'$1'));
}
let state={},day;
try{state=JSON.parse(localStorage.getItem(key)||'{}')}catch{}
function update(write){
 let a=day.rows.map(r=>state[r[3]][0]), done=a.filter(x=>x==='[x]').length;
 el('#status').textContent='完成 '+done+' / '+a.length+' 项 · 跳过 '+a.filter(x=>x==='[-]').length+' 项';
 el('progress').max=a.length;el('progress').value=done;
 try{if(write)localStorage.setItem(key,JSON.stringify(state));el('#message').textContent='仅保存在当前浏览器，换设备前请导出。'}
 catch{el('#message').textContent='浏览器未能保存，请在关闭前导出。'}
}
for(let d of data.days){
 let b=add(el('nav'),'button',d.title.slice(0,2));b.onclick=()=>show(d);
 for(let r of d.rows){
  const c=r[2];
  // The total can grow when a review adds extra sets. Keep earlier check-ins.
  r[3]=JSON.stringify([d.date,r[1],c[1],c[2],c[3].split('/')[0],...c.slice(4,8)]);
  if(c[0]!=='[ ]')state[r[3]]=[c[0],...c.slice(8)];
  else state[r[3]]??=[c[0],...c.slice(8)];
 }
}
function show(d){
 day=d;let m=el('main');m.replaceChildren();add(m,'h2',d.title);
 document.querySelectorAll('nav button').forEach((b,i)=>b.classList.toggle('on',data.days[i]===d));
 d.notes.forEach(l=>add(m,'p',l));let prev='';
 for(let [idx,part,c,id] of d.rows){
  if(part!==prev)add(m,'h3',prev=part);
  let a=state[id],card=add(m,'article'),line=add(card,'div');line.className='line';
  let label=add(line,'label'),tick=add(label,'input');tick.type='checkbox';label.append(c[1]+' '+c[3]);
  let skip=add(line,'button');
  function paint(){tick.checked=a[0]==='[x]';card.className=tick.checked?'done':a[0]==='[-]'?'skip':'';skip.textContent=card.className==='skip'?'撤销跳过':'跳过'}
  tick.onchange=()=>{a[0]=tick.checked?'[x]':'[ ]';paint();update(true)};
  skip.onclick=()=>{a[0]=a[0]==='[-]'?'[ ]':'[-]';paint();update(true)};paint();
  add(card,'p',c[2]+' · '+(c[4]==='—'?'':c[4]+' × ')+c[5]+' · 用力 '+c[6]+' · 休 '+c[7]);
  let fields=add(card,'div');fields.className='fields';
  ['实际负荷','次数/时长','实际 RPE'].forEach((title,i)=>{
   let x=add(fields,'input');x.placeholder=title;x.setAttribute('aria-label',title);x.value=a[i+1];
   x.oninput=()=>{a[i+1]=x.value.replace(/\|/g,'／');update(true)};
  });
 }
 update(false);window.scrollTo(0,0)
}
el('#save').onclick=()=>{
 let lines=['## 逐组记录'], section='';
 for(let d of data.days)for(let [idx,part,c,id] of d.rows){
  let [mark,...record]=state[id];
  if(mark==='[ ]'&&!record.some(Boolean))continue;
  let title='### '+d.date+'｜'+part;
  if(section!==title){
   section=title;
   lines.push('',title,'','| 状态 | 动作 | 类型 | 组次 | 实际负荷 | 次数 / 时长 | RPE |','|---|---|---|---|---|---|---|');
  }
  let kind=(c[4]==='计划外'?'加练':'')+c[2];
  lines.push('| '+[mark,c[1],kind,c[3],...record].join(' | ')+' |');
 }

 let link=document.createElement('a');link.href=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/markdown;charset=utf-8'}));
 link.download=data.name+'_log.md';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
};
show(data.days[0]);
</script></html>'''
