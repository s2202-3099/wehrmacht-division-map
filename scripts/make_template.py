"""日本陸軍版のテンプレート（rikugun-shidan-map/template/template.html）からドイツ軍版のテンプレートを作る。
置き換えはすべてここに書き、どれか一つでも当たらなければ止まる。"""
import re, sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/s2202-3099/rikugun-shidan-map/template/template.html'
t = open(SRC, encoding='utf-8').read()
T0Y, T0M = 1935, 3


def ti(ym):
    y, m = map(int, ym.split('-'))
    return (y - T0Y) * 12 + (m - T0M)


def rep(old, new, count=1, regex=False):
    global t
    if regex:
        n = len(re.findall(old, t, flags=re.S))
        if n < 1 or (count and n != count):
            raise SystemExit(f'regex {old!r}: {n} hits')
        t = re.sub(old, lambda m: new, t, flags=re.S)
    else:
        n = t.count(old)
        if n < 1 or (count and n != count):
            raise SystemExit(f'{old[:80]!r}: {n} hits')
        t = t.replace(old, new)


# ---------------- HTML
rep('<title>日本陸軍 師団所在図 1931–1945</title>', '<title>ドイツ軍 師団所在図 1935–1945</title>')
rep('<span class="pre">日本陸軍 </span>師団所在図<small>1931–1945</small>', '<span class="pre">ドイツ軍 </span>師団所在図<small>1935–1945</small>')
rep('日本の支配地域（占領地・勢力下を含む）', 'ドイツの支配地域（占領地を含む）・同盟国')
rep('最大進出線・絶対国防圏', '最大進出線（1942年秋）')
rep(r'<div class="shape" id="qlegend">.*?</div>', '<div class="shape" id="qlegend" style="display:none"><ul id="qList"></ul></div>', regex=True)
rep(r'<div class="shape"><span class="sw rail"></span>.*?</div>', '', regex=True)
rep(r'<div class="shape">● 歩兵・近衛.*?</div>',
    '<div class="shape">● 歩兵 ▲ 山岳・猟兵 ◆ 装甲 ⬢ 装甲擲弾兵・自動車化<br>⬟ 騎兵 ■ 武装SS ▼ 空軍（降下猟兵・空軍野戦）<br>○ 保安・予備・訓練・要塞など<br>⚑ 軍集団・軍・軍団（四角い旗は軍集団、燕尾の旗は軍・軍団）<br>✸ 作戦・戦闘（期間中に表示）　数字は同地点の部隊数</div>', regex=True)
rep('高さが時間（下が1931年、上が1945年）', '高さが時間（下が1935年、上が1945年）')
rep('軍・方面軍の名前をタップすると、その隷下の部隊だけを地図と立体に表示します。', '軍集団・軍・軍団の名前の横の「地図で見る」で、その隷下の部隊だけを地図と立体に表示します。')
rep('<button data-m="regs" aria-pressed="false">連隊・支援部隊</button>', '')
rep('placeholder="師団名・通称号・地名で検索（例：玉、レイテ、満洲）"', 'placeholder="師団名・原名・地名で検索（例：装甲、Stalingrad、SS）"')
rep('max="167"', 'max="122"')
rep('<label><input type="checkbox" data-l="rail"> 主要鉄道</label>', '')
rep('<label><input type="checkbox" data-l="loss"> 海上輸送で大損害を受けた移動（赤い破線）</label>', '')
rep('<label><input type="checkbox" data-l="qual"> 編制区分の濃淡</label>', '')
rep('<label><input type="checkbox" data-l="chart"> 左上の師団数の図</label>', '')
ABOUT = open(ROOT + '/template/about.html', encoding='utf-8').read()
rep(r'<div id="about" role="dialog" aria-label="このページについて"><div class="box">.*?<button id="aboutClose">閉じる</button>',
    '<div id="about" role="dialog" aria-label="このページについて"><div class="box">\n' + ABOUT + '\n  <button id="aboutClose">閉じる</button>', regex=True)

