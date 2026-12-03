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
rep(r'<div class="shape"><span class="sw rail"></span>.*?</div>', '<div class="shape"><span class="sw rail"></span>主要鉄道　<span class="sw abn"></span>帝国アウトバーン　<span class="sw road"></span>主要道路<br>（どれも概略。かすれた点線はドイツ側の勢力圏の外の区間）</div>', regex=True)
rep(r'<div class="shape">● 歩兵・近衛.*?</div>',
    '<div class="shape">● 歩兵 ▲ 山岳・猟兵 ◆ 装甲 ⬢ 装甲擲弾兵・自動車化<br>⬟ 騎兵 ■ 武装SS ▼ 空軍（降下猟兵・空軍野戦）<br>○ 保安・予備・訓練・要塞など　▬ 旅団（装甲・突撃砲など。経過は概略）<br>⚑ 軍集団・軍・軍団（四角い旗は軍集団、燕尾の旗は軍・軍団）<br>✸ 作戦・戦闘（期間中に表示）　数字は同地点の部隊数</div>', regex=True)
rep('高さが時間（下が1931年、上が1945年）', '高さが時間（下が1935年、上が1945年）')
rep('軍・方面軍の名前をタップすると、その隷下の部隊だけを地図と立体に表示します。', '軍集団・軍・軍団の名前の横の「地図で見る」で、その隷下の部隊だけを地図と立体に表示します。')
rep('<button data-m="regs" aria-pressed="false">連隊・支援部隊</button>', '')
rep('placeholder="師団名・通称号・地名で検索（例：玉、レイテ、満洲）"', 'placeholder="師団名・原名・地名で検索（例：装甲、Stalingrad、SS）"')
rep('max="167"', 'max="122"')
rep('<label><input type="checkbox" data-l="rail"> 主要鉄道</label>', '<label><input type="checkbox" data-l="rail"> 主要鉄道・道路</label>')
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
 {k:'brig',label:'旅団',types:['brig']},
 {k:'hq',label:'軍集団・軍・軍団',types:['hq']},
];""", regex=True)
rep(r"const TLABEL=\{.*?\};", "const TLABEL={inf:'歩兵師団',mtn:'山岳・猟兵師団',pz:'装甲師団',pzg:'装甲擲弾兵・自動車化師団',cav:'騎兵師団',ss:'武装SS師団',lw:'空軍の地上師団',sec:'保安・予備・訓練・要塞師団など',brig:'旅団（装甲・突撃砲など）',hq:'司令部'};\nconst SEALT={inf:'歩',mtn:'山',pz:'装',pzg:'擲',cav:'騎',ss:'SS',lw:'空',sec:'保',brig:'旅'};const sealOf=d=>d.t==='hq'?({hg:'軍集',army:'軍',corps:'団'}[d.k]):SEALT[d.t]||'師';", regex=True)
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
 if(type==='brig'){c.rect(x-r*1.15,y-r*.55,2.3*r,1.1*r);return}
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

t = open(ROOT + '/template/template.html', encoding='utf-8').read()
# 開戦前（1937年）の国境線
rep('<span class="sw perim"></span>最大進出線（1942年秋）</div>',
    '<span class="sw perim"></span>最大進出線（1942年秋）<br><span class="sw" style="background:none;border:0;border-top:1.5px dashed rgba(222,206,170,.85);height:0;vertical-align:middle"></span>1937年の国境（開戦前）</div>')
rep("const landP50=toPath(land);",
    "const landP50=toPath(land);const bordP=(()=>{const P=new Path2D();if(window.BORDERS)for(const r of window.BORDERS.split('|')){r.split(' ').forEach((p,i)=>{const [a,b]=p.split(',');const x=+a*KX,y=-(+b);i?P.lineTo(x,y):P.moveTo(x,y)})}return P})();"
    "function drawBorders(c){c.save();c.setTransform(DPR*V.s,0,0,DPR*V.s,DPR*V.x,DPR*V.y);c.strokeStyle='rgba(222,206,170,.6)';c.lineWidth=1.2/V.s;c.setLineDash([5/V.s,3/V.s]);c.stroke(bordP);c.restore()}")
rep("if(S.sphere)drawSphere(c);", "if(S.sphere)drawSphere(c);drawBorders(c);")
rep("scene.add(landLines(0,0.9));",
    "scene.add(landLines(0,0.9));function borderLines(y,op){const pos=[];if(window.BORDERS)for(const r of window.BORDERS.split('|')){const q=r.split(' ').map(p=>{const [a,b]=p.split(',');return [+a*KX,-(+b)]});for(let i=0;i+1<q.length;i++){const a=q[i],b=q[i+1];if(!inB(a)||!inB(b))continue;pos.push((a[0]-LON0*KX)*SC,y,(a[1]+LAT0)*SC,(b[0]-LON0*KX)*SC,y,(b[1]+LAT0)*SC)}}"
    "const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));return new THREE.LineSegments(g,new THREE.LineBasicMaterial({color:0xd8c49a,transparent:true,opacity:op}))}scene.add(borderLines(0.02,0.55));")
rep("const planeLand=landLines(0,0.25);planeLand.material.color.set(0xc9a45c);scene.add(planeLand);",
    "const planeLand=landLines(0,0.25);planeLand.material.color.set(0xc9a45c);planeLand.add(borderLines(0.01,0.3));scene.add(planeLand);")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok5')

t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("const status=d.ek==='annihilated'?`${fmt(d.e-1)}ごろ 壊滅`:", "const status=d.ek==='annihilated'?`${fmt(d.e-1)}ごろ 壊滅`:d.ek==='surr'?'1945年4〜5月 降伏':")
rep("<span>${d.ek==='annihilated'?'壊滅':", "<span>${d.ek==='annihilated'?'壊滅':d.ek==='surr'?'降伏':")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok6')

t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("d.tr.map(s=>s[1]+PL[s[1]][2]).join('')", "d.tr.map(s=>s[1]+PL[s[1]][2]+(PL[s[1]][3]||'')).join('')")
rep("hay=e.n+e.x+e.p+PL[e.p][2]", "hay=e.n+e.x+e.p+(PL[e.p][3]||'')+PL[e.p][2]")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok7')

# 地図上の都市名（拡大に応じて増やす）
CITIES = [
    # 1: 首都・大都市
    ('ベルリン', 52.52, 13.40, 1), ('パリ', 48.86, 2.35, 1), ('ロンドン', 51.51, -0.13, 1), ('モスクワ', 55.76, 37.62, 1), ('レニングラード', 59.94, 30.31, 1), ('ワルシャワ', 52.23, 21.01, 1),
    ('ローマ', 41.90, 12.50, 1), ('ウィーン', 48.21, 16.37, 1), ('プラハ', 50.08, 14.44, 1), ('ブダペスト', 47.50, 19.04, 1), ('ブカレスト', 44.43, 26.10, 1), ('ベオグラード', 44.79, 20.45, 1),
    ('アテネ', 37.98, 23.73, 1), ('オスロ', 59.91, 10.75, 1), ('コペンハーゲン', 55.68, 12.57, 1), ('ストックホルム', 59.33, 18.07, 1), ('ヘルシンキ', 60.17, 24.94, 1), ('キエフ', 50.45, 30.52, 1),
    ('ミンスク', 53.90, 27.56, 1), ('リガ', 56.95, 24.11, 1), ('ブリュッセル', 50.85, 4.35, 1), ('アムステルダム', 52.37, 4.90, 1), ('スターリングラード', 48.71, 44.51, 1), ('ハリコフ', 49.99, 36.23, 1),
    ('ソフィア', 42.70, 23.32, 1), ('ベルン', 46.95, 7.45, 1), ('マドリード', 40.42, -3.70, 1), ('アンカラ', 39.93, 32.86, 1), ('カイロ', 30.04, 31.24, 1), ('トリポリ', 32.89, 13.19, 1),
    ('チュニス', 36.81, 10.18, 1), ('ケーニヒスベルク', 54.71, 20.51, 1), ('スモレンスク', 54.78, 32.05, 1), ('ザグレブ', 45.81, 15.98, 1), ('ブラチスラヴァ', 48.15, 17.11, 1), ('タリン', 59.44, 24.75, 1),
    ('カウナス', 54.90, 23.89, 1), ('ロストフ', 47.24, 39.71, 1), ('セヴァストポリ', 44.62, 33.52, 1), ('オデッサ', 46.48, 30.73, 1), ('ミュンヘン', 48.14, 11.58, 1), ('ハンブルク', 53.55, 9.99, 1),
    # 2: 主な都市
    ('ブレスラウ', 51.11, 17.03, 2), ('ダンツィヒ', 54.35, 18.65, 2), ('シュテッティン', 53.43, 14.55, 2), ('ケルン', 50.94, 6.96, 2), ('フランクフルト', 50.11, 8.68, 2), ('ドレスデン', 51.05, 13.74, 2),
    ('ライプツィヒ', 51.34, 12.37, 2), ('ニュルンベルク', 49.45, 11.08, 2), ('シュトゥットガルト', 48.78, 9.18, 2), ('ハノーファー', 52.37, 9.73, 2), ('ブレーメン', 53.08, 8.80, 2), ('リヴォフ', 49.84, 24.03, 2),
    ('クラクフ', 50.06, 19.94, 2), ('リヨン', 45.76, 4.84, 2), ('マルセイユ', 43.30, 5.37, 2), ('ボルドー', 44.84, -0.58, 2), ('ブレスト', 48.39, -4.49, 2), ('シェルブール', 49.64, -1.62, 2),
    ('カーン', 49.18, -0.37, 2), ('ミラノ', 45.46, 9.19, 2), ('ナポリ', 40.85, 14.27, 2), ('フィレンツェ', 43.77, 11.26, 2), ('ボローニャ', 44.49, 11.34, 2), ('トリエステ', 45.65, 13.78, 2),
    ('サラエヴォ', 43.86, 18.41, 2), ('テッサロニキ', 40.64, 22.94, 2), ('ヴォロネジ', 51.67, 39.18, 2), ('クルスク', 51.73, 36.19, 2), ('オリョール', 52.97, 36.07, 2), ('ブリャンスク', 53.24, 34.36, 2),
    ('ヴィテプスク', 55.19, 30.20, 2), ('プスコフ', 57.82, 28.33, 2), ('ノヴゴロド', 58.52, 31.27, 2), ('ナルヴィク', 68.44, 17.43, 2), ('トロンハイム', 63.43, 10.40, 2), ('ベルゲン', 60.39, 5.32, 2),
    ('ボブルイスク', 53.14, 29.22, 2), ('モギリョフ', 53.90, 30.33, 2), ('ゴメリ', 52.44, 30.98, 2), ('ドニエプロペトロフスク', 48.46, 35.05, 2), ('ザポロジエ', 47.84, 35.14, 2), ('クラスノダール', 45.04, 38.98, 2),
    ('ムルマンスク', 68.97, 33.08, 2), ('ベンガジ', 32.12, 20.07, 2), ('トブルク', 32.08, 23.96, 2), ('エル・アラメイン', 30.83, 28.95, 2), ('アントワープ', 51.22, 4.40, 2), ('アーヘン', 50.78, 6.08, 2),
    ('ストラスブール', 48.57, 7.75, 2), ('メス', 49.12, 6.18, 2), ('デブレツェン', 47.53, 21.63, 2), ('ルブリン', 51.25, 22.57, 2), ('ヴィリニュス', 54.69, 25.28, 2), ('ヴャジマ', 55.21, 34.29, 2),
    ('ルジェフ', 56.26, 34.33, 2), ('カリーニン', 56.86, 35.90, 2), ('トゥーラ', 54.19, 37.62, 2), ('ポズナン', 52.41, 16.93, 2), ('ブルノ', 49.20, 16.61, 2), ('ザルツブルク', 47.80, 13.04, 2),
    ('グラーツ', 47.07, 15.44, 2), ('リエパーヤ', 56.51, 21.01, 2), ('ダウガフピルス', 55.87, 26.54, 2), ('ヤシ', 47.16, 27.59, 2), ('キシニョフ', 47.01, 28.86, 2), ('ドニエプル河口', 46.6, 32.5, 0),
    ('ケルチ', 45.36, 36.47, 2), ('ノヴォロシースク', 44.72, 37.77, 2), ('マイコプ', 44.61, 40.11, 2), ('グロズヌイ', 43.32, 45.69, 2), ('ジトーミル', 50.25, 28.66, 2), ('ポルタヴァ', 49.59, 34.55, 2),
    ('ルール地方', 51.45, 7.3, 2), ('ロッテルダム', 51.92, 4.48, 2), ('リール', 50.63, 3.06, 2), ('ナント', 47.22, -1.55, 2), ('トゥーロン', 43.12, 5.93, 2), ('ジェノヴァ', 44.41, 8.93, 2),
    ('ヴェネツィア', 45.44, 12.33, 2), ('ブリンディジ', 40.63, 17.94, 2), ('パレルモ', 38.12, 13.36, 2), ('カッシーノ', 41.49, 13.83, 2), ('アンツィオ', 41.45, 12.63, 2), ('スプリト', 43.51, 16.44, 2),
    # 3: 拡大時の町
    ('アルネム', 51.98, 5.91, 3), ('ナイメーヘン', 51.84, 5.86, 3), ('バストーニュ', 50.00, 5.72, 3), ('サン＝ロー', 49.12, -1.09, 3), ('ファレーズ', 48.89, -0.20, 3), ('ル・アーヴル', 49.49, 0.11, 3),
    ('カレー', 50.95, 1.86, 3), ('ダンケルク', 51.03, 2.38, 3), ('ロリアン', 47.75, -3.37, 3), ('サン＝ナゼール', 47.27, -2.21, 3), ('ラ・ロシェル', 46.16, -1.15, 3), ('レマーゲン', 50.58, 7.23, 3),
    ('キュストリン', 52.57, 14.63, 3), ('ゼーロウ', 52.53, 14.38, 3), ('ハルベ', 52.11, 13.70, 3), ('ポツダム', 52.39, 13.06, 3), ('マクデブルク', 52.13, 11.63, 3), ('トルガウ', 51.56, 13.01, 3),
    ('グローガウ', 51.66, 16.08, 3), ('オッペルン', 50.67, 17.93, 3), ('ピラウ', 54.65, 19.90, 3), ('ハイリゲンバイル', 54.43, 20.03, 3), ('メーメル', 55.71, 21.13, 3), ('ゴーテンハーフェン', 54.52, 18.53, 3),
    ('コルベルク', 54.18, 15.58, 3), ('ザモシチ', 50.72, 23.25, 3), ('ブロディ', 50.08, 25.15, 3), ('コヴェリ', 51.21, 24.71, 3), ('ロヴノ', 50.62, 26.25, 3), ('タルノポリ', 49.55, 25.59, 3),
    ('カメネツ＝ポドリスキー', 48.68, 26.58, 3), ('チェルカースィ', 49.44, 32.06, 3), ('コルスン', 49.42, 31.26, 3), ('ニコポリ', 47.57, 34.40, 3), ('クリヴォイ・ログ', 47.91, 33.39, 3), ('ニコラエフ', 46.98, 32.00, 3),
    ('ヘルソン', 46.64, 32.62, 3), ('ペレコプ', 46.17, 33.69, 3), ('タガンログ', 47.21, 38.94, 3), ('スターリノ', 48.00, 37.80, 3), ('ベルゴロド', 50.60, 36.59, 3), ('イジューム', 49.21, 37.26, 3),
    ('デミャンスク', 57.64, 32.47, 3), ('スターラヤ・ルッサ', 57.99, 31.36, 3), ('ホルム', 57.15, 31.18, 3), ('ヴェリキエ・ルーキ', 56.34, 30.54, 3), ('ネヴェリ', 56.02, 29.92, 3), ('ポロツク', 55.49, 28.79, 3),
    ('オルシャ', 54.51, 30.42, 3), ('ロガチョフ', 53.09, 30.05, 3), ('ジロビン', 52.89, 30.02, 3), ('ピンスク', 52.11, 26.10, 3), ('ブレスト＝リトフスク', 52.10, 23.69, 3), ('グロドノ', 53.68, 23.83, 3),
    ('ビャウィストク', 53.13, 23.16, 3), ('ナルヴァ', 59.38, 28.19, 3), ('ルーガ', 58.74, 29.85, 3), ('ヴォルホフ', 59.92, 32.34, 3), ('チフヴィン', 59.64, 33.51, 3), ('シュリッセリブルク', 59.94, 31.03, 3),
    ('ペツァモ', 69.55, 31.13, 3), ('キルケネス', 69.73, 30.05, 3), ('ロヴァニエミ', 66.50, 25.73, 3), ('サッラ', 66.83, 28.67, 3), ('ヴィボルグ', 60.71, 28.75, 3), ('セーケシュフェヘールヴァール', 47.19, 18.41, 3),
    ('エステルゴム', 47.79, 18.74, 3), ('ナジカニジャ', 46.45, 16.99, 3), ('ニシュ', 43.32, 21.90, 3), ('オシエク', 45.55, 18.69, 3), ('モスタル', 43.34, 17.81, 3), ('ティラナ', 41.33, 19.82, 3),
    ('リミニ', 44.06, 12.57, 3), ('ペスカーラ', 42.46, 14.21, 3), ('オルトーナ', 42.36, 14.40, 3), ('サレルノ', 40.68, 14.77, 3), ('ピサ', 43.72, 10.40, 3), ('ヴェローナ', 45.44, 10.99, 3),
    ('メッシーナ', 38.19, 15.55, 3), ('カターニア', 37.50, 15.09, 3), ('ビゼルト', 37.27, 9.87, 3), ('ガベス', 33.88, 10.10, 3), ('カセリーヌ', 35.17, 8.84, 3), ('メルサ・マトルーフ', 31.35, 27.24, 3),
    ('ガザラ', 32.15, 23.12, 3), ('エル・アゲイラ', 30.25, 19.20, 3), ('シルト', 31.21, 16.59, 3), ('デルナ', 32.76, 22.64, 3),
]
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
js = 'const CITIES=' + json.dumps([[n, la, lo, k] for n, la, lo, k in CITIES if k], ensure_ascii=False) + ';'
rep("  for(const [n,la,lo] of LABELS){const [x,y]=proj(la,lo);c.fillText(n,x,y)}",
    "  for(const [n,la,lo] of LABELS){const [x,y]=proj(la,lo);c.fillText(n,x,y)}\n"
    "  {const lim=V.s>=80?3:V.s>=40?2:V.s>=14?1:0;const boxes=[];c.font='11px '+getComputedStyle(document.body).getPropertyValue('--sans');c.textAlign='left';c.textBaseline='middle';"
    "for(const [n,la,lo,k] of CITIES){if(k>lim)continue;const [x,y]=proj(la,lo);if(x<-40||y<-20||x>W+40||y>H+20)continue;const w=c.measureText(n).width;const b=[x+4,y-7,w+2,14];"
    "if(boxes.some(q=>b[0]<q[0]+q[2]&&q[0]<b[0]+b[2]&&b[1]<q[1]+q[3]&&q[1]<b[1]+b[3]))continue;boxes.push(b);"
    "c.fillStyle='rgba(225,218,200,.55)';c.beginPath();c.arc(x,y,1.7,0,Math.PI*2);c.fill();c.lineWidth=2.5;c.strokeStyle='rgba(27,37,48,.75)';c.strokeText(n,x+4,y);c.fillStyle='rgba(214,208,192,.62)';c.fillText(n,x+4,y)}}")
rep("const KX=Math.cos(50*Math.PI/180);", "const KX=Math.cos(50*Math.PI/180);" + js)
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok8')

t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("  if(d.e!=null && t>=d.e) return null;\n", "  if(d.e!=null && t>=d.e) return null;\n  if(d.gp&&d.gp.some(g=>t>=g[0]&&t<g[1])) return null;\n")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok9')

t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("const kids=[...N.kids].sort(", "const kids=[...N.kids].filter(k=>nodes[k].cnt>0).sort(")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok10')

# 包囲・孤立
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("function activeChunks(t){", "function kzAt(d,t){if(!d.kz)return null;t=Math.floor(t);for(const z of d.kz)if(z[0]<=t&&t<z[1])return z;return null}\nfunction activeChunks(t){")
rep("cl.items.push(d);cl.ws+=qW(d);", "cl.items.push(d);cl.ws+=qW(d);if(kzAt(d,t))cl.kz=(cl.kz||0)+1;")
rep("    if(n>1){c.fillStyle='#fff';c.font='600 '+(r>10?12:11)+'px '",
    "    if(cl.kz){c.beginPath();c.arc(cl.x,cl.y,r+4.5,0,7);c.setLineDash([3.5,2.5]);c.lineWidth=2;c.strokeStyle='#ff6b5e';c.stroke();c.setLineDash([])}\n    if(n>1){c.fillStyle='#fff';c.font='600 '+(r>10?12:11)+'px '")
rep("if(S.sphere)drawSphere(c);drawBorders(c);", "if(S.sphere)drawSphere(c);drawBorders(c);if(S.sphere)drawKessel(c);")
rep("function drawSphere(c){", """function drawKessel(c){const t=Math.floor(S.t);const ks=(FR.kessel||[]).filter(k=>k.s<=t&&t<k.e);if(!ks.length)return;
  c.save();c.lineJoin='round';
  for(const k of ks){c.beginPath();for(const r of k.p){r.forEach(([lo,la],i)=>{const [x,y]=proj(la,lo);i?c.lineTo(x,y):c.moveTo(x,y)});c.closePath()}
    c.setLineDash(k.k==='k'?[5,3]:[2,3]);c.lineWidth=1.8;c.strokeStyle=k.k==='k'?'rgba(255,107,94,.95)':'rgba(255,170,120,.85)';c.stroke();c.fillStyle=k.k==='k'?'rgba(255,107,94,.12)':'rgba(255,170,120,.08)';c.fill('nonzero')}
  c.setLineDash([]);c.font='600 11px '+getComputedStyle(document.body).getPropertyValue('--sans');c.textAlign='center';c.textBaseline='bottom';
  for(const k of ks){if(V.s<14&&k.k!=='k')continue;let mx=0,my=0,n=0,top=1e9;for(const r of k.p)for(const [lo,la] of r){const [x,y]=proj(la,lo);mx+=x;my+=y;n++;if(y<top)top=y}mx/=n;
    const lab=k.n.replace(/包囲陣|包囲地/,'')+(k.k==='k'?'（包囲）':'（孤立）');c.lineWidth=3;c.strokeStyle='#1b2530';c.strokeText(lab,mx,top-3);c.fillStyle=k.k==='k'?'#ff8f84':'#ffb98a';c.fillText(lab,mx,top-3)}
  c.restore()}
