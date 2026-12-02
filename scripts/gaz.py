import geonamescache,json,unicodedata,re,pickle,os
CC=set('DE AT PL CZ SK HU RO BG RS HR SI BA ME MK AL XK GR IT FR BE NL LU DK NO FI SE EE LV LT BY UA RU MD TN LY EG CH MT'.split())
def key(s):
    s=unicodedata.normalize('NFKD',s.lower()).replace('ß','ss')
    s=''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z]','',s)
def build():
    P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'gaz.pkl')
    if os.path.exists(P): return pickle.load(open(P,'rb'))
    cs=geonamescache.GeonamesCache(min_city_population=500).get_cities()
    I={}
    for c in cs.values():
        if c['countrycode'] not in CC: continue
        if c['countrycode'] in ('RU',) and c['longitude']>60: continue
        for n in set([c['name']]+c['alternatenames']):
            k=key(n)
            if len(k)<3: continue
            cur=I.get(k)
            if cur is None or c['population']>cur[3]: I[k]=(round(c['latitude'],3),round(c['longitude'],3),c['countrycode'],c['population'],c['name'])
    pickle.dump(I,open(P,'wb'));return I
if __name__=='__main__':
    I=build();print(len(I))
    for n in 'Rshew Woronesch Shitomir Gshatsk Juchnow Tscherkassy Winniza Königsberg Pillau Memel Libau Drontheim Narwa Wjasma Demjansk Staraja Russa Welikije Luki Spass-Demensk Kischinew Lemberg Saloniki Agram Belgrad Nettuno Cassino Tobruk Kertsch Sewastopol Brest-Litowsk Dünaburg Reval Pleskau'.split(' '): print(n,I.get(key(n)))