# ---------------- JS: 基本定数
rep('const T0Y=1931,T0M=9,TMAX=167;', "const T0Y=1935,T0M=3,TMAX=122;const ROOTHQ='総統大本営';")
GROUPS = ['ドイツ本国', 'ポーランド', '西方', '北欧', 'バルト・北部ロシア', '中部ロシア・白ロシア', 'ウクライナ・南部ロシア', 'ドナウ諸国', 'バルカン', 'イタリア', '北アフリカ']
SHORT = ['本国', 'ポーランド', '西方（仏・ベネルクス）', '北欧', 'バルト・北部ロシア', '中部ロシア', '南部ロシア・ウクライナ', 'ドナウ諸国', 'バルカン', 'イタリア', '北アフリカ']
NAMES = ['ドイツ本国（1937年の国境・オーストリア・チェコ）', 'ポーランド（総督府・併合地）', '西方（フランス・ベネルクス）', '北欧（ノルウェー・デンマーク・フィンランド）', 'バルト三国・北部ロシア',
         '中部ロシア・白ロシア', 'ウクライナ・南部ロシア・コーカサス', 'ドナウ諸国（ハンガリー・ルーマニア・スロヴァキア・ブルガリア）', 'バルカン（ユーゴスラヴィア・ギリシア）', 'イタリア', '北アフリカ']
g = 'const GROUPS=[\n' + ',\n'.join(f" {{name:'{n}',short:'{s}',regs:['{r}']}}" for n, s, r in zip(NAMES, SHORT, GROUPS)) + '\n];'
rep(r'const GROUPS=\[\n.*?\n\];', g, regex=True)
rep("const GCOL=['#338ced','#e76624','#00a888','#d28e05','#e24d8b','#0aac23','#9887ef','#eb6263'];",
    "const GCOL=['#9aa7b1','#d28e05','#338ced','#00a8a8','#9887ef','#e24d8b','#e76624','#0aac23','#c0a25a','#eb6263','#c98a4a'];")
rep(r"const TYPES=\[\n.*?\n\];", """const TYPES=[
 {k:'inf',label:'歩兵',types:['inf']},
 {k:'mtn',label:'山岳・猟兵',types:['mtn']},
 {k:'pz',label:'装甲',types:['pz']},
 {k:'pzg',label:'装甲擲弾兵',types:['pzg']},
 {k:'cav',label:'騎兵',types:['cav']},
 {k:'ss',label:'武装SS',types:['ss']},
 {k:'lw',label:'空軍',types:['lw']},
 {k:'sec',label:'保安・予備・訓練',types:['sec']},
 {k:'hq',label:'軍集団・軍・軍団',types:['hq']},
];""", regex=True)
rep(r"const TLABEL=\{.*?\};", "const TLABEL={inf:'歩兵師団',mtn:'山岳・猟兵師団',pz:'装甲師団',pzg:'装甲擲弾兵・自動車化師団',cav:'騎兵師団',ss:'武装SS師団',lw:'空軍の地上師団',sec:'保安・予備・訓練・要塞師団など',hq:'司令部'};\nconst SEALT={inf:'歩',mtn:'山',pz:'装',pzg:'擲',cav:'騎',ss:'SS',lw:'空',sec:'保'};const sealOf=d=>d.t==='hq'?({hg:'軍集',army:'軍',corps:'団'}[d.k]):SEALT[d.t]||'師';", regex=True)
rep("const HQK={gen:'総軍',harmy:'方面軍',army:'軍',air:'航空軍'};const HQR={gen:0,harmy:1,army:2,air:2};",
    "const HQK={hg:'軍集団',army:'軍',corps:'軍団'};const HQR={hg:0,army:1,corps:2};")
