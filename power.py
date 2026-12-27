"""ECUST dashboard. Standard library only."""
import json
import os
import re
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def fetch(req):
    with build_opener(NoRedirect).open(req, timeout=25) as r:
        return r.read(1500000).decode("utf-8", "replace")

def collect():
    url = os.environ["URL"].strip()
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname != "yktyd.ecust.edu.cn" or p.username:
        raise ValueError
    page = fetch(Request(url, headers={"User-Agent":"Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 Mobile MicroMessenger/8.0"}))
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*度", page)
    if not m:
        raise ValueError
    return float(m[1])

def push(title, body):
    try:
        data = json.dumps(dict(token=os.environ["PUSH_PLUS_TOKEN"].strip(), title=title,
                               content=body, template="txt", channel="wechat")).encode()
        result = json.loads(fetch(Request("https://www.pushplus.plus/send", data,
                                         {"Content-Type":"application/json"})))
        return str(result.get("code")) == "200"
    except Exception:
        return False

def diff(rows):
    return [(b["time"],round(a["kWh"]-b["kWh"],3)) for a,b in zip(rows,rows[1:])
            if (date.fromisoformat(b["time"])-date.fromisoformat(a["time"])).days == 1]

def estimate(rows):
    end = date.fromisoformat(rows[-1]["time"])
    vals = [v for d,v in diff(rows) if (end-date.fromisoformat(d)).days<7 and v>=0]
    avg = sum(vals)/len(vals) if vals else None
    days = max(0,rows[-1]["kWh"])/avg if len(vals)>=3 and avg else None
    return avg,days

def chart(rows):
    r = rows[-14:]
    values = [x["kWh"] for x in r]
    lo, hi = min(values), max(values)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="520" viewBox="0 0 960 520">',
           '<title>近期剩余电量与相邻日净耗电，单位为度</title>',
           '<rect width="960" height="520" rx="22" fill="#102941"/>',
           '<g font-family="sans-serif" fill="#e0f2ff">']
    def label(x, y, value, size=16, anchor="middle", color="#e0f2ff"):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{value}</text>')

    label(32, 42, "剩余电量（度）", 23, "start")
    label(928, 42, f"最新 {values[-1]:.1f}", 21, "end", "#55e7c0")
    label(32, 302, "相邻日净耗电（度）", 23, "start")
    delta = dict(diff(rows[-15:]))
    peak = max((v for v in delta.values() if v >= 0), default=None)
    label(928, 302, f"峰值 {peak:.1f}" if peak is not None else "等待连续读数", 20, "end", "#89bbff")
    for y in (96, 166, 236, 356, 406, 456):
        out.append(f'<path d="M30 {y}H930" stroke="#39526a"/>')
    points = []
    for i, row in enumerate(r):
        x = 480 if len(r) == 1 else round(60 + i * 840 / (len(r) - 1), 2)
        y = round(96 + 140 * (hi - values[i]) / (hi - lo), 2) if hi > lo else 166
        day = row["time"]
        if i and day in delta:
            px, py = points[-1]
            out.append(f'<path d="M{px} {py}L{x} {y}" stroke="#55e7c0" stroke-width="3"/>')
        points.append((x, y))
        usage = delta.get(day)
        if usage is not None and usage >= 0:
            h = round(100 * usage / (peak or 1), 2)
            out.append(f'<rect x="{x-15}" y="{456-h}" width="30" height="{h}" fill="#89bbff" rx="5"/>')
            label(x, 446-h, f"{usage:.1f}", 16)
        else:
            label(x, 446, "—")
        label(x, 490, day[5:], 15, color="#b5cbe0")
    for (x, y), value in zip(points, values):
        out.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#55e7c0"/>')
        out.append(f'<rect x="{x-30}" y="{y-34}" width="60" height="24" rx="5" fill="#102941"/>')
        label(x, y-16, f"{value:.1f}", 15, color="#94ffe2")
    Path("power.svg").write_text("".join(out)+"</g></svg>", encoding="utf8")

