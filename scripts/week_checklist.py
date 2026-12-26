"""Check a weekly Markdown log and optionally render a standalone check-in page."""
import argparse
import datetime as dt
from html import escape
from itertools import groupby
import json
import re
from pathlib import Path

from plan_layout import TABLE, expand, review_path, table

HEADER = '完成 动作 类型 组次 计划kg 次数或时长 目标RPE 休息 实做kg 实做次数或时长 实际RPE'.split()
WORK = {'工作', '选做', '顶组', '回退'}
DAYS = '一二三四五六日'


def parse(path, review=None):
    start = dt.date.fromisoformat(path.name[:10])
    if start.weekday():
        raise ValueError('文件名日期必须为周一')
    lines = path.read_text(encoding='utf-8').splitlines()
    compact = TABLE in lines
    if compact:
        source = review_path(path)
        if review is None and source.is_file():
            review = source.read_text(encoding='utf-8')
        lines = expand(lines, review, start)
    days, budgets, groups = [], {}, {}
    active = False
    day = part = None
    for index, line in enumerate(lines):
        cells = [v.strip() for v in line.strip('|').split('|')]
        if line.startswith('## '):
            active = False
            match = re.match(r'## 周([一二三四五六日]) (\d\d-\d\d)｜(.+)', line)
            if not match:
                day = None
                continue
            num = len(days)
            date = start + dt.timedelta(days=num)
            if num >= 7 or match[1] != DAYS[num] or match[2] != date.strftime('%m-%d'):
                raise ValueError(f'第 {index+1} 行日期或星期错误')
            day = dict(title=line[3:], date=date.isoformat(), notes=[], rows=[], counts=[0, 0])
            days.append(day)
            part = None
        elif line.startswith('### '):
            part, active = line[4:], False
        elif line.startswith('|') and day is None:
            if len(cells) == 4 and re.fullmatch(r'\d\d-\d\d', cells[0]):
                if cells[0] in budgets:
                    raise ValueError(f'第 {index+1} 行日期重复')
                budgets[cells[0]] = list(map(int, cells[2:]))
        elif day and line.startswith('|'):
            if [v.replace(' ', '') for v in cells] == HEADER:
                if not part:
                    raise ValueError('每段训练需要时段标题')
                active = True
                continue
            if active and len(cells) == len(HEADER) and all(re.fullmatch(':?-{3,}:?', c) for c in cells):
                continue
            if not active or len(cells) != len(HEADER) or not all(cells[:8]) or "__" in cells[:8]:
                raise ValueError(f'第 {index+1} 行缺列、处方或表头')
            mark, name, kind, group = cells[:4]
            if mark not in ('[ ]', '[x]', '[-]') or kind not in WORK | {'热身','准备','恢复','控制'}:
                raise ValueError(f'第 {index+1} 行打卡标记或类型错误')
            if not re.fullmatch(r'[1-9]\d*/[1-9]\d*',group) or re.search(r'\d\s*[×xX]\s*\d',cells[5]):
                raise ValueError(f'第 {index+1} 行需逐组拆分')
            i, total = map(int, group.split('/'))
            key = (day['date'], part, name, kind)
            groups.setdefault(key, []).append((i,total))
            day['counts'][0] += kind in WORK and not (compact and cells[4] == '计划外')
            day['counts'][1] += kind == '控制'
            day['rows'].append([index,part,cells])
        elif day and line.strip():
            day['notes'].append(re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',line))
    if len(days) != 7:
        raise ValueError('必须有周一到周日七天')
    if list(budgets) != [d['date'][5:] for d in days]:
        raise ValueError('周历必须按日期顺序列出同一周的七天')
    for k, seq in groups.items():
        if seq != [(i+1,len(seq)) for i in range(len(seq))]:
            raise ValueError(f'{k} 存在漏组或重复编号')
    for d in days:
        if not d['rows'] or d['counts'] != budgets.get(d['date'][5:]):
            raise ValueError(f"{d['title']} 缺打卡行或组数与周历不符 {d['counts']}")
    return dict(lines=lines, days=days, name=path.stem, compact=compact)


def static_page(data):
    title = escape(data['lines'][0].removeprefix('# '))
    output = [f'''<!doctype html><html lang="zh"><meta charset="utf-8"><title>{title}</title>
<style>body{{max-width:960px;margin:auto;padding:16px;font:15px/1.5 system-ui;color:#163535}}
table{{width:100%;border-collapse:collapse}}th,td{{border:1px solid #ccd9d8;padding:6px;text-align:left}}
th{{background:#eef6f5}}h3{{color:#11645d}}h2,h3{{break-after:avoid}}tr{{break-inside:avoid}}</style>
<h1>{title}</h1>''']
    for line in data['lines'][1:]:
        if line.startswith('## 周'):
            break
        if line.startswith('- '):
            output.append(f'<p>{escape(line[2:])}</p>')
    for day in data['days']:
        output.append(f"<h2>{escape(day['title'])}</h2>")
        output.append(f"<p>抗阻上限 {day['counts'][0]} 组 · 控制 {day['counts'][1]} 组</p>")
        output.extend(f'<p>{escape(note)}</p>' for note in day['notes'])
        for part, rows in groupby(day['rows'], key=lambda row: row[1]):
            output.append(f'<h3>{escape(part)}</h3>')
            output.extend(table(row[2] for row in rows))
    return '\n'.join(output + ['</html>'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('week', type=Path)
    parser.add_argument('--html', action='store_true')
    args = parser.parse_args()
    # The mobile page for an official week must pass the same review as the CLI.
    weeks = Path(__file__).resolve().parents[1] / "plan" / "weeks"
    if args.html and args.week.resolve().is_relative_to(weeks):
        from validate_training_plan import check
        errors, warnings, pending, _, _ = check(args.week)
        if errors or pending:
            parser.error(" / ".join(errors + [key + " " + warnings[key] for key in pending]))
    data = parse(args.week)
    print('OK', [d['counts'] for d in data['days']], sum(len(d['rows']) for d in data['days']))
    if args.html:
        out = Path(__file__).resolve().parents[1] / 'report' / '_generated' / (args.week.stem+'.html')
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
        out.write_text(PAGE.replace('PAYLOAD',payload),encoding='utf-8')
        print(out)
        if data['compact']:
            static = out.with_name(args.week.stem + '_full.html')
            static.write_text(static_page(parse(args.week, review='')), encoding='utf-8')
            print(static)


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
const data=PAYLOAD, el=q=>document.querySelector(q), key='training:'+data.name;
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
  const c=r[2], oldKey=JSON.stringify([d.date,r[1],...c.slice(1,8)]);
  // The total can grow when a review adds extra sets. Keep earlier check-ins.
  r[3]=JSON.stringify([d.date,r[1],c[1],c[2],c[3].split('/')[0],...c.slice(4,8)]);
  state[r[3]]??=state[oldKey]??[c[0],...c.slice(8)];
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
  add(card,'p',c[2]+' · '+(c[4]==='—'?'':c[4]+(/^\d+(\.\d+)?$/.test(c[4])?' kg':'')+' × ')+c[5]+' · RPE '+c[6]+' · 休 '+c[7]);
  let fields=add(card,'div');fields.className='fields';
  ['实做 kg','次数/时长','实际 RPE'].forEach((title,i)=>{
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
   lines.push('',title,'','| 状态 | 动作 | 类型 | 组次 | 实做 kg | 次数 / 时长 | RPE |','|---|---|---|---|---|---|---|');
  }
  let kind=(c[4]==='计划外'?'加练':'')+c[2];
  lines.push('| '+[mark,c[1],kind,c[3],...record].join(' | ')+' |');
 }

 let link=document.createElement('a');link.href=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/markdown;charset=utf-8'}));
 link.download=data.name+'_log.md';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
};
show(data.days[0]);
</script></html>'''

if __name__ == '__main__':
    main()