EV = [('1935-03', '再軍備宣言'), ('1936-03', 'ラインラント進駐'), ('1938-03', 'オーストリア併合'), ('1938-10', 'ズデーテン進駐'), ('1939-03', 'チェコ併合'),
      ('1939-09', 'ポーランド侵攻・開戦'), ('1940-04', 'ノルウェー・デンマーク侵攻'), ('1940-05', '西方戦役'), ('1941-04', 'ユーゴスラヴィア・ギリシア侵攻'),
      ('1941-06', '独ソ戦開戦'), ('1941-10', 'モスクワ攻勢（タイフーン作戦）'), ('1941-12', 'ソ連軍の冬季反攻'), ('1942-06', 'ブラウ作戦'), ('1942-11', 'スターリングラード包囲・トーチ作戦'),
      ('1943-02', 'スターリングラードの降伏'), ('1943-05', 'チュニジアの降伏'), ('1943-07', 'クルスクの戦い・シチリア上陸'), ('1943-09', 'イタリア降伏'),
      ('1944-01', 'レニングラード包囲解除'), ('1944-06', 'ノルマンディー上陸・バグラチオン作戦'), ('1944-08', 'ルーマニア離反・パリ解放'), ('1944-12', 'アルデンヌ攻勢'),
      ('1945-01', 'ヴィスワ＝オーデル攻勢'), ('1945-04', 'ベルリンの戦い'), ('1945-05', '降伏')]
rep(r"const EVENTS=\[\n.*?\n\];", 'const EVENTS=[\n ' + ','.join(f"[{ti(a)},'{b}']" for a, b in EV) + '\n];', regex=True)
rep("'大本営'", 'ROOTHQ', count=0)
rep("function eraStr(t){const [y,m]=ym(t);return '昭和'+kanjiNum(y-1925)+'年'+kanjiNum(m===10?10:m).replace(/^一十/,'十')+'月'}",
    "function eraStr(t){const [y,m]=ym(t);return y+'年'+m+'月'}")
rep("stAd.textContent=`${y}年${m}月 ・ 表示中 ${n} 個`;", "stAd.textContent=`表示中 ${n} 個`;")
rep("const S={army:null,sphere:true,qual:true,rail:false,ev:true,loss:true,chart:true,", "const S={army:null,sphere:true,qual:false,rail:false,ev:true,loss:false,chart:false,")
rep(r"const PRESET=\{.*?\};", "const PRESET={clean:{sphere:false,ev:false,rail:false,loss:false,qual:false,chart:false},std:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:false},all:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:false}};", regex=True)
rep("for(let y=1932;y<=1945;y++){const t=(y-1931)*12+1-9+0;", "for(let y=T0Y+1;y<=1945;y++){const t=(y-T0Y)*12+1-T0M;")
rep("for(let y=1932;y<=1945;y++){const t=(y-1931)*12+1-9;", "for(let y=T0Y+1;y<=1945;y++){const t=(y-T0Y)*12+1-T0M;", count=2)
rep("const KX=Math.cos(28*Math.PI/180);", "const KX=Math.cos(50*Math.PI/180);")
rep("function fitInitial(){ // fit lon 96..158, lat -11..53\n  const x0=96*KX,x1=158*KX,y0=-53,y1=11;",
    "function fitInitial(){ // fit lon -6..44, lat 35..67\n  const x0=-6*KX,x1=44*KX,y0=-67,y1=-35;")