function drawSphere(c){""")
rep("${k.k==='home'?'（ドイツ本国）':k.k==='ally'?'（同盟国）':'（占領地・勢力下）'}", "${k.pk==='k'?'（包囲下）':k.pk==='i'?'（孤立した島・要塞）':k.k==='home'?'（ドイツ本国）':k.k==='ally'?'（同盟国）':'（占領地・勢力下）'}")
rep("'終戦時に存続';\n", "'終戦時に存続';const kzs=(d.kz||[]).map(z=>`${z[2]}（${fmt(z[0])}${z[1]-1>z[0]?'〜'+fmt(z[1]-1):''}）`);\n")
rep("<span class=\"sw perim\"></span>最大進出線（1942年秋）<br>", "<span class=\"sw perim\"></span>最大進出線（1942年秋）<br><span class=\"sw\" style=\"background:rgba(255,107,94,.15);border:1.5px dashed #ff6b5e\"></span>包囲・孤立した地域（中の部隊は地図で赤い破線の輪、立体で赤い軌跡）<br>")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok11')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("   <dt>状態</dt><dd>${status}</dd>\n", "   <dt>状態</dt><dd>${status}</dd>${kzs.length?`<dt>包囲・孤立</dt><dd>${kzs.join('、')}</dd>`:''}\n")
rep("<dd>${st?`${st.p}（${GROUPS[st.g].short}）`:", "<dd>${st?`${st.p}（${GROUPS[st.g].short}）${kzAt(d,t)?`<span style=\"color:#ff8f84\">・${kzAt(d,t)[2]}で${kzAt(d,t)[3]==='k'?'包囲下':'孤立'}</span>`:''}`:")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok12')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("// initial: 1941年12月（URLに状態があればそれを開く）\nS.t=123;slider.value=123;", "// initial: 1942年11月＝最大版図（URLに状態があればそれを開く）\nS.t=92;slider.value=92;")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok13')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("""        pts.push([X(p[1]),Y(t0),Z(p[0]),g,t0]);pts.push([X(p[1]),Y(Math.max(t0,Math.min(t1,end))),Z(p[0]),g,Math.max(t0,Math.min(t1,end))]);});""",
    """        const te=Math.max(t0,Math.min(t1,end));const cut=[t0];for(const z of (d.kz||[])){for(const b of [z[0],z[1]])if(b>t0&&b<te)cut.push(b)}cut.push(te);cut.sort((x,y)=>x-y);
        for(let j=0;j+1<cut.length;j++){const kf=kzAt(d,cut[j])&&cut[j]<cut[j+1]?1:0;pts.push([X(p[1]),Y(cut[j]),Z(p[0]),g,cut[j],kf]);pts.push([X(p[1]),Y(cut[j+1]),Z(p[0]),g,cut[j+1],kf])}});""")
rep("""const ca=L?LC:CCf(a[4])[a[3]],cb=L?LC:CCf(a[4])[b[3]];""",
    """const kk=a[5]&&b[5]&&a[0]===b[0]&&a[2]===b[2];const ca=kk?KC:L?LC:CCf(a[4])[a[3]],cb=kk?KC:L?LC:CCf(a[4])[b[3]];""")
rep("""const L=S.loss&&k%2===1&&d.sl&&d.sl.some(z=>z[0]===(k+1)/2);""", """const L=false;""")
rep("const LC=new THREE.Color('#ff6b5e');", "const LC=new THREE.Color('#ff6b5e');const KC=new THREE.Color('#ff1f1f');")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok14')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("S.t=92;slider.value=92;\nresize();", "S.t=92;slider.value=92;\nif(matchMedia('(max-width:820px)').matches||innerHeight<640)document.getElementById('legend').open=false;\nresize();")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok15')

# 兵科別の師団数の推移
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("rikugun.layers", "heer.layers2", count=0)
rep('<label><input type="checkbox" data-l="ev"> 作戦・戦闘の印</label>', '<label><input type="checkbox" data-l="ev"> 作戦・戦闘の印</label><label><input type="checkbox" data-l="chart"> 師団数の推移</label>')
rep('aria-label="歩兵・戦車師団の数と編制区分の推移"', 'aria-label="兵科別の師団数の推移"')
rep("const QCNT=[];{for(let t=0;t<=TMAX;t++){const c=[0,0,0,0];for(const d of divs){if(d.q&&d.t!=='brig'&&stateAt(d,t))c[qTier(d,t)]++}QCNT.push(c)}}\nconst QMAX=Math.max(...QCNT.map(c=>c[0]+c[1]+c[2]+c[3]));",
    "const QTY=[{l:'歩兵',ts:['inf'],c:'#8d9aa5'},{l:'装甲・装甲擲弾兵',ts:['pz','pzg'],c:'#c9a45c'},{l:'山岳・猟兵',ts:['mtn'],c:'#00a8a8'},{l:'武装SS',ts:['ss'],c:'#e24d8b'},{l:'空軍',ts:['lw'],c:'#338ced'},{l:'保安・騎兵ほか',ts:['sec','cav'],c:'#5d6873'}];\n"
    "const QCNT=[];{for(let t=0;t<=TMAX;t++){const c=QTY.map(()=>0);for(const d of divs){if(d.t==='hq'||d.t==='brig'||!stateAt(d,t))continue;const k=QTY.findIndex(q=>q.ts.includes(d.t));if(k>=0)c[k]++}QCNT.push(c)}}\n"
    "const QMAX=Math.max(...QCNT.map(c=>c.reduce((a,b)=>a+b,0)));")
rep("  for(let k=3;k>=0;k--){c.beginPath();for(let t=0;t<=TMAX;t++){let v=0;for(let j=0;j<=k;j++)v+=QCNT[t][j];t?c.lineTo(X(t),Y(v)):c.moveTo(X(t),Y(v))}c.lineTo(X(TMAX),h);c.lineTo(0,h);c.closePath();c.fillStyle='#1b2530';c.fill();c.globalAlpha=TIER[k].a;c.fillStyle='#c9a45c';c.fill();c.globalAlpha=1}",
    "  for(let k=QTY.length-1;k>=0;k--){c.beginPath();for(let t=0;t<=TMAX;t++){let v=0;for(let j=0;j<=k;j++)v+=QCNT[t][j];t?c.lineTo(X(t),Y(v)):c.moveTo(X(t),Y(v))}c.lineTo(X(TMAX),h);c.lineTo(0,h);c.closePath();c.fillStyle=QTY[k].c;c.fill()}")
rep("  const q=QCNT[t];qleg.innerHTML=`<span style=\"grid-column:1/3\">歩兵・戦車師団 ${q[0]+q[1]+q[2]+q[3]}個</span>`+TIER.map((x,k)=>`<span><i style=\"opacity:${x.a}\"></i>${x.l} ${q[k]}</span>`).join('');document.getElementById('qline').textContent=`歩兵・戦車師団 ${q[0]+q[1]+q[2]+q[3]}個（うち野戦師団 ${q[0]}）`}",
    "  const q=QCNT[t];const tot=q.reduce((a,b)=>a+b,0);qleg.innerHTML=`<span style=\"grid-column:1/3\">師団 ${tot}個</span>`+QTY.map((x,k)=>`<span><i style=\"background:${x.c};outline:none\"></i>${x.l} ${q[k]}</span>`).join('');document.getElementById('qline').textContent=`師団 ${tot}個（装甲・装甲擲弾兵 ${q[1]}、武装SS ${q[3]}）`}")
rep("std:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:false},all:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:false}}", "std:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:true},all:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:true}}")
rep("const S={army:null,sphere:true,qual:false,rail:false,ev:true,loss:false,chart:false,", "const S={army:null,sphere:true,qual:false,rail:false,ev:true,loss:false,chart:true,")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok16')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("#qline{display:none;font-size:11px;color:var(--ink-2);margin-top:2px}", "#qline{display:block;font-size:11px;color:var(--ink-2);margin-top:2px}#qleg{display:none!important}#qwrap.open #qleg{display:grid!important}#qwrap.open #qline{display:none}#qwrap{cursor:pointer;pointer-events:auto}")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok17')
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("""  if(d.to){const p=byId[d.to];h+=`<h3>改編先</h3><div class="tags"><button class="tag" data-i="${p.i}">${p.n}（${fmt(startT(p))}〜）</button></div>`}
  if(d.from&&d.from.length)h+=`<h3>前身・基幹となった旅団</h3><div class="tags">${d.from.map(k=>`<button class="tag" data-i="${k.i}">${k.n}</button>`).join('')}</div>`;""",
"""  {let r=d,seen=new Set([d.id]);while(r.from&&r.from.length&&!seen.has(r.from[0].id)){r=r.from[0];seen.add(r.id)}const ch=[r];seen=new Set([r.id]);while(ch[ch.length-1].to&&!seen.has(ch[ch.length-1].to)){const n=byId[ch[ch.length-1].to];if(!n)break;ch.push(n);seen.add(n.id)}
   if(ch.length>1)h+=`<h3>改編の系譜</h3><ol class="lineage">${ch.map(k=>`<li${k===d?' class="cur"':''}><button class="tag" data-i="${k.i}">${k.n}</button><span class="ym">${fmt(startT(k))}〜${k.e!=null?fmt(k.e-1):'終戦'}</span></li>`).join('')}</ol>`;
   const oth=(d.from||[]).filter(k=>!ch.includes(k));if(oth.length)h+=`<h3>前身・基幹となった部隊</h3><div class="tags">${oth.map(k=>`<button class="tag" data-i="${k.i}">${k.n}</button>`).join('')}</div>`}""")
rep("#cluster ul{list-style:none;padding:0;margin:0}", "#cluster ul{list-style:none;padding:0;margin:0}\nol.lineage{list-style:none;padding:0;margin:4px 0 0}ol.lineage li{display:flex;align-items:center;gap:10px;padding:3px 0 3px 16px;position:relative}ol.lineage li::before{content:'';position:absolute;left:5px;top:0;bottom:0;border-left:1.5px solid var(--line)}ol.lineage li:first-child::before{top:50%}ol.lineage li:last-child::before{bottom:50%}ol.lineage li::after{content:'';position:absolute;left:1px;top:50%;width:9px;height:9px;margin-top:-4.5px;border-radius:50%;background:var(--ink-3)}ol.lineage li.cur::after{background:var(--brass)}ol.lineage li.cur .tag{border-color:var(--brass);color:var(--brass)}ol.lineage .ym{font-size:12px;color:var(--ink-2)}")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok18')

# 同盟国の軍
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep(" {k:'brig',label:'旅団',types:['brig']},", " {k:'brig',label:'旅団',types:['brig']},\n {k:'ally',label:'同盟国の軍',types:['ally']},")
rep("brig:'旅団（装甲・突撃砲など）',hq:'司令部'};", "brig:'旅団（装甲・突撃砲など）',ally:'同盟国の軍（参考）',hq:'司令部'};")
rep("sec:'保',brig:'旅'};", "sec:'保',brig:'旅',ally:'盟'};")
rep(" if(type==='brig'){c.rect(x-r*1.15,y-r*.55,2.3*r,1.1*r);return}", " if(type==='brig'){c.rect(x-r*1.15,y-r*.55,2.3*r,1.1*r);return}\n if(type==='ally'){c.rect(x-r*1.5,y-r,3*r,2*r);return}")
rep("const k=(d.t==='hq'?'h':'u')+", "const k=(d.t==='hq'?'h':d.t==='ally'?'x':'u')+")
rep("shapePath(c,cl.ty,cl.x,cl.y,r);if(cl.ty==='sec'&&n===1){c.lineWidth=4;c.strokeStyle='#1b2530';c.stroke();c.lineWidth=2.2;c.strokeStyle=GCOL[cl.gi];c.stroke()}",
    "shapePath(c,cl.ty,cl.x,cl.y,r);if(cl.ty==='ally'){c.fillStyle='rgba(27,37,48,.85)';c.fill();c.lineWidth=2.2;c.strokeStyle=GCOL[cl.gi];c.stroke();c.beginPath();c.moveTo(cl.x-r*1.5,cl.y-r);c.lineTo(cl.x+r*1.5,cl.y+r);c.moveTo(cl.x+r*1.5,cl.y-r);c.lineTo(cl.x-r*1.5,cl.y+r);c.lineWidth=1.2;c.stroke();"
    "if(V.s>=14){const nm=cl.items[0].n.replace(/（.*?）/,'')+(n>1?` 他${n-1}`:'');c.font='italic 11px '+getComputedStyle(document.body).getPropertyValue('--sans');c.textAlign='left';c.lineWidth=3;c.strokeStyle='#1b2530';c.strokeText(nm,cl.x+r*1.5+4,cl.y);c.fillStyle='rgba(235,230,218,.85)';c.fillText(nm,cl.x+r*1.5+4,cl.y);c.textAlign='center'}continue}"
    "if(cl.ty==='sec'&&n===1){c.lineWidth=4;c.strokeStyle='#1b2530';c.stroke();c.lineWidth=2.2;c.strokeStyle=GCOL[cl.gi];c.stroke()}")
rep("○ 保安・予備・訓練・要塞など　▬ 旅団（装甲・突撃砲など。経過は概略）<br>", "○ 保安・予備・訓練・要塞など　▬ 旅団（装甲・突撃砲など。経過は概略）<br>⊠ 同盟国の軍（ルーマニア・ハンガリー・イタリア・フィンランド・ブルガリア。参考の概略）<br>")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok19')

# 再生速度：もっと遅く。選択式にし、1か月あたりの秒数を示す
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep('<button id="speed" aria-label="再生速度">×1</button>',
    '<select id="speed" aria-label="再生速度（1か月あたりの秒数）" title="再生速度（1か月あたりの秒数。標準は0.3秒）"></select>')
rep("#speed{background:none;border:1px solid var(--line);border-radius:6px;padding:4px 8px;font-size:12px;color:var(--ink-2);flex:none}",
    "#speed{background:var(--sea);border:1px solid var(--line);border-radius:6px;padding:4px 6px;font-size:12px;color:var(--ink-2);flex:none;font-family:inherit;-webkit-appearance:none;appearance:none;text-align:center;cursor:pointer}#speed option{background:#1b2530;color:#ebe6da}")
rep("const SPEEDS=[0.25,0.5,0.75,1,2,4];speedB.onclick=()=>{S.speed=SPEEDS[(SPEEDS.indexOf(S.speed)+1)%SPEEDS.length];speedB.textContent='×'+S.speed};",
    "const SPEEDS=[0.03,0.05,0.1,0.2,0.35,0.6,1,2,4];const secPM=v=>1/(3*v);const fmtSec=v=>{const s=secPM(v);return (s>=10?Math.round(s):s>=0.95?Math.round(s*10)/10:Math.round(s*10)/10)+'秒'};"
    "speedB.innerHTML=SPEEDS.map(v=>`<option value=\"${v}\"${v===1?' title=\"標準\"':''}>${fmtSec(v)}/月</option>`).join('');"
    "try{const sv=+localStorage.getItem('heer.speed');if(SPEEDS.includes(sv))S.speed=sv}catch(e){}speedB.value=String(S.speed);"
    ""
    "speedB.onchange=()=>{S.speed=+speedB.value;try{localStorage.setItem('heer.speed',S.speed)}catch(e){}};"
    "document.addEventListener('keydown',e=>{if(e.target.tagName==='INPUT'||e.target.tagName==='SELECT')return;if(e.key==='-'||e.key==='+'||e.key==='='){const i=SPEEDS.indexOf(S.speed);const j=Math.max(0,Math.min(SPEEDS.length-1,i+(e.key==='-'?-1:1)));S.speed=SPEEDS[j];speedB.value=String(S.speed);try{localStorage.setItem('heer.speed',S.speed)}catch(_){}}});")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok20')

# ===== 日単位の時間：所在は記録の日付に到着、前線は10日ごとの線を連続に補間 =====
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
rep("Math.round(S.t)", "Math.floor(S.t)", count=0)
rep("const title=`日本陸軍 師団所在図 ", "const title=`ドイツ軍 師団所在図 ")
rep("function eraStr(t){const [y,m]=ym(t);return y+'年'+m+'月'}",
    "function eraStr(t){const [y,m]=ym(Math.floor(t));return y+'年'+m+'月'}\n"
    "function dateStr(t){const m=Math.floor(t);const [y,mo]=ym(m);const dim=new Date(y,mo,0).getDate();const day=Math.min(dim,Math.floor((t-m)*dim)+1);return y+'年'+mo+'月'+day+'日'}")
rep("  // movement interpolation in the month before next stop\n  if(i+1<tr.length){const t1=tr[i+1][0]; if(t>t1-1){const f=t-(t1-1),q=tr[i+1][1]; lat+= (PL[q][0]-lat)*f; lon+=(PL[q][1]-lon)*f;}}",
    "  // 次の所在へは、記録の日付に着くように移動する（距離に応じて数日〜3週間）\n  if(i+1<tr.length){const t1=tr[i+1][0],q=tr[i+1][1];const dk=Math.hypot(PL[q][0]-lat,(PL[q][1]-lon)*Math.cos(lat*Math.PI/180))*111;"
    "const T=tr[i+1].length>2?Math.max(0.02,t1-tr[i+1][2]):Math.min(0.75,Math.max(0.1,dk/1200),Math.max(0.02,(t1-tr[i][0])*0.9));if(t>t1-T){const f=(t-(t1-T))/T; lat+= (PL[q][0]-lat)*f; lon+=(PL[q][1]-lon)*f;}}")
rep("function frontState(t){t=Math.floor(t);let f=FR.fronts[0];for(const x of FR.fronts)if(x.t<=t)f=x;return f}",
    "function frontPhase(t){const F=FR.fronts;let i=0;for(let j=0;j<F.length;j++){if(F[j].t<=t+1e-6)i=j;else break}const f=F[i],n=F[i+1];if(!n)return {f,n:null,a:0};"
    "const w=Math.min(n.t-f.t,1/3);return {f,n,a:Math.max(0,Math.min(1,(t-(n.t-w))/w))}}\n"
    "function frontState(t){const {f,n,a}=frontPhase(t);if(!n||a<=0)return f;const l=f.l.map((L,j)=>{const k=n.id?n.id.indexOf(f.id[j]):-1;if(k<0||n.l[k].length!==L.length)return L;const M=n.l[k];return L.map((v,q)=>v+(M[q]-v)*a)});return {t:f.t,l,id:f.id,a:f.a}}")
rep("function activeChunks(t){t=Math.floor(t);return FR.chunks.filter(c=>c.s<=t&&t<c.e)}", "function activeChunks(t){return FR.chunks.filter(c=>c.s<=t+1e-6&&t+1e-6<c.e)}")
rep("function drawSphere(c){const t=S.t;const act=activeChunks(t);\n  if(off.width!==cv.width||off.height!==cv.height){off.width=cv.width;off.height=cv.height}\n  const o=octx;o.setTransform(1,0,0,1,0,0);o.clearRect(0,0,off.width,off.height);o.setTransform(DPR,0,0,DPR,0,0);\n  o.globalCompositeOperation='source-over';o.fillStyle='rgba(201,164,92,0.30)';chunkPath(o,act.filter(k=>k.k!=='ally'));o.fill('nonzero');\n  o.fillStyle='rgba(201,164,92,0.13)';chunkPath(o,act.filter(k=>k.k==='ally'));o.fill('nonzero');\n  o.globalCompositeOperation='destination-in';o.fillStyle='#000';landFill(o);o.globalCompositeOperation='source-over';\n  c.save();c.setTransform(1,0,0,1,0,0);c.drawImage(off,0,0);c.restore();",
    "const off2=document.createElement('canvas'),octx2=off2.getContext('2d');\n"
    "function terrTo(o,cvs,act){if(cvs.width!==cv.width||cvs.height!==cv.height){cvs.width=cv.width;cvs.height=cv.height}o.setTransform(1,0,0,1,0,0);o.clearRect(0,0,cvs.width,cvs.height);o.setTransform(DPR,0,0,DPR,0,0);\n"
    "  o.globalCompositeOperation='source-over';o.fillStyle='rgba(201,164,92,0.30)';chunkPath(o,act.filter(k=>k.k!=='ally'));o.fill('nonzero');\n"
    "  o.fillStyle='rgba(201,164,92,0.13)';chunkPath(o,act.filter(k=>k.k==='ally'));o.fill('nonzero');\n"
    "  o.globalCompositeOperation='destination-in';o.fillStyle='#000';landFill(o);o.globalCompositeOperation='source-over'}\n"
    "function drawSphere(c){const t=S.t;const ph=frontPhase(t);const act=activeChunks(t);terrTo(octx,off,act);\n"
    "  c.save();c.setTransform(1,0,0,1,0,0);if(ph.n&&ph.a>0){terrTo(octx2,off2,activeChunks(ph.n.t));c.globalAlpha=1-ph.a;c.drawImage(off,0,0);c.globalAlpha=ph.a;c.drawImage(off2,0,0)}else c.drawImage(off,0,0);c.restore();")
rep("slider.oninput=()=>{S.t=+slider.value;stop();render()};", "slider.oninput=()=>{S.t=+slider.value+0.5;stop();render()};")
rep("function start(){if(S.t>=TMAX)S.t=0;", "function start(){if(S.t>=TMAX+0.9)S.t=0;")
rep("S.t=Math.min(TMAX,S.t+dt*3*S.speed);slider.value=Math.floor(S.t);render();if(S.t>=TMAX){stop();return}",
    "S.t=Math.min(TMAX+0.95,S.t+dt*3*S.speed);slider.value=Math.min(TMAX,Math.floor(S.t));render();if(S.t>=TMAX+0.95){stop();return}")
rep("function updateStamp(){drawQChart();const t=Math.floor(S.t);const [y,m]=ym(t);stEra.textContent=eraStr(t);\n let n=0;for(const d of divs) if(visibleType(d)&&stateAt(d,t))n++;",
    "function updateStamp(){drawQChart();const t=Math.floor(S.t);const [y,m]=ym(t);stEra.textContent=(S.playing||Math.abs(S.t-t-0.5)>0.02)?dateStr(S.t):eraStr(t);\n let n=0;for(const d of divs) if(visibleType(d)&&stateAt(d,S.t))n++;")
rep("if(S.t<st)S.t=st;if(d.e!=null&&S.t>=d.e)S.t=d.e-1;slider.value=Math.floor(S.t)}", "if(S.t<st)S.t=st+0.05;if(d.e!=null&&S.t>=d.e)S.t=d.e-0.5;slider.value=Math.floor(S.t)}")
rep("const d=divs[S.sel];const t=Math.floor(S.t);const st=stateAt(d,t);", "const d=divs[S.sel];const t=Math.floor(S.t);const st=stateAt(d,S.t);")
rep("sBody.querySelectorAll('button[data-t]').forEach(b=>b.onclick=()=>{S.t=+b.dataset.t;slider.value=S.t;stop();render()});",
    "sBody.querySelectorAll('button[data-t]').forEach(b=>b.onclick=()=>{const v=+b.dataset.t;S.t=Number.isInteger(v)?v+0.5:v+0.02;slider.value=Math.floor(S.t);stop();render()});")
rep("if(S.t<ev.s||S.t>ev.e){S.t=ev.s;slider.value=ev.s}", "if(S.t<ev.s||S.t>ev.e+1){S.t=ev.s+0.5;slider.value=ev.s}")
rep("if(e.key==='ArrowRight'){S.t=Math.min(TMAX,Math.floor(S.t)+1);slider.value=S.t;render()}else if(e.key==='ArrowLeft'){S.t=Math.max(0,Math.floor(S.t)-1);slider.value=S.t;render()}",
    "if(e.key==='ArrowRight'){S.t=Math.min(TMAX,Math.floor(S.t)+1)+0.5;slider.value=Math.floor(S.t);render()}else if(e.key==='ArrowLeft'){S.t=Math.max(0,Math.ceil(S.t-0.5)-1)+0.5;slider.value=Math.floor(S.t);render()}")
rep("S.t=Math.max(0,Math.min(TMAX,(y-T0Y)*12+m-T0M));slider.value=S.t}", "S.t=Math.max(0,Math.min(TMAX,(y-T0Y)*12+m-T0M))+0.5;slider.value=Math.floor(S.t)}")
rep("S.t=92;slider.value=92;", "S.t=92.5;slider.value=92;")

# ---------------- 22: 0.99999 の月表示を直す・作戦の日付と詳細
rep("const ym=t=>{const m=T0M-1+t;return [T0Y+Math.floor(m/12),m%12+1]};", "const ym=t=>{const m=T0M-1+Math.floor(t+1e-6);return [T0Y+Math.floor(m/12),m%12+1]};")
rep("const fmt=t=>{const [y,m]=ym(t);return y+'年'+m+'月'};", "const fmt=t=>{const f=t-Math.floor(t+1e-6);if(f>1e-3&&Math.abs(f-0.5)>1e-3)return dateStr(t);const [y,m]=ym(t);return y+'年'+m+'月'};\nconst evD=s=>{const p=s.split('-').map(Number);return p[0]+'年'+p[1]+'月'+(p[2]?p[2]+'日':'')};\nconst evDate=ev=>{if(ev.ds){const a=evD(ev.ds),b=evD(ev.de);if(a===b)return a;const sa=ev.ds.split('-'),sb=ev.de.split('-');return a+'〜'+(sa[0]===sb[0]?b.replace(/^\\d+年/,'').replace(sa[1]===sb[1]&&sb[2]?/^\\d+月/:/^$/,''):b)}return fmt(ev.s)+(ev.e>ev.s?'〜'+fmt(ev.e):'')};\nfunction evOn(ev,t){if(t==null)t=S.t;if(S.playing)return ev.fs-0.1<=t&&t<=Math.max(ev.fe,ev.fs+0.35);const m=Math.floor(t);return ev.fs<m+1&&ev.fe>m}")
rep("function dateStr(t){const m=Math.floor(t);", "function dateStr(t){const m=Math.floor(t+1e-6);")
# 地図：日単位で出し入れ。主要な作戦を先に描き、名前は短くする
rep("for(const ev of EVS){if(!(ev.s<=t&&t<=ev.e))continue;const [x0,y0]=proj(PL[ev.p][0],PL[ev.p][1]);const x=x0,y=y0-18;\n    star(c,x,y,9);c.fillStyle='#c9a45c';c.fill();c.lineWidth=2;c.strokeStyle='#1b2530';c.stroke();\n    c.font='600 12px '+fs;const w=c.measureText(ev.n).width;",
    "const on=EVS.filter(ev=>evOn(ev)).sort((a,b)=>(b.lab||0)-(a.lab||0)||(b.d.length-a.d.length));for(const ev of on){const [x0,y0]=proj(PL[ev.p][0],PL[ev.p][1]);const x=x0,y=y0-18;const big=!!ev.lab;const nm=ev.n.replace(/（[^）]*）/g,'');\n    star(c,x,y,big?9:6.5);c.fillStyle=big?'#c9a45c':'#b8955a';c.fill();c.lineWidth=2;c.strokeStyle='#1b2530';c.stroke();\n    c.font=(big?'600 12px ':'500 11px ')+fs;const w=c.measureText(nm).width;")
rep("c.strokeText(ev.n,lx,ly);c.fillStyle='#e9d3a1';c.fillText(ev.n,lx,ly)}", "c.strokeText(nm,lx,ly);c.fillStyle=big?'#e9d3a1':'#d8c49a';c.fillText(nm,lx,ly)}")
# 詳細
rep("sSub.textContent=`${ev.k||'作戦'}・${fmt(ev.s)}${ev.e>ev.s?'〜'+fmt(ev.e):''}・${ev.p}`;\n  sBody.innerHTML=`<p class=\"summary\">${ev.x}</p><h3>",
    "sSub.textContent=`${ev.k||'作戦'}・${evDate(ev)}・${ev.p}`;\n  const days=Math.round((ev.fe-ev.fs)*30.44);\n  sBody.innerHTML=`<p class=\"summary\">${ev.x}</p><dl class=\"facts\"><dt>期間</dt><dd>${evDate(ev)}${ev.ds&&days>1?`（約${days}日）`:''}</dd><dt>場所</dt><dd>${ev.p}</dd>${ev.o?`<dt>相手</dt><dd>${ev.o}</dd>`:''}${ev.c?`<dt>ドイツ側の指揮官</dt><dd>${ev.c}</dd>`:''}${ev.r?`<dt>結果</dt><dd>${ev.r}</dd>`:''}</dl><h3>")
rep("if(S.t<ev.s||S.t>ev.e+1){S.t=ev.s+0.5;slider.value=ev.s}", "if(!evOn(ev)){const m=Math.floor(ev.fs+1e-6);S.t=m+0.5;slider.value=m}")
rep("const st=stateAt(d,ev.s)||stateAt(d,ev.e);", "const st=stateAt(d,(ev.fs+ev.fe)/2)||stateAt(d,ev.fs)||stateAt(d,ev.e);")
# 一覧
rep("if(onlyNow.checked)arr=arr.filter(({e})=>e.s<=t&&t<=e.e);", "if(onlyNow.checked)arr=arr.filter(({e})=>evOn(e));")
rep("arr.sort((a,b)=>a.e.s-b.e.s||a.e.e-b.e.e);", "arr.sort((a,b)=>a.e.fs-b.e.fs||a.e.fe-b.e.fe);")
rep("const live=e.s<=t&&t<=e.e;", "const live=evOn(e);")
rep("<span class=\"sub\">${fmt(e.s)}${e.e>e.s?'〜'+fmt(e.e):''}・${e.p}・${e.k}", "<span class=\"sub\">${evDate(e)}・${e.p}・${e.k}")
rep("const hay=e.n+e.x+e.p+", "const hay=e.n+e.x+(e.o||'')+(e.c||'')+(e.r||'')+e.p+")
# 立体：日単位の縦線
rep("ep.push(x,Y(ev.s),z,x,Y(ev.e+1),z)", "ep.push(x,Y(ev.fs),z,x,Y(Math.max(ev.fe,ev.fs+0.15)),z)")
rep("sp.position.set(X(p[1])+0.6+sp.scale.x/2,Y((ev.s+ev.e)/2+0.5),Z(p[0]))", "sp.position.set(X(p[1])+0.6+sp.scale.x/2,Y((ev.fs+ev.fe)/2),Z(p[0]))")

# ---------------- 23: 鉄道・アウトバーン・主要道路
rep("#legend .sw.loss{height:0;border-top:2px dashed #ff6b5e;vertical-align:3px}", "#legend .sw.loss{height:0;border-top:2px dashed #ff6b5e;vertical-align:3px}\n#legend .sw.abn{height:0;border-top:2px solid #e0a84f;vertical-align:3px}\n#legend .sw.road{height:0;border-top:2px dashed rgba(214,170,98,.75);vertical-align:3px}")
rep("const live=RAIL.filter(r=>r.s<=t&&t<r.e);", "const live=RAIL.filter(r=>r.s<=t&&t<r.e).sort((a,b)=>(a.k==='rail')-(b.k==='rail'));")
rep("""    run(ri,true,()=>{c.setLineDash([]);c.lineWidth=V.s>=9?3.4:2.6;c.strokeStyle='rgba(20,28,36,.75)';c.stroke();c.lineWidth=V.s>=9?1.6:1.3;c.strokeStyle='rgba(235,230,218,.62)';c.setLineDash(V.s>=9?[7,4]:[]);c.stroke()});
    run(ri,false,()=>{c.setLineDash([1.5,3.5]);c.lineWidth=1.2;c.strokeStyle='rgba(235,230,218,.32)';c.stroke()})}""",
"""    if(r.k==='abn'){run(ri,true,()=>{c.setLineDash([]);c.lineWidth=V.s>=9?3.6:2.8;c.strokeStyle='rgba(20,28,36,.75)';c.stroke();c.lineWidth=V.s>=9?1.8:1.4;c.strokeStyle='rgba(224,168,79,.85)';c.stroke()});
      run(ri,false,()=>{c.setLineDash([1.5,3.5]);c.lineWidth=1.2;c.strokeStyle='rgba(224,168,79,.35)';c.stroke()});continue}
    if(r.k==='road'){run(ri,true,()=>{c.setLineDash(V.s>=9?[6,3]:[4,3]);c.lineWidth=V.s>=9?1.5:1.1;c.strokeStyle='rgba(214,170,98,.62)';c.stroke()});
      run(ri,false,()=>{c.setLineDash([1.5,3.5]);c.lineWidth=1.1;c.strokeStyle='rgba(214,170,98,.28)';c.stroke()});continue}
    run(ri,true,()=>{c.setLineDash([]);c.lineWidth=V.s>=9?3.4:2.6;c.strokeStyle='rgba(20,28,36,.75)';c.stroke();c.lineWidth=V.s>=9?1.6:1.3;c.strokeStyle='rgba(235,230,218,.62)';c.setLineDash(V.s>=9?[7,4]:[]);c.stroke()});
    run(ri,false,()=>{c.setLineDash([1.5,3.5]);c.lineWidth=1.2;c.strokeStyle='rgba(235,230,218,.32)';c.stroke()})}""")
rep("const S={army:null,sphere:true,qual:false,rail:false,ev:true,", "const S={army:null,sphere:true,qual:false,rail:true,ev:true,")
rep("std:{sphere:true,ev:true,rail:false,loss:false,qual:false,chart:true},all:{sphere:true,ev:true,rail:false,", "std:{sphere:true,ev:true,rail:true,loss:false,qual:false,chart:true},all:{sphere:true,ev:true,rail:true,")
rep("const railFloor=(()=>{const pos=[];for(const r of RAIL)for(", "const railFloor=(()=>{const pos=[];for(const r of RAIL)if(r.k==='rail')for(")
rep("RAIL.forEach((r,ri)=>{if(!(r.s<=t&&t<r.e))return;", "RAIL.forEach((r,ri)=>{if(r.k!=='rail'||!(r.s<=t&&t<r.e))return;")
_i = t.find('function drawRail'); _j = t.find('if(V.s>=13){const sans', _i)
assert _i > 0 and _j > _i
t = t[:_i] + t[_i:_j].replace('V.s>=9?', 'V.s>=40?') + 'if(V.s>=45){const sans' + t[_j + len('if(V.s>=13){const sans'):]
# ---------------- 24: 路線名だけを出し入れする
rep("const LKEYS=['sphere','ev','rail','loss','qual','chart'];", "const LKEYS=['sphere','ev','rail','rname','loss','qual','chart'];")
rep("const LCODE={sphere:'s',ev:'e',rail:'r',loss:'l',qual:'q',chart:'c'};", "const LCODE={sphere:'s',ev:'e',rail:'r',rname:'n',loss:'l',qual:'q',chart:'c'};")
rep("const PRESET={clean:{sphere:false,ev:false,rail:false,", "const PRESET={clean:{sphere:false,ev:false,rail:false,rname:false,")
rep("std:{sphere:true,ev:true,rail:true,", "std:{sphere:true,ev:true,rail:true,rname:false,")
rep("all:{sphere:true,ev:true,rail:true,", "all:{sphere:true,ev:true,rail:true,rname:true,")
rep("const S={army:null,sphere:true,qual:false,rail:true,ev:true,", "const S={army:null,sphere:true,qual:false,rail:true,rname:false,ev:true,")
rep('<label><input type="checkbox" data-l="rail"> 主要鉄道・道路</label>', '<label><input type="checkbox" data-l="rail"> 主要鉄道・道路</label><label style="padding-left:1.6em"><input type="checkbox" data-l="rname"> 路線名（拡大したとき）</label>')
rep("if(V.s>=45){const sans", "if(S.rname&&V.s>=40){const sans")
# ---------------- 25: 同盟国の軍団・師団
rep("const tlabel=d=>d.t==='hq'?HQK[d.k]+'司令部':", "const tlabel=d=>d.t==='ally'?({army:'同盟国の軍（参考）',corps:'同盟国の軍団（参考）',div:'同盟国の師団（参考）'}[d.k]||TLABEL.ally):d.t==='hq'?HQK[d.k]+'司令部':")
rep("if(d.t==='hq'){ch.unshift(d.an);for(let i=0;i+1<ch.length;i++)node(ch[i+1]).kids.add(ch[i]);node(d.an).hq=d;continue}",
    "if(d.t==='hq'||(d.t==='ally'&&d.an)){ch.unshift(d.an);for(let i=0;i+1<ch.length;i++)node(ch[i+1]).kids.add(ch[i]);node(d.an).hq=d;if(d.t==='ally'){total++;for(const a of ch)node(a).cnt++}continue}")
rep("if(V.s>=14){const nm=cl.items[0].n.replace(/（.*?）/,'')+(n>1?` 他${n-1}`:'');",
    "const lead=cl.items.find(d=>d.k!=='div')||cl.items[0];if(V.s>=(lead.k==='div'?40:14)){const nm=lead.n.replace(/（.*?）/,'')+(n>1?` 他${n-1}`:'');")
rep("const status=d.ek==='annihilated'?", "const status=d.es?d.es:d.ek==='annihilated'?")
rep("PAGES_URL='https://s2202-3099.github.io/rikugun-shidan-map/docs/';", "PAGES_URL='https://s2202-3099.github.io/wehrmacht-division-map/';")
open(ROOT + '/template/template.html', 'w', encoding='utf-8').write(t)
print('ok25')