def dashboard(rows,state,status):
    path=Path("README.md")
    day=rows[-1]["time"]
    avg,days=estimate(rows)
    remaining="等待至少 3 个有效日差值"
    if days is not None:
        remaining=f"约 {days:.1f} 天"
        if days<3650:
            remaining+=f"（约至 {date.fromisoformat(day)+timedelta(days=days)}）"
    md=f"""## 剩余电量 · {rows[-1]['kWh']:.1f} 度

**{status}**　｜　{state['updated']} 北京时间

预计可用 **{remaining}**

![近期电量和用电变化](power.svg?v={state['updated'].replace(' ', '-').replace(':','')})

| 周期 | 已记录净耗电 | 日均 |
|---|---:|---:|
"""
    pairs=diff(rows)
    for name,n in [("近 7 天",7),("近 30 天",30),("本月",int(day[-2:]))]:
        vals=[v for d,v in pairs if (date.fromisoformat(day)-date.fromisoformat(d)).days<n and v>=0]
        md+=f"| {name} | {sum(vals):.1f} 度 | {sum(vals)/len(vals):.1f} 度 |\n" if vals else f"| {name} | — | — |\n"
    md+="\n按每天最后一次读数计算，跳过缺日和余额上升的区间。预测仅供参考。\n\n<details>\n<summary>展开每日读数与充值记录</summary>\n\n\n日期 | 剩余（度）\n---|---:\n"
    md+="".join(f"{r['time']} | {r['kWh']:.1f}\n" for r in rows[-14:][::-1])
    md+="\n### 疑似充值（净增量）\n\n"
    md+="".join(f"- {t}　+{v:.1f} 度\n" for t,v in state.get("charges",[])[-10:][::-1]) or "暂无记录\n"
    guide = path.read_text(encoding="utf8").split("<!-- dashboard -->")[0].rstrip()
    md = guide + "\n\n<!-- dashboard -->\n\n" + md
    md += "\n</details>\n\n---\n\n[图解部署](DEPLOY.md) · 基于 [lxl66566 的原项目](https://github.com/lxl66566/ecust-electricity-statistics) 改编。\n"
    chart(rows)
    path.write_text(md,encoding="utf8")

def run(now):
    token=bool(os.getenv("PUSH_PLUS_TOKEN","").strip())
    if os.getenv("TEST_WECHAT")=="true":
        return token and push("电量提醒测试","微信已连接。本次测试没有读取宿舍信息。")
    history=Path("data.js")
    rows=json.loads(history.read_text(encoding="utf8").strip().removeprefix("data=").rstrip(";")) if history.exists() else []
    file=Path("power-state.json")
    state=json.loads(file.read_text()) if file.exists() else {}
    repo = os.getenv("GITHUB_REPOSITORY")
    if repo and state.get("repository") != repo:
        rows, state = [], {"repository": repo}
        history.write_text("data=[]\n")
        Path("power.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
        readme = Path("README.md")
        readme.write_text(readme.read_text(encoding="utf8").split("<!-- dashboard -->")[0].rstrip()+"\n", encoding="utf8")
    today=str(now.date())
    stamp=now.strftime("%Y-%m-%d %H:%M")
    pending=state.setdefault("pending",{})
    try:
        value=collect()
    except Exception:
        value=None
    ok=value is not None
    if not ok:
        count=state["failures"]=state.get("failures",0)+1
        if count>=2 and not state.get("reported"):
            pending["failure"]="连续采集失败，请检查学校查询链接及服务状态。"
        print("::error::Query failed. Check the URL secret or school service.")
    else:
        state.update(failures=0,reported=False,updated=stamp)
        pending.pop("failure",None)
        if rows:
            inc=round(value-rows[-1]["kWh"],3)
            if inc>=5:
                state.setdefault("charges",[]).append([stamp,inc])
                pending["charge"]=f"疑似充值，净增加 {inc:.1f} 度。"
            if rows[-1]["time"]==today:
                rows.pop()
        rows.append({"time":today,"kWh":value})
        history.write_text("data="+json.dumps(rows,indent=2)+"\n")
        avg,days=estimate(rows)
        state.pop("last",None)
        pending.pop("low",None)
        status="电量偏低" if value < 50 else "电量充足"
        if value < 50:
            pending["low"]=f"{status}，剩余 {value:.1f} 度。"
            if days is not None:
                pending["low"]+=f"近七天有效日均 {avg:.1f} 度，预计可用 {days:.1f} 天。"
    state["wechat"]="已配置" if token else "未配置"
    events={k:v for k,v in pending.items() if ok or k=="failure"}
    if token and events:
        if push("宿舍电量提醒","\n".join(events.values())):
            if "failure" in events:
                state["reported"]=True
            for k in events:
                pending.pop(k)
        else:
            state["wechat"]="推送失败"
            print("::error::PushPlus did not accept the message.")
            ok=False
    if value is not None:
        dashboard(rows,state,status)
    elif rows and state.get("updated"):
        dashboard(rows,state,"采集失败，显示上次读数")
    file.write_text(json.dumps(state,indent=2))
    return ok

if __name__=="__main__":
    raise SystemExit(0 if run(datetime.now(timezone(timedelta(hours=8)))) else 1)