rep(r"const LABELS=\[\[.*?\]\];", "const LABELS=[['フランス',46.8,2.4],['ドイツ',51.3,10.2],['ポーランド',52,19.4],['イタリア',42.8,12.6],['ノルウェー',61.5,9],['スウェーデン',62.5,15.5],['フィンランド',63.5,27],['ソ連',56.5,41],['ウクライナ',49.3,31.5],['ルーマニア',45.8,25],['ハンガリー',47.1,19.4],['ユーゴスラヴィア',44.3,18.8],['ギリシア',39.6,22],['ブルガリア',42.7,25.3],['イギリス',53,-1.6],['スペイン',40,-3.8],['トルコ',39.2,33],['リビア',29.5,17],['エジプト',27.5,29.5],['チュニジア',34.5,9.4],['バルト三国',56.8,24.5],['白ロシア',53.6,28]];", regex=True)
rep("for(let lon=70;lon<=180;lon+=10)", "for(let lon=-30;lon<=80;lon+=10)")
rep("for(let lat=-20;lat<=60;lat+=10)", "for(let lat=20;lat<=80;lat+=10)")
rep("c.strokeStyle='#2d3a46';c.setLineDash([4,6]);c.beginPath();const ey=proj(0,0)[1];c.moveTo(0,ey);c.lineTo(W,ey);c.stroke();c.setLineDash([]);", "")
rep("'1931年9月以前'", "'1935年3月以前'", count=0)
rep("'1931年9月時点'", "'1935年3月時点'", count=0)
rep(">=168", ">TMAX", count=0)
rep(">167", ">TMAX", count=0)
rep(":168)", ":TMAX+1)", count=0)
rep("fy<1931", "fy<1935")
rep("[1931,9]", "[1935,3]", count=0)
rep("（1931〜45年）", "（1935〜45年）")
rep("'（日本領）'", "'（ドイツ本国）'")
rep("(y-1931)*12+m-9", "(y-T0Y)*12+m-T0M")
# 印の形
rep(r"function shapePath\(c,type,x,y,r\)\{c\.beginPath\(\);.*?else c\.arc\(x,y,r,0,Math\.PI\*2\);\}", """function shapePath(c,type,x,y,r){c.beginPath();
 if(type==='sec'){c.arc(x,y,r*0.8,0,Math.PI*2);return}
 if(type==='cav'){const q=r*1.12;for(let i=0;i<5;i++){const a=-Math.PI/2+i*2*Math.PI/5;c.lineTo(x+Math.cos(a)*q,y+Math.sin(a)*q)}c.closePath();return}
 if(type==='pzg'){const q=r*1.08;for(let i=0;i<6;i++){const a=Math.PI/6+i*Math.PI/3;c.lineTo(x+Math.cos(a)*q,y+Math.sin(a)*q)}c.closePath();return}
 if(type==='pz'){c.moveTo(x,y-r*1.25);c.lineTo(x+r*1.25,y);c.lineTo(x,y+r*1.25);c.lineTo(x-r*1.25,y);c.closePath();}
 else if(type==='mtn'){c.moveTo(x,y-r*1.3);c.lineTo(x+r*1.2,y+r*.9);c.lineTo(x-r*1.2,y+r*.9);c.closePath();}
 else if(type==='lw'){c.moveTo(x,y+r*1.3);c.lineTo(x+r*1.2,y-r*.9);c.lineTo(x-r*1.2,y-r*.9);c.closePath();}
 else if(type==='ss'){c.rect(x-r*.92,y-r*.92,1.84*r,1.84*r);}
 else c.arc(x,y,r,0,Math.PI*2);}""", regex=True)
rep("if(cl.ty==='det'&&n===1)", "if(cl.ty==='sec'&&n===1)")
rep("(cl.ty==='air'?2:0.5)", "(cl.ty==='mtn'?2:cl.ty==='lw'?-1.5:0.5)")
# 詳細
rep("sealHTML(sSeal,d.c);sName.textContent=d.n;sSub.textContent=tlabel(d)+(d.c&&d.c!=='―'?`・通称号「${d.c}」`:'');",
    "sealHTML(sSeal,sealOf(d));sName.textContent=d.n;sSub.textContent=tlabel(d)+(d.c?`・${d.c}`:'');")
rep("const c=(d.c||'').replace(/（.*$/,'');", "const c=sealOf(d);", count=0)
rep("${d.t==='hq'?(d.an==='関東軍'?'歴代司令官・総司令官':d.k==='gen'?'歴代総司令官':'歴代司令官'):d.t==='brig'?'旅団長':d.t==='arm'?'歴代の長':'師団長'}",
    "${d.t==='hq'?'歴代司令官':'歴代師団長'}")
rep("<dt>終戦時所在</dt>", "<dt>最終所在</dt>")
rep("<dt>最終上級部隊</dt><dd>${d.a}</dd>", "<dt>原名</dt><dd>${d.c}</dd>\n   <dt>最終上級部隊</dt><dd>${d.a}</dd>")
rep("'全滅・組織的戦闘終了'", "'壊滅'") if "'全滅・組織的戦闘終了'" in t else None
rep("全滅・組織的戦闘終了", "壊滅", count=0)
rep("'復員・廃止'", "'解隊'", count=0)
rep("d.ek==='annihilated'?'全滅'", "d.ek==='annihilated'?'壊滅'")
rep(r"\$\{d\.w\?`<a class=\"ext\" href=\"https://ja\.wikipedia\.org/wiki/.*?`:''\}`;",
    "${d.w?`<a class=\"ext\" href=\"https://www.lexikon-der-wehrmacht.de${d.w}\" target=\"_blank\" rel=\"noopener\">Lexikon der Wehrmachtの該当ページ（隷属表の出典）を開く</a>`:''}`;", regex=True)
rep("'作戦名・地名・部隊名で検索（例：レイテ、第11軍、湘桂）'", "'作戦名・地名・部隊名で検索（例：バルバロッサ、第6軍、Kursk）'")
rep(":'師団名・通称号・地名で検索（例：玉、レイテ、満洲）';", ":'師団名・原名・地名で検索（例：装甲、Stalingrad、SS）';")
rep(r"const orgOpen=new Set\(\[.*?\]\);", "const orgOpen=new Set([ROOTHQ,'陸軍総司令部（OKH）','国防軍最高司令部（OKW）']);", regex=True)
rep('<span class="flt" data-ihq="1">陸軍中央の人事</span>', '')
rep("const KSH={事変:'変',事件:'件',作戦:'作',会戦:'会',戦闘:'戦',進駐:'進',治安戦:'治',空襲:'空'};",
    "const KSH={作戦:'作',会戦:'会',戦闘:'戦',攻勢:'攻',進駐:'進',上陸:'上',包囲戦:'囲',降伏:'降',事件:'件'};")
# 立体
rep("const LON0=125,LAT0=22;const SC=1.0;const HT=92;", "const LON0=18,LAT0=51;const SC=1.45;const HT=92;")
rep("const inB=p=>p[0]>=88*KX&&p[0]<=166*KX&&p[1]>=-58&&p[1]<=15;", "const inB=p=>p[0]>=-12*KX&&p[0]<=50*KX&&p[1]>=-72&&p[1]<=-29;")
rep("function landLines(y,op){const pos=[];for(const r of land){for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length];if(!inB(a)||!inB(b))continue;pos.push(a[0]-LON0*KX,y,a[1]+LAT0, b[0]-LON0*KX,y,b[1]+LAT0)}}",
    "function landLines(y,op){const pos=[];for(const r of land){for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length];if(!inB(a)||!inB(b))continue;pos.push((a[0]-LON0*KX)*SC,y,(a[1]+LAT0)*SC, (b[0]-LON0*KX)*SC,y,(b[1]+LAT0)*SC)}}")
rep("const xs=[X(88),X(166)],zs=[Z(-15),Z(58)];", "const xs=[X(-12),X(50)],zs=[Z(29),Z(72)];")
rep(r"\[\['満洲',46,126\],\['華北',37,114\],\['華中',30,114\].*?\]\]\.forEach", "[['フランス',46.8,2.4],['ドイツ',51.3,10.2],['ポーランド',52,19.4],['イタリア',42.8,12.6],['ノルウェー',61.5,9],['ソ連',56.5,41],['ウクライナ',49.3,31.5],['バルカン',43.5,20.5],['北アフリカ',30.5,18]].forEach", regex=True)
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok', len(t))
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("const B=d.t==='det'?P1:", "const B=d.t==='sec'?P1:")
rep(r"if\(!/\^\(満洲事変\|.*?\)/\.test\(ev\.n\)\)continue;", "if(!ev.lab)continue;", regex=True)
rep("tx:X(124),ty:HT*0.45,tz:Z(24)", "tx:X(20),ty:HT*0.45,tz:Z(50)")
rep("if(V.s>=17||top===0&&V.s>=9){", "if(V.s>=42||top===0&&V.s>=18||top===1&&V.s>=30){")
rep("function landP(){if(V.s>=10&&window.LAND10)", "function landP(){if(V.s>=36&&window.LAND10)")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok2')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("d.num=parseInt(d.id.replace(/\\D/g,''))||0;", "d.num=(()=>{const m=(d.c||'').match(/^\\(?(\\d+)/);return m?+m[1]+(d.t==='hq'?5000:0):9000+i})();")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok3')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("new Array(8).fill(0)", "new Array(GROUPS.length).fill(0)", count=0)
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok4')
